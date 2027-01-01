S = "/tmp/claude-0/s/727497978870/scratchpad/one/"
s = open(S + "shaken.py").read()
def put(a, b, n=1):
    global s
    assert s.count(a) == n, (s.count(a), a[:100]); s = s.replace(a, b)
if "import os, pickle, signal, time" in s:
    put("import os, pickle, signal, time", "import os, pickle, signal"); put("B, n, T, D = off.shape; J = hands.shape[2]; big", "B, n, T, D = off.shape; big")
    put('s.raw["hands"] = s.raw["hands"].astype(np.float32) / 4', 's.raw["hands"] = s.raw["hands"].astype(np.float32) / 4; s.raw["unit"] = (np.sqrt((s.raw["off"].astype(np.float64) ** 2).mean((0, 1, 2))) + 1e-12 * np.abs(s.raw["x0"]).max(0) + 1e-30).astype(np.float32); s.raw["off"] = (s.raw["off"] / s.raw["unit"]).astype(np.float16)')
    put('off, alive, B, n = k["off"].float(), k["alive"].float(), len(i), k["off"].shape[1]', 'off, alive, B, n = k["off"].float() * torch.from_numpy(raw["unit"]), k["alive"].float(), len(i), k["off"].shape[1]'); open(S + "shaken.py", "w").write(s)
s = open(S + "learn70.py").read()
put('"""The one hand learns from all that was lived with all bodies.', '"""The one hand learns from all that was lived with all bodies; what it hears of the looks is summed anew all the time, over other hands (shaken.py), so that it cannot know them by heart.')
put("    import hand67 as h\n", "    import hand67 as h, shaken\n"); put("looks[f] = h.Looks(f\"{LOOKS}/{f}\")", "looks[f] = shaken.Shaken(f\"{LOOKS}/{f}\")")
put("    crew, as_of = [], None\n", "    crew, as_of, shaking = [], None, 0\n    def quiet():\n        if shaking: os.kill(shaking, signal.SIGKILL); os.waitpid(shaking, 0)\n")
put("        if now != as_of: [x.end() for x in crew]; crew, as_of = [Helper(r) for r in range(many)], now ", "        if now != as_of: [x.end() for x in crew]; quiet(); shaking = shaken.shaker(looks, int(E(\"SHAKE\", 5))); crew, as_of = [Helper(r) for r in range(many)], now ")
put("    [x.end() for x in crew]; save(); print(\"end\", flush=True)", "    [x.end() for x in crew]; quiet(); save(); print(\"end\", flush=True)")
open(S + "learn72.py", "w").write(s)
s = open(S + "live67.py").read()
import re
print([m.start() for m in re.finditer("Looks", s)])
