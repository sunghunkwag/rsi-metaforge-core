"""Fetches records of the real world for the mind to live in, and what people once wrote for machines. The program does this, never the mind.

    python -m studies.liquid_mind.fetch --data runs/liquid_mind/data --room 3000

Every call adds stretches of the records that are not there yet until they fill `room` megabytes; where they already do, the oldest give way to others. It needs `pip install numcodecs pyarrow soundfile av`.

weather   ERA5 as prepared by WeatherBench 2 (gs://weatherbench2/datasets/era5, Copernicus Climate Change Service): the whole globe every six hours, 1959 to 2023
speech    LibriSpeech (Hugging Face `openslr/librispeech_asr`, CC BY 4.0): people reading aloud, kept as what an ear would send on: the loudness of 64 bands, fifty times a second
robot     DROID (Hugging Face `lerobot/droid_1.0.1`): a real robot arm led by people, what two of its cameras saw, where its joints were and what they were told to do, fifteen times a second
books     what somebody types who knows the machines of `machines.py`: see `books.py`; made once, a few megabytes. Chemistry needs `pip install rdkit`, circuits `apt-get install -y libngspice0`
"""
from __future__ import annotations

import argparse
import glob
import io
import json
import os
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor

import numpy as np

from . import books

ERA5 = "https://storage.googleapis.com/weatherbench2/datasets/era5/1959-2023_01_10-6h-240x121_equiangular_with_poles_conservative.zarr"
HUB = "https://huggingface.co/datasets/{}/resolve/main/{}"
STEPS, DAYS = 93544, 120
# what is taken from the weather, on which pressure levels (places among 50, 100, 150, 200, 250, 300, 400, 500, 600, 700, 850, 925, 1000 hPa), and between which marks it is written down in a byte
SKY = (("2m_temperature", None, 215, 320), ("mean_sea_level_pressure", None, 95000, 105000), ("10m_u_component_of_wind", None, -25, 25), ("10m_v_component_of_wind", None, -25, 25),
       ("total_column_water_vapour", None, 0, 70), ("total_cloud_cover", None, 0, 1), ("total_precipitation_6hr", None, 0, .02), ("geopotential", (3, 7, 10), None, None))
HEIGHTS = {3: (100000, 125000), 7: (46000, 59000), 10: (9000, 16500)}
BANDS, RATE = 64, 16000


def get(url: str, first: int | None = None, last: int | None = None, tries: int = 5) -> bytes:
    for i in range(tries):
        try:
            ask = urllib.request.Request(url, headers={"User-Agent": "liquid-mind", **({} if first is None else {"Range": f"bytes={first}-{last}"})})
            with urllib.request.urlopen(ask, timeout=60) as f:
                return f.read()
        except OSError:
            if i == tries - 1:
                raise
            time.sleep(2 ** i)


def put(path: str, x: np.ndarray):
    """A file is there only when it is whole."""
    with open(path + ".new", "wb") as f:
        np.save(f, x)
    os.replace(path + ".new", path)


def byte(x: np.ndarray, low: float, high: float) -> np.ndarray:
    return np.nan_to_num(np.clip((x - low) * (255 / (high - low)), 0, 255)).astype(np.uint8)


# ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ weather
def weather(folder: str, dice: np.random.Generator) -> str:
    """Four months of the whole globe: (moments, what is told, latitudes from north to south, longitudes)."""
    from numcodecs import Blosc
    first = int(dice.integers(0, STEPS // 8 - DAYS // 2))
    name = np.datetime_as_string(np.datetime64("1959-01-01") + np.timedelta64(first * 2, "D"))
    blosc, many = Blosc(), sum(len(at or (0,)) for _, at, _, _ in SKY)
    out = np.zeros((DAYS * 4, many, 121, 240), np.uint8)

    def piece(job):
        k, row, (what, at, low, high) = job
        x = np.frombuffer(blosc.decode(get(f"{ERA5}/{what}/{first + k}.0.0" + (".0" if at else ""))), "<f4")
        x = x.reshape((8, 13, 240, 121) if at else (8, 240, 121)).swapaxes(-1, -2)[..., ::-1, :]
        for j, level in enumerate(at or (None,)):
            y, (a, z) = (x, (low, high)) if level is None else (x[:, level], HEIGHTS[level])
            out[k * 8:k * 8 + 8, row + j] = byte(np.sqrt(np.maximum(y, 0)), 0, high ** .5) if what.startswith("total_prec") else byte(y, a, z)
    jobs, row = [], 0
    for sky in SKY:
        jobs += [(k, row, sky) for k in range(DAYS // 2)]
        row += len(sky[1] or (0,))
    with ThreadPoolExecutor(12) as crew:
        list(crew.map(piece, jobs))
    put(f"{folder}/weather/{name}.npy", out)
    return name


# ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- speech
def ear() -> np.ndarray:
    """Bands as an ear hears them: narrow below, wide above. (bands, frequencies)"""
    mel = lambda f: 2595 * np.log10(1 + f / 700)                                                                                                                                                             # noqa: E731
    edge = 700 * (10 ** (np.linspace(mel(60), mel(7800), BANDS + 2) / 2595) - 1)
    f = np.arange(257) * (RATE / 512)
    return np.stack([np.maximum(0, np.minimum((f - a) / (b - a), (c - f) / (c - b))) for a, b, c in zip(edge[:-2], edge[1:-1], edge[2:])]).astype(np.float32)


def hear(x: np.ndarray, bands: np.ndarray) -> np.ndarray:
    """A sound wave as the loudness of every band, fifty times a second, in a byte."""
    n = (len(x) - 512) // 160
    if n < 2:
        return np.zeros((0, BANDS), np.uint8)
    frames = np.lib.stride_tricks.sliding_window_view(x, 512)[::160][:n // 2 * 2] * np.hanning(512).astype(np.float32)
    p = (np.abs(np.fft.rfft(frames, axis=1)) ** 2).astype(np.float32) @ bands.T
    return byte(np.log(p.reshape(-1, 2, BANDS).mean(1) + 1e-6), -8, 8)


def speech(folder: str, dice: np.random.Generator) -> str:
    """One part of the readings: (moments, bands), and where every reading begins, with a number for whoever reads."""
    import pyarrow.parquet as pq
    import soundfile
    parts = ["test.clean/0000", "test.other/0000", "validation.clean/0000", "validation.other/0000"] + [f"train.clean.100/{i:04d}" for i in range(14)]
    there = {os.path.basename(p)[:-4] for p in glob.glob(f"{folder}/speech/*.npy")}
    part = next((p for p in dice.permutation(parts) if p.replace("/", "-") not in there), None)
    if part is None:
        return ""
    table, bands = pq.ParquetFile(io.BytesIO(get(HUB.format("openslr/librispeech_asr", f"all/{part}.parquet")))), ear()
    heard, begins, at = [], [], 0
    for batch in table.iter_batches(64, columns=["audio", "speaker_id"]):
        for r in batch.to_pylist():
            x, rate = soundfile.read(io.BytesIO(r["audio"]["bytes"]), dtype="float32")
            if rate == RATE and x.ndim == 1:
                h = hear(x, bands)
                begins.append((at, int(r["speaker_id"])))
                heard.append(h)
                at += len(h)
    name = part.replace("/", "-")
    put(f"{folder}/speech/{name}.begins", np.array(begins))
    put(f"{folder}/speech/{name}.npy", np.concatenate(heard))
    return name


# -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- robot
class Far(io.RawIOBase):
    """A large file far away, of which only the parts that are read are fetched."""

    def __init__(self, url: str, block: int = 4 << 20):
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "liquid-mind", "Range": "bytes=0-0"}), timeout=60) as f:
            self.url, self.size = f.url, int(f.headers["Content-Range"].split("/")[1])
        self.block, self.at, self.blocks = block, 0, {}

    def readable(self):
        return True

    def seekable(self):
        return True

    def tell(self):
        return self.at

    def seek(self, to, whence=0):
        self.at = to + (0, self.at, self.size)[whence]
        return self.at

    def read(self, n=-1):
        n = self.size - self.at if n is None or n < 0 else min(n, self.size - self.at)
        out = b""
        while n > 0:
            k, off = divmod(self.at, self.block)
            if k not in self.blocks:
                if len(self.blocks) > 8:
                    self.blocks.pop(next(iter(self.blocks)))
                self.blocks[k] = get(self.url, k * self.block, min((k + 1) * self.block, self.size) - 1)
            part = self.blocks[k][off:off + n]
            out, n, self.at = out + part, n - len(part), self.at + len(part)
        return out

    def readinto(self, b):
        x = self.read(len(b))
        b[:len(x)] = x
        return len(x)


def film(url: str, start: float, frames: int) -> np.ndarray:
    """So many frames of a film from a moment on, each made small: (frames, 48, 96, 3)."""
    import av
    out, n = np.zeros((frames, 48, 96, 3), np.uint8), 0
    with av.open(Far(url)) as f:
        stream = f.streams.video[0]
        stream.codec_context.thread_type = "AUTO"
        f.seek(int(max(start - .01, 0) / stream.time_base), stream=stream)
        for frame in f.decode(stream):
            if float(frame.pts * stream.time_base) < start - .02:
                continue
            out[n] = frame.reformat(width=96, height=48, format="rgb24", interpolation="AREA").to_ndarray()
            n += 1
            if n == frames:
                break
    return out[:n]


def robot(folder: str, dice: np.random.Generator, frames: int = 9000) -> str:
    """Ten minutes of work of a robot arm: what two cameras saw, one above the other; where its joints, its hand and its grip were; what they were told to do; what the record says it earned; where every piece
    of work ends."""
    import pyarrow.parquet as pq
    index = f"{folder}/robot/index.npz"
    if not os.path.exists(index):
        cols = ["episode_index", "length", "data/chunk_index", "data/file_index", "dataset_from_index"] + [f"videos/observation.images.{c}/{k}" for c in ("wrist_left", "exterior_1_left") for k in ("chunk_index", "file_index", "from_timestamp")]
        t = pq.ParquetFile(io.BytesIO(get(HUB.format("lerobot/droid_1.0.1", "meta/episodes/chunk-000/file-000.parquet")))).read(columns=cols)
        with open(index + ".new", "wb") as f:
            np.savez(f, **{c.replace("/", "|"): np.array(t[c]) for c in cols})
        os.replace(index + ".new", index)
    e = {k.replace("|", "/"): v for k, v in np.load(index).items()}
    eyes = [f"videos/observation.images.{c}/" for c in ("wrist_left", "exterior_1_left")]
    i = int(dice.integers(len(e["length"]) - 200))
    files = lambda j: tuple(int(e[k][j]) for k in ("data/chunk_index", "data/file_index", *(eye + w for eye in eyes for w in ("chunk_index", "file_index"))))                                     # noqa: E731
    z = i
    while z < len(e["length"]) and files(z) == files(i) and e["length"][i:z + 1].sum() <= frames:       # pieces of work that lie side by side in the same files
        z += 1
    if z - i < 5:
        return ""
    many, c = int(e["length"][i:z].sum()), files(i)
    table = pq.ParquetFile(Far(HUB.format("lerobot/droid_1.0.1", f"data/chunk-{c[0]:03d}/file-{c[1]:03d}.parquet")))
    table = table.read(columns=["index", "observation.state", "observation.state.cartesian_position", "action.joint_velocity", "action.gripper_position", "reward", "is_terminal"])
    at = np.array(table["index"])
    rows = np.flatnonzero((at >= e["dataset_from_index"][i]) & (at < e["dataset_from_index"][i] + many))
    rows = rows[np.argsort(at[rows])]
    flat = lambda k: np.stack([np.atleast_1d(np.asarray(v, np.float32)) for v in table[k].take(rows).to_pylist()])                                                                              # noqa: E731
    saw = [film(HUB.format("lerobot/droid_1.0.1", f"{eye[:-1]}/chunk-{c[2 + 2 * k]:03d}/file-{c[3 + 2 * k]:03d}.mp4"), float(e[eye + "from_timestamp"][i]), many) for k, eye in enumerate(eyes)]
    many = min(many, len(rows), *map(len, saw))
    ends = np.zeros(many, np.float32)
    ends[[k for k in np.cumsum(e["length"][i:z]) - 1 if k < many]] = 1
    grip = flat("action.gripper_position")[:many]
    name = f"{i:06d}-{z - 1:06d}"
    told = np.concatenate([flat("observation.state")[:many], flat("observation.state.cartesian_position")[:many], np.clip(flat("action.joint_velocity")[:many], -1, 1), np.clip(2 * grip - 1, -1, 1),
                           flat("reward")[:many], ends[:, None], flat("is_terminal")[:many]], 1)
    put(f"{folder}/robot/{name}.told", told)
    put(f"{folder}/robot/{name}.npy", np.concatenate([x[:many] for x in saw], 1))
    return name


# -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- all
KINDS = {"weather": (weather, .35), "speech": (speech, .15), "robot": (robot, .5)}


def held(folder: str, kind: str) -> list:
    """The files of a kind, oldest first, each with its megabytes."""
    return sorted((os.path.getmtime(p), p, sum(os.path.getsize(q) for q in glob.glob(glob.escape(p[:-4]) + ".*")) / 1e6) for p in glob.glob(f"{folder}/{kind}/*.npy"))


def main():
    a = argparse.ArgumentParser(description="Records of the real world for the mind to live in.")
    a.add_argument("--data", default="runs/liquid_mind/data")
    a.add_argument("--room", type=float, default=3000, help="megabytes")
    a.add_argument("--kinds", default="books,weather,speech,robot")
    a.add_argument("--seed", type=int, default=None)
    a = a.parse_args()
    dice, kinds = np.random.default_rng(a.seed), [k for k in a.kinds.split(",") if k in KINDS]
    for kind in books.BOOKS if "books" in a.kinds.split(",") else ():
        if not os.path.exists(f"{a.data}/{kind}/book.json"):
            began = time.time()
            try:
                print(json.dumps({"kind": kind, "sessions": books.write(a.data, kind, get), "seconds": round(time.time() - began, 1)}), flush=True)
            except Exception as e:                                                             # noqa: BLE001 - what cannot be made now may be made the next time
                print(f"{kind}: {e!r}"[:300], flush=True)
    for kind in kinds:
        os.makedirs(f"{a.data}/{kind}", exist_ok=True)
    todo = {k: a.room * KINDS[k][1] / sum(KINDS[j][1] for j in kinds) for k in kinds}
    more = {k: True for k in kinds}
    first = True
    while any(more.values()):
        for kind in [k for k in kinds if more[k]]:
            files = held(a.data, kind)
            full = sum(f[2] for f in files) + max([f[2] for f in files], default=0) > todo[kind]
            if full and not first:
                more[kind] = False
                continue
            began = time.time()
            try:
                name = KINDS[kind][0](a.data, dice)
            except Exception as e:                                                             # noqa: BLE001 - what cannot be reached now may be there the next time
                print(f"{kind}: {e!r}"[:300], flush=True)
                more[kind] = False
                continue
            more[kind] = bool(name) or kind == "robot"
            print(json.dumps({"kind": kind, "name": name, "seconds": round(time.time() - began, 1)}), flush=True)
            files = held(a.data, kind)
            while len(files) > 1 and sum(f[2] for f in files) > todo[kind]:                    # who has a file open keeps it until it is closed
                for p in glob.glob(glob.escape(files.pop(0)[1][:-4]) + ".*"):
                    os.unlink(p)
        first = False


if __name__ == "__main__":
    main()
