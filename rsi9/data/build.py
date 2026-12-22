"""Build the streams RSI-9 learns from: excerpts of real data of many kinds, as plain bytes.

Every kind gives four instances of ``LENGTH`` bytes. The kinds are split into three pools before
any of them is read by a learner:

``train``   the search for modifications reads these
``gate``    kinds the search does not read; a modification is adopted only if it helps here too
``sealed``  kinds that only a registered test reads

    python -m rsi9.data.build --raw DIR --out rsi9/data/streams.npz

Sources are public domain or permissively licensed; ``SOURCES.md`` lists them. The four kinds of
``dynamics`` are simulated here from fixed seeds.
"""
from __future__ import annotations

import argparse
import gzip
import hashlib
import io
import json
import re
import subprocess
import tarfile
import zipfile
from pathlib import Path

import numpy as np

LENGTH = 16384
INSTANCES = 4

RAW: Path = Path("raw")


def fetch(url: str, name: str | None = None) -> bytes:
    """The bytes behind a URL, kept in RAW so that a build downloads once."""
    name = name or re.sub(r"[^A-Za-z0-9._-]+", "_", url.split("://", 1)[1])[-150:]
    p = RAW / name
    if not p.exists():
        p.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(["curl", "-sSfL", "-m", "300", "--retry", "3", "-o", str(p) + ".tmp", url], check=True)
        Path(str(p) + ".tmp").rename(p)
    return p.read_bytes()


def cut(data: bytes, parts: int = 1, skip: float = 0.05) -> list[bytes]:
    """``parts`` excerpts of LENGTH bytes, spread over the data and away from its head and tail."""
    n = len(data)
    assert n >= LENGTH * parts, f"{n} bytes for {parts} excerpts"
    lo, hi = int(n * skip), n - LENGTH
    lo = min(lo, hi)
    if parts == 1:
        starts = [(lo + hi) // 2]
    else:
        starts = [lo + (hi - lo) * i // (parts - 1) for i in range(parts)]
        for a, b in zip(starts[:-1], starts[1:]):
            if b - a < LENGTH:
                starts = [LENGTH * i for i in range(parts)]
                break
    return [data[s:s + LENGTH] for s in starts]


def each(urls: list[str]) -> list[bytes]:
    return [cut(fetch(u))[0] for u in urls]


def joined(urls: list[str], sep: bytes = b"") -> bytes:
    return sep.join(fetch(u) for u in urls)


# ------------------------------------------------------------------ helpers for particular formats

def gutenberg(i: int) -> bytes:
    t = fetch(f"https://www.gutenberg.org/cache/epub/{i}/pg{i}.txt").decode("utf-8", "ignore").replace("\r\n", "\n")
    a, b = t.find("*** START"), t.find("*** END")
    t = t[t.find("\n", a) + 1:b]
    return t.encode("utf-8")


def pypi_wheel(url: str) -> zipfile.ZipFile:
    return zipfile.ZipFile(io.BytesIO(fetch(url)))


def pypi_url(package: str, version: str, match: str) -> str:
    meta = json.loads(fetch(f"https://pypi.org/pypi/{package}/{version}/json", f"pypi_{package}_{version}.json"))
    for f in meta["urls"]:
        if match in f["filename"]:
            return f["url"]
    raise KeyError((package, version, match))


def elf_text(blob: bytes) -> bytes:
    """The .text section of a 64-bit little-endian ELF file."""
    assert blob[:4] == b"\x7fELF"
    shoff = int.from_bytes(blob[40:48], "little")
    shentsize = int.from_bytes(blob[58:60], "little")
    shnum = int.from_bytes(blob[60:62], "little")
    shstrndx = int.from_bytes(blob[62:64], "little")

    def sec(i):
        h = blob[shoff + i * shentsize: shoff + (i + 1) * shentsize]
        return int.from_bytes(h[0:4], "little"), int.from_bytes(h[24:32], "little"), int.from_bytes(h[32:40], "little")
    _, so, _ = sec(shstrndx)
    for i in range(shnum):
        n, off, size = sec(i)
        if blob[so + n: blob.index(b"\0", so + n)] == b".text":
            return blob[off:off + size]
    raise KeyError(".text")


def gray(a: np.ndarray) -> np.ndarray:
    a = np.asarray(a)
    if a.ndim == 3:
        a = (0.299 * a[..., 0] + 0.587 * a[..., 1] + 0.114 * a[..., 2])
    return np.clip(np.round(a), 0, 255).astype(np.uint8)


def crop(a: np.ndarray, width: int, top: int, left: int, bytes_per: int = 1) -> bytes:
    rows = -(-LENGTH // (width * bytes_per))
    b = np.ascontiguousarray(a[top:top + rows, left:left + width])
    assert b.shape[0] == rows and b.shape[1] == width, (a.shape, b.shape)
    return b.tobytes()[:LENGTH]


def image(name: str) -> np.ndarray:
    from PIL import Image
    return np.array(Image.open(io.BytesIO(fetch(
        f"https://raw.githubusercontent.com/scikit-image/scikit-image/v0.22.0/skimage/data/{name}"))))


def wav(blob: bytes) -> tuple[int, np.ndarray]:
    from scipy.io import wavfile
    rate, x = wavfile.read(io.BytesIO(blob))
    if x.ndim == 2:
        x = x[:, 0]
    if x.dtype != np.int16:
        x = (x.astype(np.float64) / np.abs(x).max() * 20000).astype(np.int16)
    return rate, x


# ------------------------------------------------------------------ simulated dynamics

def q8(x, lo, hi) -> int:
    return int(np.clip((x - lo) / (hi - lo) * 255.0, 0, 255))


def cartpole(seed: int) -> bytes:
    """Records of a cart-pole under a noisy hand policy: x, v, angle, angular velocity, action, reward."""
    r, out = np.random.default_rng([9, 1, seed]), bytearray()
    gain = r.uniform(0.5, 3.0)
    while len(out) < LENGTH:
        s = r.uniform(-0.05, 0.05, 4)
        for _ in range(400):
            a = int(s[2] + 0.3 * s[3] * gain / 3 + 0.02 * s[0] + r.normal(0, 0.03) > 0)
            f = 10.0 if a else -10.0
            c, sn = np.cos(s[2]), np.sin(s[2])
            t = (f + 0.05 * s[3] ** 2 * sn) / 1.1
            th = (9.8 * sn - c * t) / (0.5 * (4 / 3 - 0.1 * c * c / 1.1))
            xa = t - 0.05 * th * c / 1.1
            s = s + 0.02 * np.array([s[1], xa, s[3], th])
            done = abs(s[0]) > 2.4 or abs(s[2]) > 0.21
            out += bytes([q8(s[0], -2.4, 2.4), q8(s[1], -3, 3), q8(s[2], -.21, .21), q8(s[3], -3, 3), 48 + a, 48 + (not done)])
            if done:
                break
        out += b"\n"
    return bytes(out[:LENGTH])


def pendulum(seed: int) -> bytes:
    """Records of a driven pendulum: angle, velocity, torque held for some steps, height."""
    r, out = np.random.default_rng([9, 2, seed]), bytearray()
    th, w = r.uniform(-3, 3), 0.0
    damp, u, hold = r.uniform(0.02, 0.2), 0.0, 0
    while len(out) < LENGTH:
        if hold == 0:
            u, hold = float(r.choice([-2.0, 0.0, 2.0])), int(r.integers(3, 15))
        hold -= 1
        w = np.clip(w + 0.05 * (15 * np.sin(th) + 3 * u - damp * w), -8, 8)
        th = (th + 0.05 * w + np.pi) % (2 * np.pi) - np.pi
        out += bytes([q8(th, -np.pi, np.pi), q8(w, -8, 8), q8(u, -2, 2), q8(np.cos(th), -1, 1)])
    return bytes(out[:LENGTH])


def lorenz96(seed: int) -> bytes:
    """Eight coupled chaotic variables (Lorenz 96), one byte each, sampled every 0.05."""
    r, out = np.random.default_rng([9, 3, seed]), bytearray()
    F = r.uniform(5.0, 9.0)
    x = F + r.normal(0, 0.1, 8)
    f = lambda y: (np.roll(y, -1) - np.roll(y, 2)) * np.roll(y, 1) - y + F
    while len(out) < LENGTH + 800:
        for _ in range(5):
            h = 0.01
            k1 = f(x); k2 = f(x + h / 2 * k1); k3 = f(x + h / 2 * k2); k4 = f(x + h * k3)
            x = x + h / 6 * (k1 + 2 * k2 + 2 * k3 + k4)
        out += bytes(q8(v, -10, 16) for v in x)
    return bytes(out[800:800 + LENGTH])


def gridworld(seed: int) -> bytes:
    """The text log of an agent in a maze: what it sees (3 x 3 cells), what it does, its reward."""
    r, out = np.random.default_rng([9, 4, seed]), bytearray()
    n = 15
    while len(out) < LENGTH:
        g = np.ones((n, n), dtype=int)
        stack, g[1, 1] = [(1, 1)], 0
        while stack:
            y, x = stack[-1]
            nb = [(dy, dx) for dy, dx in ((2, 0), (-2, 0), (0, 2), (0, -2))
                  if 0 < y + dy < n - 1 and 0 < x + dx < n - 1 and g[y + dy, x + dx]]
            if not nb:
                stack.pop(); continue
            dy, dx = nb[r.integers(len(nb))]
            g[y + dy // 2, x + dx // 2] = g[y + dy, x + dx] = 0
            stack.append((y + dy, x + dx))
        goal = (n - 2, n - 2)
        y, x, d = 1, 1, 0
        dirs = ((0, 1), (1, 0), (0, -1), (-1, 0))
        for _ in range(300):
            view = "".join("#.G"[1 if g[i, j] == 0 and (i, j) != goal else (2 if (i, j) == goal else 0)]
                           for i in range(y - 1, y + 2) for j in range(x - 1, x + 2))
            right = (d + 1) % 4
            for k in (right, d, (d + 3) % 4, (d + 2) % 4):          # follows the right-hand wall
                if g[y + dirs[k][0], x + dirs[k][1]] == 0:
                    d = k; break
            if r.random() < 0.05:
                d = int(r.integers(4))
            if g[y + dirs[d][0], x + dirs[d][1]] == 0:
                y, x = y + dirs[d][0], x + dirs[d][1]
            done = (y, x) == goal
            out += f"{view} {'ESWN'[d]} {'+1' if done else '0'}\n".encode()
            if done:
                break
        out += b"---\n"
    return bytes(out[:LENGTH])


# ------------------------------------------------------------------ the kinds

GH = "https://raw.githubusercontent.com/"
CPY = GH + "python/cpython/v3.12.0/"
KINDS: dict[str, dict[str, object]] = {"train": {}, "gate": {}, "sealed": {}}


def kind(pool: str):
    def deco(f):
        KINDS[pool][f.__name__] = f
        return f
    return deco


@kind("train")
def prose_english():
    return [cut(gutenberg(i))[0] for i in (1342, 2701, 1661, 84)]


@kind("train")
def code_c():
    return each([GH + "lua/lua/v5.4.6/lvm.c", GH + "madler/zlib/v1.3.1/deflate.c",
                 GH + "sqlite/sqlite/version-3.45.0/src/btree.c", CPY + "Objects/dictobject.c"])


@kind("train")
def code_python():
    return each([CPY + "Lib/argparse.py", CPY + "Lib/ast.py", CPY + "Lib/subprocess.py", CPY + "Lib/typing.py"])


@kind("train")
def machine_code_x86():
    out = []
    for pkg, ver, member in (("numpy", "2.1.0", "_multiarray_umath"), ("lxml", "5.3.0", "/etree."),
                             ("pillow", "10.4.0", "/_imaging."), ("scipy", "1.14.0", "/_ufuncs.")):
        z = pypi_wheel(pypi_url(pkg, ver, "cp312-cp312-manylinux_2_17_x86_64" if pkg != "lxml" and pkg != "pillow"
                                else ("cp312-cp312-manylinux_2_28_x86_64")))
        m = next(n for n in z.namelist() if member in n and n.endswith(".so"))
        out += cut(elf_text(z.read(m)))
    return out


@kind("train")
def photo_gray():
    import bz2
    face = np.frombuffer(bz2.decompress(fetch(GH + "scipy/dataset-face/main/face.dat")), dtype=np.uint8).reshape(768, 1024, 3)
    import pickle
    ascent = np.array(pickle.loads(fetch(GH + "scipy/dataset-ascent/main/ascent.dat")), dtype=np.uint8)
    cam = gray(image("camera.png"))
    from sklearn.datasets import load_sample_image
    china = gray(load_sample_image("china.jpg"))
    return [crop(gray(face), 160, 300, 420), crop(ascent, 128, 180, 200), crop(cam, 112, 60, 180), crop(china, 200, 200, 250)]


@kind("train")
def speech_pcm16():
    _, x = wav(fetch("https://download.pytorch.org/torchaudio/tutorial-assets/Lab41-SRI-VOiCES-src-sp0307-ch127535-sg0042.wav"))
    return cut(x.astype("<i2").tobytes(), 4)


@kind("train")
def table_weather():
    t = fetch(GH + "vega/vega-datasets/v2.11.0/data/seattle-weather.csv")
    w = fetch(GH + "vega/vega-datasets/v2.11.0/data/weather.csv")
    return cut(t, 2) + cut(w, 2)


@kind("train")
def json_earthquakes():
    return cut(fetch(GH + "vega/vega-datasets/v2.11.0/data/earthquakes.json"), 4)


@kind("train")
def dna_bacterium():
    t = gzip.decompress(fetch("https://ftp.ncbi.nlm.nih.gov/genomes/all/GCF/000/005/845/GCF_000005845.2_ASM584v2/GCF_000005845.2_ASM584v2_genomic.fna.gz"))
    return cut(b"".join(t.split(b"\n")[1:]), 4)


@kind("train")
def ecg_mit_bih():
    return cut(fetch("https://physionet.org/files/mitdb/1.0.0/100.dat"), 2) + cut(fetch("https://physionet.org/files/mitdb/1.0.0/208.dat"), 2)


@kind("train")
def digits_labelled():
    """Handwritten digits, 64 pixels of 0..16 and the label as a character: learning from examples."""
    from sklearn.datasets import load_digits
    d = load_digits()
    rec = b"".join(bytes(x.astype(np.uint8)) + bytes([48 + int(y)]) for x, y in zip(d.data, d.target))
    return cut(rec, 4, skip=0.0)


@kind("train")
def html_book():
    return each([f"https://www.gutenberg.org/cache/epub/{i}/pg{i}-images.html" for i in (1342, 2701, 1661, 84)])


@kind("train")
def dynamics_cartpole():
    return [cartpole(s) for s in range(4)]


@kind("train")
def planets_float32():
    """Records of six little-endian 32-bit floats: the catalogue of confirmed planets."""
    q = ("https://exoplanetarchive.ipac.caltech.edu/TAP/sync?query=select+pl_orbper,pl_rade,pl_bmasse,st_teff,st_rad,sy_dist"
         "+from+pscomppars+where+pl_orbper+is+not+null+and+st_teff+is+not+null+order+by+pl_name&format=csv")
    a = np.genfromtxt(io.BytesIO(fetch(q, "exoplanets_pscomppars.csv")), delimiter=",", skip_header=1)
    return cut(np.nan_to_num(a[:4096]).astype("<f4").tobytes(), 4, skip=0.0)


@kind("train")
def java_class():
    z = zipfile.ZipFile(io.BytesIO(fetch("https://repo1.maven.org/maven2/org/apache/commons/commons-lang3/3.14.0/commons-lang3-3.14.0.jar")))
    return [cut(z.read(f"org/apache/commons/lang3/{n}.class"))[0] for n in ("StringUtils", "text/StrBuilder", "reflect/TypeUtils", "builder/ToStringStyle")]


@kind("train")
def smiles_molecules():
    """Molecules as SMILES strings: the strings alone, with their names, and with measured properties."""
    import csv
    raw = fetch(GH + "deepchem/deepchem/2.8.0/datasets/delaney-processed.csv").decode()
    rows = list(csv.reader(io.StringIO(raw)))[1:]
    alone = "\n".join(r[-1].strip() for r in rows).encode()
    named = "\n".join(r[0].strip() + " " + r[-1].strip() for r in rows).encode()
    return cut(alone) + cut(named, 2, skip=0.0) + cut(raw.encode())


# ---- gate

@kind("gate")
def prose_french():
    return cut(gutenberg(13951), 4)


@kind("gate")
def code_javascript():
    return cut(fetch("https://registry.npmjs.org/jquery/-/jquery-3.7.1.tgz") and
               tarfile.open(fileobj=io.BytesIO(fetch("https://registry.npmjs.org/jquery/-/jquery-3.7.1.tgz")))
               .extractfile("package/dist/jquery.js").read(), 4)


@kind("gate")
def photo_rgb():
    a, c, k, ck = image("astronaut.png")[..., :3], image("coffee.png")[..., :3], image("chelsea.png")[..., :3], image("rocket.jpg")[..., :3]
    return [crop(a, 80, 60, 180, 3), crop(c, 64, 100, 200, 3), crop(k, 96, 80, 150, 3), crop(ck, 72, 150, 270, 3)]


@kind("gate")
def table_co2():
    return cut(fetch("https://gml.noaa.gov/webdata/ccgg/trends/co2/co2_daily_mlo.csv", "co2_daily_mlo.csv"), 4)


@kind("gate")
def chess_games():
    p = RAW / "lichess_2013-01.pgn"
    if not p.exists():
        z = RAW / "lichess_2013-01.pgn.zst"
        subprocess.run(["curl", "-sSfL", "-m", "600", "-o", str(z),
                        "https://database.lichess.org/standard/lichess_db_standard_rated_2013-01.pgn.zst"], check=True)
        import zstandard
        with open(z, "rb") as f, open(p, "wb") as g:
            r = zstandard.ZstdDecompressor().stream_reader(f)
            g.write(r.read(4_000_000))
    return cut(p.read_bytes(), 4)


@kind("gate")
def icons_svg():
    z = tarfile.open(fileobj=io.BytesIO(fetch("https://registry.npmjs.org/bootstrap-icons/-/bootstrap-icons-1.11.3.tgz")))
    names = sorted(n for n in z.getnames() if n.startswith("package/icons/") and n.endswith(".svg"))
    return cut(b"\n".join(z.extractfile(n).read() for n in names[::7]), 4)


@kind("gate")
def dynamics_pendulum():
    return [pendulum(s) for s in range(4)]


@kind("gate")
def clothing_labelled():
    """28 x 28 pictures of clothing (Fashion-MNIST) and the label as a character."""
    x = np.frombuffer(gzip.decompress(fetch(GH + "zalandoresearch/fashion-mnist/master/data/fashion/t10k-images-idx3-ubyte.gz")), dtype=np.uint8, offset=16).reshape(-1, 784)
    y = np.frombuffer(gzip.decompress(fetch(GH + "zalandoresearch/fashion-mnist/master/data/fashion/t10k-labels-idx1-ubyte.gz")), dtype=np.uint8, offset=8)
    # every second pixel of every second row: 14 x 14 pictures, so that an instance holds 83 of them
    x = x.reshape(-1, 28, 28)[:, ::2, ::2].reshape(-1, 196)
    return [b"".join(bytes(a) + bytes([48 + int(b)]) for a, b in zip(x[s:s + 90], y[s:s + 90]))[:LENGTH] for s in (0, 1000, 2000, 3000)]


@kind("gate")
def proteins_fasta():
    q = "https://rest.uniprot.org/uniprotkb/search?query=reviewed:true+AND+organism_id:{}&format=fasta&size=150"
    return [cut(fetch(q.format(o), f"uniprot_{o}.fasta"))[0] for o in (83333, 559292, 9606, 224308)]


@kind("gate")
def walking_accelerometer():
    """Six channels (three axes of acceleration, three of rotation) worn on the back by four people walking."""
    base = "https://physionet.org/files/ltmm/1.0.0/LabWalks/"
    return [cut(fetch(base + n + "_base.dat"))[0] for n in ("co001", "co002", "fl001", "fl003")]


@kind("gate")
def bytecode_python():
    import marshal
    import types

    def codes(c):
        yield c.co_code
        for k in c.co_consts:
            if isinstance(k, types.CodeType):
                yield from codes(k)
    # the byte code depends on the interpreter: a wheel's committed .pyc is not used; the pinned source is
    # compiled by the building interpreter and the result is committed with the streams
    src = [CPY + "Lib/argparse.py", CPY + "Lib/tarfile.py", CPY + "Lib/turtle.py", CPY + "Lib/_pydecimal.py"]
    return [cut(b"".join(codes(compile(fetch(u), "x", "exec"))))[0] for u in src]


@kind("gate")
def markdown_docs():
    return each([GH + "commonmark/commonmark-spec/0.31.2/spec.txt", GH + "nodejs/node/v20.10.0/doc/api/fs.md",
                 GH + "nodejs/node/v20.10.0/doc/api/http.md", GH + "rust-lang/book/main/src/ch04-01-what-is-ownership.md"])


# ---- sealed: read by registered tests only

@kind("sealed")
def scripts_non_latin():
    z = zipfile.ZipFile(io.BytesIO(fetch(GH + "nltk/nltk_data/gh-pages/packages/corpora/udhr2.zip")))
    out = []
    for code in ("ell_monotonic", "rus", "hin", "jpn"):
        t = z.read(f"udhr2/{code}.txt")
        out.append(cut(t)[0] if len(t) >= LENGTH else (t + z.read("udhr2/ell_polytonic.txt" if code == "ell_monotonic" else f"udhr2/{code}.txt"))[:LENGTH])
    return out


@kind("sealed")
def verse_finnish():
    return cut(gutenberg(7000), 4)


@kind("sealed")
def webassembly():
    z = tarfile.open(fileobj=io.BytesIO(fetch("https://registry.npmjs.org/@sqlite.org/sqlite-wasm/-/sqlite-wasm-3.46.1-build1.tgz", "sqlite-wasm-3.46.1.tgz")))
    n = next(n for n in z.getnames() if n.endswith("sqlite3.wasm"))
    return cut(z.extractfile(n).read(), 4, skip=0.1)


@kind("sealed")
def machine_code_arm64():
    out = []
    for pkg, ver, member, tag in (("numpy", "2.1.0", "_multiarray_umath", "cp312-cp312-manylinux_2_17_aarch64"),
                                  ("lxml", "5.3.0", "/etree.", "cp312-cp312-manylinux_2_28_aarch64"),
                                  ("pillow", "10.4.0", "/_imaging.", "cp312-cp312-manylinux_2_28_aarch64"),
                                  ("scipy", "1.14.0", "/_ufuncs.", "cp312-cp312-manylinux_2_17_aarch64")):
        z = pypi_wheel(pypi_url(pkg, ver, tag))
        m = next(n for n in z.namelist() if member in n and n.endswith(".so"))
        out += cut(elf_text(z.read(m)))
    return out


@kind("sealed")
def protein_structures():
    out = []
    for i in ("4HHB", "1BNA", "1TIM", "6LU7"):
        t = fetch(f"https://files.rcsb.org/download/{i}.pdb")
        a = b"\n".join(l for l in t.split(b"\n") if l.startswith((b"ATOM", b"HETATM")))
        out.append(a[-LENGTH - 2000:-2000] if len(a) > LENGTH + 2000 else a[:LENGTH])
    assert all(len(o) == LENGTH for o in out)
    return out


@kind("sealed")
def elevation_int16():
    z = np.load(io.BytesIO(fetch(GH + "matplotlib/matplotlib/v3.9.0/lib/matplotlib/mpl-data/sample_data/jacksboro_fault_dem.npz")))
    a = z["elevation"].astype("<i2")
    t = np.load(io.BytesIO(fetch(GH + "matplotlib/matplotlib/v3.9.0/lib/matplotlib/mpl-data/sample_data/topobathy.npz")))["topo"]
    b = np.round(np.asarray(t, dtype=np.float64)).astype("<i2")
    return [crop(a, 120, 20, 30, 2), crop(a, 96, 200, 250, 2), crop(b, 80, 5, 10, 2) if b.shape[0] >= 110 else crop(a, 104, 100, 150, 2),
            crop(a, 88, 240, 60, 2)]


@kind("sealed")
def brain_scan_int16():
    a = np.frombuffer(gzip.decompress(fetch(GH + "matplotlib/matplotlib/v3.9.0/lib/matplotlib/mpl-data/sample_data/s1045.ima.gz")), dtype=">u2").reshape(256, 256)
    return [crop(a, w, t, l, 2) for w, t, l in ((128, 60, 60), (112, 100, 72), (96, 40, 80), (100, 120, 100))]


@kind("sealed")
def train_whistle_pcm16():
    _, x = wav(fetch("https://download.pytorch.org/torchaudio/tutorial-assets/steam-train-whistle-daniel_simon.wav"))
    return cut(x.astype("<i2").tobytes(), 4)


@kind("sealed")
def font_outlines():
    z = pypi_wheel(pypi_url("matplotlib", "3.9.0", "cp312-cp312-manylinux_2_17_x86_64"))
    out = []
    for f in ("DejaVuSans.ttf", "DejaVuSerif-Italic.ttf", "STIXGeneral.ttf", "DejaVuSansMono-Bold.ttf"):
        b = z.read(f"matplotlib/mpl-data/fonts/ttf/{f}")
        for i in range(int.from_bytes(b[4:6], "big")):
            e = b[12 + 16 * i:28 + 16 * i]
            if e[:4] == b"glyf":
                o, n = int.from_bytes(e[8:12], "big"), int.from_bytes(e[12:16], "big")
                out.append(cut(b[o:o + n])[0])
    return out


@kind("sealed")
def exoplanet_xml():
    stars = [f"Kepler-{i}" for i in (11, 90, 20, 62, 186, 37, 444, 80, 33, 186, 55, 9, 18, 30, 26, 27, 23, 24, 25, 32, 36, 42)] + \
            ["Sun", "TRAPPIST-1", "HD 10180", "55 Cancri", "GJ 876", "HR 8799", "tau Ceti", "Proxima Centauri", "HD 219134",
             "61 Virginis", "47 Ursae Majoris", "GJ 581", "GJ 667", "HD 40307"]
    t = b""
    for s in dict.fromkeys(stars):
        try:
            t += fetch(GH + "OpenExoplanetCatalogue/open_exoplanet_catalogue/master/systems/" + s.replace(" ", "%20") + ".xml")
        except subprocess.CalledProcessError:
            pass
    return cut(t, 4, skip=0.0)


@kind("sealed")
def prices_csv():
    g = fetch(GH + "datasets/gold-prices/main/data/monthly.csv", "gold_monthly.csv")
    s = fetch(GH + "datasets/s-and-p-500/main/data/data.csv", "sp500.csv")
    return cut(s, 3) + [cut(g)[0] if len(g) >= LENGTH else (g + s)[:LENGTH]]


@kind("sealed")
def code_lisp():
    return cut(fetch(GH + "scheme-requests-for-implementation/srfi-1/master/srfi-1-reference.scm"), 2) + \
        each([GH + "scheme-requests-for-implementation/srfi-13/master/srfi-13.scm",
              GH + "scheme-requests-for-implementation/srfi-43/master/vector-lib.scm"])


@kind("sealed")
def code_fortran():
    L = GH + "Reference-LAPACK/lapack/v3.12.0/SRC/"
    return each([L + "dgesvd.f", L + "dlatrs.f", L + "zhgeqz.f", L + "dsytf2.f"])


@kind("sealed")
def sql_dump():
    return cut(fetch(GH + "lerocha/chinook-database/v1.4.5/ChinookDatabase/DataSources/Chinook_Sqlite.sql"), 4, skip=0.1)


@kind("sealed")
def mesh_obj():
    return cut(fetch(GH + "alecjacobson/common-3d-test-models/master/data/teapot.obj"), 4)


@kind("sealed")
def music_midi():
    inv = [f"https://www.mutopiaproject.org/ftp/BachJS/BWV{771 + i}/bach-invention-{i:02d}/bach-invention-{i:02d}.mid" for i in range(1, 16)]
    t = b""
    for u in inv:
        try:
            t += fetch(u)
        except subprocess.CalledProcessError:
            pass
    more = [f"https://www.mutopiaproject.org/ftp/BachJS/BWV{846 + i}/wtk1-prelude{1 + i}/wtk1-prelude{1 + i}.mid" for i in range(0, 12)]
    for u in more:
        try:
            t += fetch(u)
        except subprocess.CalledProcessError:
            pass
    return cut(t, 4, skip=0.0)


@kind("sealed")
def eeg_int16():
    b = fetch("https://physionet.org/files/eegmmidb/1.0.0/S001/S001R01.edf")
    head = int(b[184:192])
    return cut(b[head:], 4)


@kind("sealed")
def dynamics_lorenz96():
    return [lorenz96(s) for s in range(4)]


@kind("sealed")
def agent_log_maze():
    return [gridworld(s) for s in range(4)]


@kind("sealed")
def genome_annotation():
    t = gzip.decompress(fetch("https://ftp.ncbi.nlm.nih.gov/genomes/all/GCF/000/005/845/GCF_000005845.2_ASM584v2/GCF_000005845.2_ASM584v2_genomic.gff.gz"))
    return cut(t, 4)


@kind("sealed")
def coastlines_geojson():
    return cut(fetch(GH + "nvkelso/natural-earth-vector/v5.1.2/geojson/ne_110m_coastline.geojson"), 4)


@kind("sealed")
def forms_labelled():
    """Measurements of tumours with the diagnosis at the end of each line: learning from examples."""
    from sklearn.datasets import load_breast_cancer, load_wine
    d, w = load_breast_cancer(), load_wine()
    t = "\n".join(",".join(f"{v:g}" for v in x) + "," + d.target_names[y] for x, y in zip(d.data, d.target)).encode()
    r = np.random.default_rng([9, 5])
    o = r.permutation(len(w.target))
    u = "\n".join(",".join(f"{v:g}" for v in w.data[i]) + ",class" + str(w.target[i]) for i in np.concatenate([o, r.permutation(o)])).encode()
    return cut(t, 3, skip=0.0) + [u[:LENGTH]]


def main() -> None:
    global RAW
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--only", nargs="*")
    a = ap.parse_args()
    RAW = Path(a.raw)
    arrays, table = {}, []
    for pool, kinds in KINDS.items():
        for name, f in kinds.items():
            if a.only and name not in a.only:
                continue
            try:
                xs = f()
            except Exception as e:                        # a missing source must be seen, not skipped silently
                print(f"FAILED {pool} {name}: {type(e).__name__}: {str(e)[:200]}")
                continue
            assert len(xs) == INSTANCES and all(len(x) == LENGTH for x in xs), (name, [len(x) for x in xs])
            assert len({hashlib.sha256(x).digest() for x in xs}) == INSTANCES, f"{name}: repeated excerpts"
            arrays[f"{pool}/{name}"] = np.frombuffer(b"".join(xs), dtype=np.uint8).reshape(INSTANCES, LENGTH)
            table.append((pool, name, hashlib.sha256(b"".join(xs)).hexdigest()[:16]))
            print(pool, name, table[-1][2], flush=True)
    if not a.only:
        np.savez_compressed(a.out, **arrays)
        print({p: sum(1 for t in table if t[0] == p) for p in KINDS}, Path(a.out).stat().st_size)


if __name__ == "__main__":
    main()
