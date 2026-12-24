"""Keeping a life and taking it up again, to the last bit: weights, optimizer, library, field and earlier selves; and for every worker its bodies, its generators and its worlds, which are opened anew and live through the same moves once more.

A folder holds `last` and `before`. A new checkpoint is written beside them and changes places with them only when all workers are done, so there is a whole one at every moment. The files are read with pickle: only for files this program wrote.
"""
from __future__ import annotations

import io
import json
import os
import shutil
import subprocess
import tempfile
import time
import zlib
from concurrent.futures import ThreadPoolExecutor

import torch

BRANCH = "many-worlds/life"                                      # the newest checkpoint, on a branch of its own
PART = 90_000_000                                                # GitHub takes files up to 100 MB


def write(path, x):
    f = io.BytesIO()
    torch.save(x, f)
    with open(path, "wb") as g:
        g.write(zlib.compress(f.getbuffer(), 1))


def read(path):
    with open(path, "rb") as f:
        return torch.load(io.BytesIO(zlib.decompress(f.read())), map_location="cpu", weights_only=False)


def cpu(x):
    return {k: v.detach().cpu() if torch.is_tensor(v) else v for k, v in x.items()}


# ------------------------------------------------------------ what there is to keep
SHARED = ("moments", "windows", "visits", "been", "past", "strange", "firsts")


def names(m, opt):
    """What the weights are called, in the order in which the optimizer counts them."""
    of = {id(p): k for k, p in m.named_parameters()}
    return [of[id(p)] for g in opt.param_groups for p in g["params"]]


def mind(life):
    r, s = life.rule, life.skills
    return dict(size=life.c.save(), seed=life.seed, weights=cpu(life.m.state_dict()), opt=r.opt.state_dict(), names=names(life.m, r.opt), rule=dict(steps=r.steps, skipped=r.skipped), skills=dict(s.__dict__), selves=life.selves,
                field=life.sides[0].field.cpu(), **{k: getattr(life, k) for k in SHARED})


def worker(life):
    at = {id(p): i for i, p in enumerate(life.parties)}
    sides = [dict(st=cpu({k: v for k, v in x.st.tensors().items() if k != "total"}), room=x.st.room, field=x.field.cpu(), body=[b and (at[id(b[0])], b[1]) for b in x.body], fresh=x.fresh) for x in life.sides]
    return dict(size=life.c.save(), ranks=life.link.ranks, sides=sides, parties=life.parties, queue=[{k: v for k, v in q.items() if k != "party"} for q in life.queue], gen=life.gen.get_state(), rng=life.rng, usual_gain=life.rule.usual_gain,
                old={k: v.to(torch.bfloat16) if v.is_floating_point() else v for k, v in cpu(life.old.state_dict()).items()}, changed=life.changed, pulse=dict(life.pulse), beat=life.beat)


def keep(life):
    """Called by all workers at the same window."""
    new, last, before = (os.path.join(life.folder, x) for x in ("new", "last", "before"))
    if life.link.rank == 0:
        shutil.rmtree(new, ignore_errors=True)
        os.makedirs(new)
    life.link.tell(None)
    write(os.path.join(new, f"worker_{life.link.rank}.bin"), worker(life))
    life.link.tell(None)
    if life.link.rank == 0:
        write(os.path.join(new, "mind.bin"), mind(life))
        with open(os.path.join(new, "now.json"), "w") as f:
            json.dump(dict(windows=life.windows, moments=life.moments, visits=life.visits, worlds=len(life.been), workers=life.link.ranks, when=time.strftime("%Y-%m-%d %H:%M UTC", time.gmtime())), f)
        shutil.rmtree(before, ignore_errors=True)
        if os.path.exists(last):
            os.rename(last, before)
        os.rename(new, last)
    life.link.tell(None)


# ------------------------------------------------------------ taking it up
def newest(folder):
    """The newest whole checkpoint in a folder, or None."""
    found = []
    for x in ("last", "new", "before"):
        try:
            found.append((json.load(open(os.path.join(folder, x, "now.json")))["windows"], os.path.join(folder, x)))
        except (OSError, ValueError, KeyError):
            pass
    return max(found)[1] if found else None


def carry(old, new):
    """The program changed, the mind goes on: whatever has the same name is taken over, as far as it reaches when its shape is another one."""
    out, same = {}, True
    for k, v in new.items():
        x = old.get(k)
        if x is not None and x.shape == v.shape:
            out[k] = x.to(v.dtype)
        else:
            same, out[k] = False, v.clone()
            if x is not None and x.ndim == v.ndim:
                part = tuple(slice(0, min(a, b)) for a, b in zip(x.shape, v.shape))
                out[k][part] = x[part].to(v.dtype).to(v.device)
    return out, same and len(old) == len(new)


def carry_steps(m, opt, old, called):
    """What the gradient rule remembers of every weight that is still there and has its old shape. The rule itself is the one of the present program."""
    now, place = names(m, opt), {k: i for i, k in enumerate(called or [])}
    if called is None and len(old["state"]) == len(now):
        place = {k: i for i, k in enumerate(now)}
    shape, state = {k: p.shape for k, p in m.named_parameters()}, {}
    for i, k in enumerate(now):
        x = old["state"].get(place.get(k))
        if x is not None and all(y.shape == shape[k] for y in x.values() if torch.is_tensor(y) and y.ndim):
            state[i] = x
    opt.load_state_dict(dict(state=state, param_groups=opt.state_dict()["param_groups"]))


def take_up(life, folder, visits=True) -> str:
    """Goes on with the newest life of the folder. With `visits`, and with as many workers and seats as before, every body goes on where it was; otherwise they begin new visits. Returns what happened."""
    at = newest(folder)
    if at is None:
        return "a mind is born"
    dev, x = life.device, read(os.path.join(at, "mind.bin"))
    weights, same = carry(x["weights"], life.m.state_dict())
    life.m.load_state_dict(weights)
    r, s = life.rule, life.skills
    carry_steps(life.m, r.opt, x["opt"], x.get("names"))
    if x["weights"]["library"].shape == life.m.library.shape:
        s.__dict__.update(x["skills"])
    r.steps, r.skipped = x["rule"]["steps"], x["rule"]["skipped"]
    if x["field"].shape == life.sides[0].field.shape:
        life.sides[0].field = x["field"].to(dev)
    life.selves = [{k: v.to(torch.bfloat16) if v.is_floating_point() else v for k, v in carry(y, life.old.state_dict())[0].items()} for y in x["selves"]]
    life.old.load_state_dict(life.selves[-1])
    for k in SHARED:
        setattr(life, k, x[k])
    path = os.path.join(at, f"worker_{life.link.rank}.bin")
    ok = visits and same and os.path.exists(path)
    if ok:
        try:
            y = read(path)
            ok = y["ranks"] == life.link.ranks and y["size"] == life.c.save() == x["size"]
        except Exception as e:                                   # noqa: BLE001  (the program changed so much that bodies cannot be read)
            life.say(f"bodies could not be read: {e!r}"[:200])
            ok = False
    if not all(life.link.tell(ok)):
        return f"the mind goes on after {life.windows} windows and {life.visits} visits; its bodies begin new visits"
    life.parties, life.rng, r.usual_gain, life.changed, life.beat = y["parties"], y["rng"], y["usual_gain"], y["changed"], y["beat"]
    life.pulse.update(y["pulse"])
    life.gen.set_state(y["gen"])
    life.old.load_state_dict(y["old"])
    for side, z in zip(life.sides, y["sides"]):
        side.st.room = z["room"]
        side.st.load(z["st"])
        side.body, side.fresh, side.field = [b and (life.parties[b[0]], b[1]) for b in z["body"]], z["fresh"], z["field"].to(dev)
    with ThreadPoolExecutor(4) as ex:
        same = list(ex.map(lambda p: p.again(os.path.join(life.folder, "cache")), life.parties))
    for side in life.sides:
        side.lay = side.lay_out(dev)
    life.queue.extend(life.order(q) for q in y["queue"])
    odd = [p.id for p, z in zip(life.parties, same) if not z]
    return f"life goes on after {life.windows} windows and {life.visits} visits, every body where it was" + (f"; but {odd} did not repeat themselves" if odd else "")


# ------------------------------------------------------------ the branch of the newest checkpoint
def run(*a, cwd=None):
    return subprocess.run(a, cwd=cwd, check=True, capture_output=True, text=True).stdout.strip()


def parts(at, to):
    """The files of a checkpoint in parts below GitHub's limit."""
    for name in sorted(os.listdir(at)):
        with open(os.path.join(at, name), "rb") as f:
            for k in range(1 << 20):
                b = f.read(PART)
                if not b and k:
                    break
                with open(os.path.join(to, name if name.endswith(".json") else f"{name}.{k:02d}"), "wb") as g:
                    g.write(b)


def joined(at, to):
    os.makedirs(to, exist_ok=True)
    for name in sorted(os.listdir(at)):
        stem, _, k = name.rpartition(".")
        if k.isdigit():
            with open(os.path.join(at, name), "rb") as f, open(os.path.join(to, stem), "wb" if int(k) == 0 else "ab") as g:
                shutil.copyfileobj(f, g)
        elif name == "now.json":
            shutil.copy(os.path.join(at, name), to)


def push(folder, url, name="Intelligence Research Project", email="sunghunkwag@users.noreply.github.com"):
    """The newest checkpoint as the only commit of its branch: the one before it does not stay behind."""
    at = newest(folder)
    with tempfile.TemporaryDirectory(dir=folder) as room:
        parts(at, room)
        now = json.load(open(os.path.join(at, "now.json")))
        with open(os.path.join(room, "README.md"), "w") as f:
            f.write(f"# The newest checkpoint of the mind in `studies/many_worlds`\n\nAfter {now['visits']:,} visits to {now['worlds']:,} worlds and {now['moments']:,} moments ({now['when']}). Written by `python -m studies.many_worlds --push`, "
                    "read by `python -m studies.many_worlds`, which fetches this branch by itself when it finds no life of its own.\n")
        run("git", "init", "-q", "-b", "life", cwd=room)
        run("git", "add", "-A", cwd=room)
        run("git", "-c", f"user.name={name}", "-c", f"user.email={email}", "commit", "-q", "-m", f"The mind after {now['visits']} visits and {now['moments']} moments", cwd=room)
        run("git", "push", "-q", "-f", url, f"HEAD:refs/heads/{BRANCH}", cwd=room)
    return now


def fetch(folder, url) -> bool:
    """Brings the newest checkpoint from its branch, if there is one."""
    os.makedirs(folder, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=folder) as room:
        try:
            run("git", "clone", "-q", "--depth", "1", "--single-branch", "-b", BRANCH, url, room)
        except subprocess.CalledProcessError:
            return False
        joined(room, os.path.join(folder, "last"))
    return True
