"""Three open recordings of the real world, read with the standard library and numpy only.

era5(cache)   global weather, 6-hourly      float32 [time, variable, lat, lon], normalised per variable
speech(cache) read English speech, 16 kHz   int16 samples, one utterance after the other
robot(cache)  Franka arm logs, 15 Hz        float32 state and action, one episode after the other, small wrist camera

Every function downloads a bounded amount once, keeps it in a folder of the cache and
afterwards answers from it. No login, no zarr, no pyarrow, no soundfile. Only the camera
needs a program from outside: ffmpeg with an AV1 decoder; without it the camera is left out."""
import concurrent.futures as cf, hashlib, http.client, os, shutil, struct, subprocess, time, urllib.request
import numpy as np

ERA5 = 'https://storage.googleapis.com/weatherbench2/datasets/era5/1959-2023_01_10-6h-64x32_equiangular_conservative.zarr/'
SPEECH = 'https://huggingface.co/datasets/openslr/librispeech_asr/resolve/71cacbfb7e2354c4226d01e70d77d5fca3d04ba1/clean/validation/0000.parquet'
ROBOT = 'https://huggingface.co/datasets/lerobot/droid_1.0.1/resolve/71da9dcba338f53889907ac5762a2ebc6c2e55ff/'
bytes_read = [0]                                   # bytes downloaded by this process


# ---- network ----------------------------------------------------------------------------

def get(url, a=None, b=None, tries=5):
    """Bytes [a, b) of a url; a < 0 alone means the last -a bytes; neither means everything."""
    h = {} if a is None else {'Range': 'bytes=%d' % a if a < 0 else 'bytes=%d-%d' % (a, b - 1)}
    for i in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=h), timeout=60) as r:
                if a is not None and r.status != 206: raise ValueError('server ignored the range')
                x = r.read()                       # raises IncompleteRead when cut off
            bytes_read[0] += len(x)
            return x
        except (OSError, ValueError, http.client.HTTPException) as e:      # OSError: URLError, timeouts, resets
            if i == tries - 1 or getattr(e, 'code', 0) in (401, 403, 404): raise
            time.sleep(2 ** i)


def many(jobs, n=6):
    """Run get(*job) for all jobs over n connections, results in order."""
    with cf.ThreadPoolExecutor(n) as p: return list(p.map(lambda j: get(*j), jobs))


def tag(*what): return hashlib.md5(repr(what).encode()).hexdigest()[:8]     # short name of a choice


def keep(cache, name, make):
    """The arrays of cache/name. They are made once; from then on they are only looked at through the page cache of the machine, which all workers share."""
    at = os.path.join(cache, name)
    if not os.path.isdir(at):
        part = '%s.%d.part' % (at, os.getpid())
        d = make()
        os.makedirs(part, exist_ok=True)
        for k, v in d.items(): np.save(os.path.join(part, k + '.npy'), v, allow_pickle=False)
        try: os.rename(part, at)
        except OSError: shutil.rmtree(part)                                # somebody else was faster
    return {f[:-4]: np.load(os.path.join(at, f), mmap_mode='r') for f in sorted(os.listdir(at))}


# ---- weather: one zarr v2 chunk = one blosc frame -----------------------------------------

def lz4(b):
    """One raw LZ4 block."""
    o, p, e = bytearray(), 0, len(b)
    while True:
        t = b[p]; p += 1; n = t >> 4
        if n == 15:
            while True:
                c = b[p]; p += 1; n += c
                if c < 255: break
        o += b[p:p + n]; p += n
        if p >= e: return o
        d = b[p] | b[p + 1] << 8; p += 2; n = (t & 15) + 4
        if n == 19:
            while True:
                c = b[p]; p += 1; n += c
                if c < 255: break
        s = len(o) - d
        o += o[s:s + n] if d >= n else (o[s:] * (n // d + 1))[:n]


def blosc(b):
    """A blosc 1 frame with LZ4 and byte shuffle, the only kind in this store."""
    flags, ts = b[2], b[3]
    size, bs, _ = struct.unpack('<3I', b[4:16])
    if flags & 2: return b[16:16 + size]                                   # stored as it is
    assert flags >> 5 == 1 and not flags & 4, 'not LZ4 with byte shuffle'
    out = []
    for i in range(-(-size // bs)):
        n = min(bs, size - i * bs)
        k = 1 if flags & 16 or n < bs or bs // ts < 128 else ts             # streams in this block
        p, = struct.unpack_from('<i', b, 16 + 4 * i)
        part = []
        for _ in range(k):
            c, = struct.unpack_from('<i', b, p)
            part.append(b[p + 4:p + 4 + c] if c == n // k else lz4(b[p + 4:p + 4 + c])); p += 4 + c
        x = np.frombuffer(b''.join(part), np.uint8)
        out.append(x.reshape(ts, -1).T.tobytes() if flags & 1 and ts > 1 else x.tobytes())
    return b''.join(out)


# ---- parquet: only the wanted column chunks are downloaded --------------------------------

def varint(b, p):
    r = s = 0
    while True:
        c = b[p]; p += 1; r |= (c & 127) << s; s += 7
        if c < 128: return r, p


def thrift(b, p, t=12):
    """One value of the thrift compact protocol, structs as {field id: value}; returns (value, end)."""
    if t in (1, 2): return t == 1, p
    if t == 3: return b[p], p + 1
    if t in (4, 5, 6): r, p = varint(b, p); return (r >> 1) ^ -(r & 1), p
    if t == 7: return struct.unpack_from('<d', b, p)[0], p + 8
    if t == 8: n, p = varint(b, p); return bytes(b[p:p + n]), p + n
    if t in (9, 10):
        c = b[p]; p += 1; n = c >> 4; out = []
        if n == 15: n, p = varint(b, p)
        for _ in range(n):
            if c & 15 < 3: v = b[p] == 1; p += 1
            else: v, p = thrift(b, p, c & 15)
            out.append(v)
        return out, p
    assert t == 12, 'thrift type %d' % t
    d, f = {}, 0
    while True:
        c = b[p]; p += 1
        if c == 0: return d, p
        if c >> 4: f += c >> 4
        else: z, p = varint(b, p); f = (z >> 1) ^ -(z & 1)
        d[f], p = thrift(b, p, c & 15)


def snappy(b):
    n, p = varint(b, 0)
    o, e = bytearray(), len(b)
    while p < e:
        t = b[p]; p += 1; k = t & 3
        if k == 0:                                 # literal bytes
            n1 = t >> 2
            if n1 > 59: w = n1 - 59; n1 = int.from_bytes(b[p:p + w], 'little'); p += w
            o += b[p:p + n1 + 1]; p += n1 + 1
            continue
        if k == 1: m = 4 + (t >> 2 & 7); d = (t >> 5) << 8 | b[p]; p += 1
        elif k == 2: m = (t >> 2) + 1; d = b[p] | b[p + 1] << 8; p += 2
        else: m = (t >> 2) + 1; d = int.from_bytes(b[p:p + 4], 'little'); p += 4
        s = len(o) - d
        o += o[s:s + m] if d >= m else (o[s:] * (m // d + 1))[:m]
    assert len(o) == n, 'snappy length'
    return bytes(o)


def runs(b, w, n):
    """n values of width w bits in the run length / bit packed mix of parquet."""
    out, p, got = [], 0, 0
    if w == 0: return np.zeros(n, np.int64)
    while got < n:
        h, p = varint(b, p)
        if h & 1:
            c = (h >> 1) * 8; m = (h >> 1) * w
            x = np.frombuffer(b[p:p + m].ljust(m, b'\0'), np.uint8); p += m
            out.append(np.unpackbits(x, bitorder='little').reshape(c, w) @ (1 << np.arange(w)))
        else:
            c, m = h >> 1, (w + 7) // 8
            out.append(np.full(c, int.from_bytes(b[p:p + m], 'little'), np.int64)); p += m
        got += c
    return np.concatenate(out)[:n]


def plain(b, typ, n):
    """n plain values: numbers as an array, byte strings as an object array."""
    if typ == 0: return np.unpackbits(np.frombuffer(b, np.uint8), bitorder='little')[:n].astype(bool)
    if typ != 6: return np.frombuffer(b, {1: '<i4', 2: '<i8', 4: '<f4', 5: '<f8'}[typ], n)
    out, p = np.empty(n, object), 0
    for i in range(n):
        c, = struct.unpack_from('<I', b, p); out[i] = b[p + 4:p + 4 + c]; p += 4 + c
    return out


def leaves(schema):
    """(maximal definition level, maximal repetition level) of every column, in file order."""
    out, it = [], iter(schema)
    def walk(d, r):
        s = next(it); t = s.get(3, 0); d += t > 0; r += t == 2             # 1 optional, 2 repeated
        for _ in range(s.get(5) or 0): walk(d, r)
        if not s.get(5): out.append((d, r))
    for _ in range(next(it)[5]): walk(0, 0)
    return out


def footer(url):
    """Parsed footer: rows per group and, per group, {column: (type, codec, values, start, size, levels)}."""
    x = get(url, -262144)
    assert x[-4:] == b'PAR1', 'not parquet'
    n, = struct.unpack('<I', x[-8:-4])
    if n + 8 > len(x): x = get(url, -n - 8)
    m, _ = thrift(x, len(x) - 8 - n)
    lv = leaves(m[2])
    groups = []
    for g in m[4]:
        d = {}
        for c, l in zip(g[1], lv):
            c = c[3]; d[b'.'.join(c[3]).decode().removesuffix('.list.element')] = (
                c[1], c[4], c[5], min(c[9], c.get(11, c[9])), c[7], l)
        groups.append(d)
    return [g[3] for g in m[4]], groups


def column(b, typ, codec, n, levels):
    """Values of one column chunk; an empty entry (null) becomes 0 / nan / b''."""
    p, got, words, out = 0, 0, None, []
    while got < n:
        h, p = thrift(b, p)
        x = b[p:p + h[3]]; p += h[3]; new = h.get(8)                       # new: page header of version 2
        assert codec in (0, 1), 'codec %d' % codec
        cut = new[5] + new[6] if new else 0                                # there the levels are never compressed
        if codec and len(x) > cut and not (new and new.get(7) is False): x = x[:cut] + snappy(x[cut:])
        if h[1] == 2: words = plain(x, typ, h[7][1]); continue
        k, enc = (new[1], new[4]) if new else (h[5][1], h[5][2]); got += k; q = 0; full = None
        for i, top in ((1, levels[1]), (0, levels[0])):                    # repetition, then definition levels
            if top:
                if new: c = new[5 + i]
                else: c, = struct.unpack_from('<I', x, q); q += 4
                if i == 0: full = runs(x[q:q + c], top.bit_length(), k) == top
                q += c
        m = k if full is None else int(full.sum())
        if enc in (2, 8): v = words[runs(x[q + 1:], x[q], m)]
        elif enc == 3: v = runs(x[q + 4:], 1, m).astype(bool)
        else: assert enc == 0, 'encoding %d' % enc; v = plain(x[q:], typ, m)
        if m < k:
            assert not levels[1], 'null inside a list column'
            w = np.full(k, b'' if typ == 6 else np.nan if typ in (4, 5) else 0, v.dtype); w[full] = v; v = w
        out.append(v)
    return np.concatenate(out)


def table(url, names, pick=None, n=6):
    """Read columns of the picked row groups (default all): {name: values}."""
    rows, groups = footer(url)
    pick = range(len(rows)) if pick is None else pick
    todo = [(groups[g][c], c) for g in pick for c in names]
    raw = many([(url, m[3], m[3] + m[4]) for m, _ in todo], n)
    out = {c: [] for c in names}
    for i, (m, c) in enumerate(todo): out[c].append(column(raw[i], m[0], m[1], m[2], m[5])); raw[i] = None
    return {c: np.concatenate(v) for c, v in out.items()}


# ---- flac: bit exact, checked against the md5 inside every file ------------------------------

FIXED = [[], [1], [2, -1], [3, -3, 1], [4, -6, 4, -1]]


def flac(files):
    """Decode 16 kHz mono 16-bit FLAC byte strings together; returns a list of int16 arrays.
    The code lengths are followed in Python, everything else runs in numpy over all frames at once."""
    frames, meta, resid = [], [], []       # a frame: file, start, size, coefs, shift, wasted bits, first samples, first residual
    done = 0
    for fi, b in enumerate(files):
        assert b[:4] == b'fLaC', 'not flac'
        p, last = 4, 0
        while not last:                            # metadata blocks; the first is STREAMINFO
            last, kind, n = b[p] >> 7, b[p] & 127, int.from_bytes(b[p + 1:p + 4], 'big'); p += 4
            if kind == 0:
                v = int.from_bytes(b[p + 10:p + 18], 'big')
                rate, ch, bps, total, md5 = v >> 44, (v >> 41 & 7) + 1, (v >> 36 & 31) + 1, v & (1 << 36) - 1, b[p + 18:p + 34]
            p += n
        assert (rate, ch, bps) == (16000, 1, 16), 'only 16 kHz mono 16 bit'
        x = np.frombuffer(b + bytes(8), np.uint8)
        ones = np.flatnonzero(np.unpackbits(x)).astype(np.int32)
        nxt = memoryview(np.repeat(ones, np.diff(ones, prepend=-1)))        # next set bit at or after a position
        w = x.astype(np.int64); w = w[:-3] << 24 | w[1:-2] << 16 | w[2:-1] << 8 | w[3:]      # 32 bits from every byte on
        def u(q, n): return int.from_bytes(b[q >> 3:(q + n + 7) >> 3], 'big') >> (-(q + n) & 7) & (1 << n) - 1
        def s(q, n): v = u(q, n); return v - (v >> n - 1 << n)
        ends, parts, at = [], [], 0                # end of every residual code; (first code, start bit, k, count)
        while at < total:                          # frames
            assert b[p] == 255 and b[p + 1] >> 1 == 124, 'lost frame'
            size, sr = b[p + 2] >> 4, b[p + 2] & 15
            c = b[p + 4]; p += 4; p += 1 if c < 128 else 8 - (c ^ 255).bit_length()
            if size == 6: n = b[p] + 1; p += 1
            elif size == 7: n = (b[p] << 8 | b[p + 1]) + 1; p += 2
            else: n = 192 if size == 1 else 576 << size - 2 if size < 6 else 256 << size - 8
            p += (sr > 11) + (sr > 12) + 1         # rate bytes and the header check byte
            q = p * 8; kind = u(q + 1, 6); waste = 0; q += 8
            if b[p] & 1: waste = nxt[q] - q + 1; q += waste
            d = 16 - waste
            order = kind - 31 if kind > 31 else kind - 8 if kind > 7 else n if kind else 1
            assert kind < 2 or 7 < kind < 13 or kind > 31, 'subframe type'
            head = [s(q + d * i, d) for i in range(order)]; q += d * order
            coefs, shift = [1] if kind == 0 else [], 0
            if kind > 31:
                m = u(q, 4) + 1; shift = s(q + 4, 5); q += 9
                coefs = [s(q + m * i, m) for i in range(order)]; q += m * order
            elif kind > 7: coefs = FIXED[order]
            frames.append((fi, at, n, coefs, shift, waste, head, done + len(ends) if kind > 7 else -1))
            if kind > 7:
                m = 4 + u(q, 2); po = u(q + 2, 4); q += 6
                for i in range(1 << po):
                    k = u(q, m); q += m; c = (n >> po) - (0 if i else order)
                    assert k < 15, 'escape code'
                    parts.append((len(ends), q, k, c)); k += 1
                    ends += [q := nxt[q] + k for _ in range(c)]
            p = (q + 7 >> 3) + 2; at += n          # byte border, check word
        e = np.array(ends, np.int64)
        if len(e):
            first, start, k, c = np.array([v for v in parts if v[3]]).T
            a = np.empty_like(e); a[1:] = e[:-1]; a[first] = start; k = np.repeat(k, c)
            z = e - k                              # position of the low bits
            v = z - 1 - a << k | (w[z >> 3] << (z & 7) & 0xffffffff) >> 32 - k
            resid.append((v >> 1) ^ -(v & 1)); done += len(e)
        meta.append((total, md5))
    # run the predictors of all frames side by side; time is the first axis
    big = max(f[2] for f in frames); top = max(max(len(f[3]) for f in frames), 1)
    resid = np.concatenate(resid + [np.zeros(1, np.int64)])
    y = np.zeros((top + big, len(frames)), np.int64); c = np.zeros((top, len(frames)), np.int64)
    use = np.zeros(len(frames), np.int64); shift = np.array([f[4] for f in frames])
    for j, (_, _, n, coefs, _, _, head, r) in enumerate(frames):
        y[top:top + len(head), j] = head; use[j] = len(head)
        if r >= 0: y[top + len(head):top + n, j] = resid[r:r + n - len(head)]
        for i, v in enumerate(coefs): c[top - 1 - i, j] = v
    late = use.max()
    for t in range(big):                           # sample = residual + (weighted past samples >> shift)
        g = (y[t:t + top] * c).sum(0) >> shift
        y[top + t] += g if t >= late else g * (t >= use)                   # the first samples are given
    out = [np.empty(m[0] + big, np.int16) for m in meta]
    for j, f in enumerate(frames): out[f[0]][f[1]:f[1] + f[2]] = y[top:top + f[2], j] << f[5]
    out = [o[:m[0]] for o, m in zip(out, meta)]
    for o, m in zip(out, meta): assert hashlib.md5(o.astype('<i2').tobytes()).digest() == m[1], 'md5'
    return out


# ---- the three streams ------------------------------------------------------------------------

def era5(cache, names=('2m_temperature', 'mean_sea_level_pressure', '10m_u_component_of_wind',
                       '10m_v_component_of_wind', 'total_column_water_vapour'), start='2018-01-01', chunks=44):
    """Global weather every 6 hours on a 32 x 64 grid. One chunk is 100 moments (25 days) of one
    surface variable, about 0.66 MB; the default is 1100 days of 5 variables, 146 MB. start is rounded
    down to the border of a chunk; the store ends at 2023-01-10T18.
    x float32 [time, variable, lat, lon] with mean 0 and deviation 1 per variable; real = x * std + mean;
    cells without a value (sea temperature on land) are 0."""
    first = int((np.datetime64(start, 'h') - np.datetime64('1959-01-01T00', 'h')).astype(int)) // 600
    def make():
        a = lambda b, t: np.frombuffer(blosc(b), t)
        raw = many([(ERA5 + '%s/%d.0.0' % (v, c),) for v in names for c in range(first, first + chunks)], 8)
        x = np.empty((chunks * 100, len(names), 32, 64), np.float32)
        for i, b in enumerate(raw):                # stored as [time, lon, lat]
            v, c = divmod(i, chunks); x[c * 100:c * 100 + 100, v] = a(b, '<f4').reshape(100, 64, 32).transpose(0, 2, 1)
            raw[i] = None
        x = x[:93544 - first * 100]; mean = np.zeros(len(names)); std = np.ones(len(names))
        for v, k in enumerate(names):
            y = x[:, v]; ok = np.isfinite(y); assert ok.any(), k + ' is empty in this store'
            mean[v] = y[ok].mean(dtype=np.float64); std[v] = y[ok].std(dtype=np.float64) or 1
            x[:, v] = np.where(ok, (y - mean[v]) / std[v], 0)
        lat, lon, land = many([(ERA5 + k,) for k in ('latitude/0', 'longitude/0', 'land_sea_mask/0.0')])
        t = np.datetime64('1959-01-01T00', 'h') + 6 * (first * 100 + np.arange(len(x)))
        return dict(x=x, mean=mean, std=std, names=np.array(names), time=t, lat=a(lat, '<f8'), lon=a(lon, '<f8'),
                    land=a(land, '<f4').reshape(64, 32).T)
    return keep(cache, 'era5_' + tag(tuple(names), first, chunks), make)


def speech(cache, groups=range(0, 28, 3), url=SPEECH):
    """Read English speech (LibriSpeech dev-clean), mono, 16000 samples per second.
    The file holds 28 row groups of 100 utterances, about 12 MB each; every third one gives many speakers.
    wave: int16, all utterances one after the other; ends: where each of them ends; text and speaker: one entry per utterance."""
    def make():
        d = table(url, ['audio.bytes', 'text', 'speaker_id'], groups)
        b = d['audio.bytes']; w = []
        for i in range(0, len(b), 100): w += flac(list(b[i:i + 100]))
        return dict(wave=np.concatenate(w), ends=np.cumsum([len(v) for v in w]),
                    text=np.array([t.decode() for t in d['text']]), speaker=d['speaker_id'])
    return keep(cache, 'speech_' + tag(url, list(groups)), make)


def robot(cache, files=(0, 1, 2, 3), camera_mb=36, size=(36, 64), act='action'):
    """Franka arm driven by people (DROID), 15 moments per second, about 320000 moments per data file
    and 20.5 MB per file for the columns read here; files 0 .. 155 exist.
    state [T, 8]: 7 joint angles in rad and the gripper, 0 open .. 1 closed. action [T, 8]: the wanted joint
    angles and gripper (act='action.joint_velocity' gives 7 speeds in -1 .. 1 instead).
    ends: where each episode ends.
    camera: uint8 [T, height, width, 3] from the wrist for the first len(camera) moments only, and only if
    file 0 is read first: frame n of the first video is row n of the first data file, so the first
    camera_mb megabytes of that video are enough."""
    def make():
        d = [table(ROBOT + 'data/chunk-000/file-%03d.parquet' % i, ['observation.state', act, 'episode_index',
             'is_episode_successful', 'language_instruction'], n=5) for i in files]
        d = {k: np.concatenate([p[k] for p in d]) for k in d[0]}
        e = d['episode_index']; ends = np.append(np.flatnonzero(np.diff(e)) + 1, len(e)); at = ends - 1
        out = dict(state=d['observation.state'].astype(np.float32).reshape(len(e), 8),  # files 86 on hold float64
                   action=d[act].astype(np.float32).reshape(len(e), -1), ends=ends, success=d['is_episode_successful'][at],
                   text=np.array([t.decode() for t in d['language_instruction'][at]]))
        h, w = size; f = b''
        if camera_mb and list(files)[0] == 0 and shutil.which('ffmpeg'):   # a cut mp4 is fine: its index comes first
            b = get(ROBOT + 'videos/observation.images.wrist_left/chunk-000/file-000.mp4', 0, int(camera_mb * 1e6))
            f = subprocess.run(['ffmpeg', '-v', 'quiet', '-threads', '1', '-i', 'pipe:0', '-vf', 'scale=%d:%d:flags=area' % (w, h),
                                '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-threads', '1', 'pipe:1'], input=b, stdout=subprocess.PIPE).stdout
        f = np.frombuffer(f, np.uint8)[:len(f) // (h * w * 3) * (h * w * 3)].reshape(-1, h, w, 3)
        return dict(out, camera=f[:max(ends[ends <= len(f)], default=0)])
    return keep(cache, 'robot_' + tag(list(files), camera_mb, size, act), make)
