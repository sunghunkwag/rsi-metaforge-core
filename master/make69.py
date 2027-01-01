S = "/tmp/claude-0/s/727497978870/scratchpad/master/"; t = open(S + "mix67.py").read()
def put(a, b, n=1):
    global t
    assert t.count(a) == n, (t.count(a), a); t = t.replace(a, b)
put('way.rstrip("V") in ("four", "both", "swayed", "next"); judged, way = way.endswith("V"), way.rstrip("V");', 'way.rstrip("VG") in ("four", "both", "swayed", "next"); judged, tries, way = way[-1] in "VG", way.endswith("V"), way.rstrip("VG");')
i = t.index("                        if judged:\n"); assert t.count("                        if judged:\n") == 2; t = t.replace("                        if judged:\n", "                        if tries:\n")
put('judge = lambda x: F.linear(F.silu(F.linear(F.silu(F.linear(torch.from_numpy(x), jd["0.weight"], jd["0.bias"])), jd["2.weight"], jd["2.bias"])), jd["4.weight"], jd["4.bias"])[:, 0].numpy() * k["unit"]', 'ja, jb, jc = "abc" if "a.weight" in jd else "024"; judge = lambda x: F.linear(F.silu(F.linear(F.silu(F.linear(torch.from_numpy(x), jd[ja + ".weight"], jd[ja + ".bias"])), jd[jb + ".weight"], jd[jb + ".bias"])), jd[jc + ".weight"], jd[jc + ".bias"])[:, 0].numpy() * k["unit"]')
open(S + "mix69.py", "w").write(t); s = open(S + "span.sh").read(); assert s.count("mix67.py") == 1; s = s.replace("mix67.py", "mix69.py").replace("${WAYS:-bothV}", "${WAYS:-bothG}"); open(S + "span69.sh", "w").write(s)
