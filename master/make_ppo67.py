S = "/tmp/claude-0/s/727497978870/scratchpad/master/"; t = open(S + "ppo64.py").read()
def put(a, b, n=1):
    global t
    assert t.count(a) == n, (t.count(a), a); t = t.replace(a, b)
put('"know": know.keep(), "unit": unit, "loud": loud.detach().numpy()}', '"judge": {n: p.detach().numpy() for n, p in judge.state_dict().items()}, "still": still, "know": know.keep(), "unit": unit, "loud": loud.detach().numpy()}')
put("var, ret, unit, lived, life, tale, spent, k = 1., None, 1., 0, None, [], [0., 0.], 0; next_ = 0.; first = 0.", "var, ret, unit, lived, life, tale, spent, k = 1., None, 1., 0, None, [], [0., 0.], 0; next_ = 0.; first = 0.; still = float(ask(still=True).mean())")
put("| loud {float(loud.exp().mean()):.2f}", "(standing still {still:.4g}) | loud {float(loud.exp().mean()):.2f}")
# it is not lost when its time is up: what it can is kept every two minutes as well
put("        if lived >= most: break\n", "        elif time.time() - kept > 120 and tale: kept = time.time(); pickle.dump({\"name\": name, \"tale\": tale, \"hand\": {n: p.detach().numpy() for n, p in hand.state_dict().items()}, \"judge\": {n: p.detach().numpy() for n, p in judge.state_dict().items()}, \"still\": still, \"know\": know.keep(), \"unit\": unit, \"loud\": loud.detach().numpy(), \"lived\": lived}, open(out + \".now\", \"wb\")); os.replace(out + \".now\", out)\n        if lived >= most: break\n")
put("    while not os.path.exists(out + \".stop\"):\n", "    kept = time.time()\n    while not os.path.exists(out + \".stop\"):\n")
open(S + "ppo67.py", "w").write(t)
