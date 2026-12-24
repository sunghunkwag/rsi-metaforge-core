"""Other gravity, friction and masses for envpool's MuJoCo worlds.

vary(id, seed, cache_dir) -> extra keywords for envpool.make*(); {} where nothing can be changed.
The engine reads its models below base_path, so base_path points to a mirror of the asset tree: model files rewritten, everything else linked.
The first call for a family builds all N mirrors (under 1.5 s), later calls only look up a path. All files are opened for exclusive creation ('x'), which never follows
a link, so nothing in site-packages can be overwritten."""
import ctypes, ctypes.util, hashlib, json, os, re, shutil, struct, zlib
import numpy as np
from envpool.registration import registry

N = 8                                                       # mirrors per family; seed % N chooses one
LOW, HIGH = [.6, .5, .6], [1.4, 2., 1.6]                    # factors on gravity, friction, mass
SUB = dict(gym=['assets_gym'], dmc=['assets_dmc'], metaworld=['metaworld'], robotics=['robotics'], myosuite=['myosuite'], playground=['playground'],
           locomotion=['locomotion'], safety_gymnasium=['safety_gymnasium', 'assets_gym'], mjlab=['mjlab'])
# which factor scales which attribute of an MJCF element (0 gravity, 1 friction, 2 mass)
ATT = dict(geom=dict(friction=1, mass=2, density=2), pair=dict(friction=1), inertial=dict(mass=2, diaginertia=2, fullinertia=2),
           option=dict(gravity=0), compiler=dict(settotalmass=2, boundmass=2, boundinertia=2), flexcomp=dict(mass=2))
TAG = re.compile(r'<!--.*?-->|<(' + '|'.join(ATT) + r')\b[^>]*>', re.S)
ROOT = re.compile(r'<mujoco\b[^>]*>')
# the same for the arrays of a compiled mjlab model (3 = 1 / mass)
WARP = {'model.opt.gravity': 0, 'model.geom_friction': 1, 'model.body_mass': 2, 'model.body_inertia': 2, 'model.body_subtreemass': 2, 'model.stat.meaninertia': 2,
        'model.body_invweight0': 3, 'model.dof_invweight0': 3, 'model.tendon_invweight0': 3, 'model.actuator_acc0': 3}

def factors(fam):
    """N x (gravity, friction, mass), log-uniform, each factor visiting every Nth part of its range once."""
    r = np.random.default_rng(zlib.crc32(fam.encode()))
    lo, hi = np.log([LOW, HIGH])
    return np.exp(lo + (hi - lo) * (np.argsort(r.random((3, N)), 1).T + r.random((N, 3))) / N)

def fill(text, tag, new):
    """Give the outermost defaults of <tag> the attributes in new that they lack, creating what is missing."""
    add, depth, first = lambda old='': ''.join(f' {k}="{v}"' for k, v in new.items() if k not in old), 0, None
    for q in re.finditer(rf'<!--.*?-->|<(/?)(default|{tag})\b[^>]*?(/?)>', text, re.S):
        if q[2] == 'default':
            first = first or q
            depth += -1 if q[1] else not q[3]
            if depth == 0: break
        elif q[2] and depth == 1:
            e = q.end() - 1 - len(q[3])
            return text[:e] + add(q[0]) + text[e:]
    if first and not first[3]: return text[:first.end()] + f'<{tag}{add()}/>' + text[first.end():]
    return ROOT.sub(lambda q: f'{q[0]}<default><{tag}{add()}/></default>', text, count=1)

def defaults(text, f):
    """Write the engine's own gravity, friction and density, scaled, into a main model file wherever it leaves them unsaid."""
    g, u, m = f
    say = lambda *x: ' '.join('%.7g' % v for v in x)
    grav, geom, pair = f' gravity="{say(0, 0, -9.81 * g)}"', dict(friction=say(u, .005 * u, .0001 * u), density=say(1000 * m)), dict(friction=say(u, u, .005 * u, .0001 * u, .0001 * u))
    if '<include' in text:                                  # first in the document: whatever the included files set still overrides it
        text = ROOT.sub(lambda q: f'{q[0]}<option{grav}/><default></default>', text, count=1)
    else:                                                   # some builders read only one section of each kind: complete the first
        opt = re.search(r'<option\b[^>]*?(?=/?>)', text)
        if opt is None: text = ROOT.sub(lambda q: f'{q[0]}<option{grav}/>', text, count=1)
        elif 'gravity' not in opt[0]: text = text[:opt.end()] + grav + text[opt.end():]
    return fill(fill(text, 'geom', geom), 'pair', pair)

def rewrite(text, f, main):
    """One MJCF text with all its physical numbers scaled."""
    def tag(q):
        s = q[0]
        for a, i in ATT.get(q[1], {}).items():
            def num(w):
                x = [float(v) * f[i] for v in w[3].split()]
                if a in ('diaginertia', 'fullinertia'): x[:3] = [v + 1e-7 * sum(x[:3]) for v in x[:3]]   # rounding must not break A + B >= C
                return w[1] + w[2] + ' '.join('%.10g' % v for v in x) + w[2]
            s = re.sub(rf'(\b{a}\s*=\s*)(["\'])([^"\']*)\2', num, s)
        return s
    text = TAG.sub(tag, text)
    return defaults(text, f) if main else text

def mirror(src, outs, fs):
    """Trees like src: folders with XML below are real, XML files rewritten, all else linked (real folders keep '..' in the files' paths valid)."""
    xml = {}
    for d, _, names in os.walk(src):
        for n in names:
            if n.endswith('.xml'):
                with open(f'{d}/{n}', encoding='utf8', errors='surrogateescape') as h: xml[f'{d}/{n}'] = h.read()
    parts = {os.path.normpath(os.path.join(os.path.dirname(p), i)) for p, t in xml.items() for i in re.findall(r'<include[^>]*?file\s*=\s*["\']([^"\']+)', t)}
    real = {src}
    for p in xml:
        d = os.path.dirname(p)
        while d not in real: real.add(d); d = os.path.dirname(d)
    items = [(e.path, e.path[len(src):]) for d in real for e in os.scandir(d) if e.path not in real]
    for out, f in zip(outs, fs):
        for d in sorted(real): os.makedirs(out + d[len(src):])
        for p, q in items:
            if p not in xml: os.symlink(p, out + q); continue
            with open(out + q, 'x', encoding='utf8', errors='surrogateescape') as h: h.write(rewrite(xml[p], f, p not in parts))

def unzstd(path, z=[]):
    if not z:
        z.append(ctypes.CDLL(ctypes.util.find_library('zstd')))
        z[0].ZSTD_getFrameContentSize.restype, z[0].ZSTD_decompress.restype = ctypes.c_ulonglong, ctypes.c_size_t
    with open(path, 'rb') as h: b = h.read()
    size = ctypes.c_size_t
    n = z[0].ZSTD_getFrameContentSize(b, size(len(b))); w = ctypes.create_string_buffer(n)
    if z[0].ZSTD_decompress(w, size(n), b, size(len(b))) != n: raise OSError(path)
    return w.raw

def store(x, folder):
    """Save x as mjlab keeps its blobs: a zstd frame (raw blocks, needs no compressor) named by the hash of the content."""
    B, h = 1 << 17, hashlib.sha256(x).hexdigest()
    if os.path.lexists(f'{folder}/{h}.zst'): return h       # same content is there already, perhaps as a link to the original: never write through it
    with open(f'{folder}/{h}.zst', 'xb') as q:
        q.write(b'\x28\xb5\x2f\xfd\xa0' + struct.pack('<I', len(x)))
        for i in range(0, len(x), B): q.write(struct.pack('<I', len(x[i:i + B]) << 3 | (i + B >= len(x)))[:3] + x[i:i + B])
    return h

def arrays(src, k):
    """mjlab runs a compiled Warp graph, not XML. Find the physical arrays in the file of asset k: name -> (offset, float32 values)."""
    with open(f'{src}/{k}/physics.wrp.json') as h: j = json.load(h)
    w, out = unzstd(f'{src}/shared/{j["remainder"]}.zst'), {}
    for name in WARP:
        q = name.encode(); at = w.find(struct.pack('<I', len(q)) + q)
        if at < 0: continue
        r = w[at + 4 + len(q):][:4]                         # number of the array; its record is: number, 1, bytes, 1, data
        for m in re.finditer(re.escape(r) + rb'\x01\0\0\0(.{8})\x01\0{7}', w[at:], re.S):
            size, = struct.unpack('<Q', m[1]); o = at + m.end()
            if 0 < size < 1 << 20 and size % 4 == 0:
                v = bytearray(w[o:o + size])
                for p in j['pieces']:                       # large arrays are stored apart
                    a, e = max(o, p['offset']), min(o + size, p['offset'] + p['size'])
                    if a < e: v[a - o:e - o] = unzstd(f'{src}/shared/{p["blob"]}.zst')[a - p['offset']:e - p['offset']]
                out[name] = (o, np.frombuffer(bytes(v), 'f4')); break
    return j, out

def mjlab(src, top, outs, fs):
    """Trees for mjlab: scaled arrays laid over the compiled graph, the same numbers scaled in task.json (defaults and random ranges of friction)."""
    shared = top + '/shared'; os.makedirs(shared)
    for e in os.scandir(src + '/shared'): os.symlink(e.path, f'{shared}/{e.name}')
    for out in outs: os.makedirs(out); os.symlink('../../../../shared', out + '/shared')
    for e in os.scandir(src):
        if e.name == 'shared': continue
        if not e.name.isdigit():
            for out in outs: os.symlink(e.path, f'{out}/{e.name}')
            continue
        (j, found), task = arrays(src, e.name), open(e.path + '/task.json').read()
        for out, (g, u, m) in zip(outs, fs):
            s, P, t = [g, u, m, 1 / m], [dict(p) for p in j['pieces']], json.loads(task)
            for name, (o, v) in found.items():
                x = (v * s[WARP[name]]).astype('f4').tobytes()
                for p in [p for p in P if p['offset'] <= o < p['offset'] + p['size']]:      # slices must stay disjoint and sorted
                    w = unzstd(f'{shared}/{p["blob"]}.zst'); a = o - p['offset']; x = w[:a] + x + w[a + len(x):]; o = p['offset']; P.remove(p)
                P.append(dict(offset=o, size=len(x), blob=store(x, shared)))
            for name, v in t['default_model_fields'].items():
                if 'model.' + name in WARP: t['default_model_fields'][name] = (np.array(v) * s[WARP['model.' + name]]).tolist()
            for v in t['event'].values():
                if 'geom_friction' in str(v.get('func')) and v['params'].get('operation') == 'abs': v['params']['ranges'] = (np.array(v['params']['ranges']) * u).tolist()
            os.makedirs(f'{out}/{e.name}'); os.symlink(e.path + '/model.mjb.json', f'{out}/{e.name}/model.mjb.json')
            for n, x in (('physics.wrp.json', dict(j, pieces=sorted(P, key=lambda p: p['offset']))), ('task.json', t)):
                with open(f'{out}/{e.name}/{n}', 'x') as h: h.write(json.dumps(x))

def build(fam, base, top, fs):
    for k in range(len(fs)):
        os.makedirs(f'{top}/{k}/mujoco')
        for a in ('', '/mujoco'):                           # assets of other families stay reachable
            for e in os.scandir(base + a):
                if e.name not in SUB[fam] + ['mujoco']: os.symlink(e.path, f'{top}/{k}{a}/{e.name}')
    for s in SUB[fam]:
        if s == 'mjlab': mjlab(f'{base}/mujoco/mjlab/assets', top, [f'{top}/{k}/mujoco/mjlab/assets' for k in range(len(fs))], fs)
        elif os.path.isdir(f'{base}/mujoco/{s}'): mirror(f'{base}/mujoco/{s}', [f'{top}/{k}/mujoco/{s}' for k in range(len(fs))], fs)

def vary(id, seed, cache_dir):
    """Extra make() keywords that give world id the physics number seed % N; {} if it is not a MuJoCo world or the engine builds it without files."""
    path, _, kw = registry.specs.get(id, ('', '', {}))
    fam, base = path.split('.')[-1], kw.get('base_path')
    if '.mujoco.' not in path or fam not in SUB or id.startswith('PointMaze_'): return {}
    top = f'{os.path.abspath(cache_dir)}/{fam}-{zlib.crc32(repr((base, N, LOW, HIGH)).encode()):08x}'
    if not os.path.isdir(top):
        tmp = f'{top}.{os.getpid()}'; shutil.rmtree(tmp, ignore_errors=True)
        try: build(fam, base, tmp, factors(fam)); os.rename(tmp, top)
        except (OSError, AttributeError, TypeError):        # another process was faster, or the system has no zstd library (mjlab only)
            shutil.rmtree(tmp, ignore_errors=True)
            if not os.path.isdir(top): return {}
    return dict(base_path=f'{top}/{int(seed) % N}')
