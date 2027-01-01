"""looks68: every round is made by a child of its own, for pools are never given back (applied once)."""
import os, shutil
S = "/tmp/claude-0/s/727497978870/scratchpad/one/"; s = open(S + "looks68.py").read()
def put(a, b):
    global s
    assert s.count(a) == 1, (s.count(a), a[:80]); s = s.replace(a, b)
assert "os.fork()" not in s
put("            for r in range(ROUNDS):\n", """            for r in range(ROUNDS):
                part = f"{out_}.{r}.part"; kid = os.fork()
                if kid:
                    how = os.waitpid(kid, 0)[1]; assert how == 0, f"round {r} ended with {how}"
                    with open(part, "rb") as file: got = pickle.load(file)
                    os.remove(part); rows += got[0]; near += got[1]; apart += got[2]; visit += GROUPS; continue
                child, rows, near, apart = True, [], [], 0.
""")
put("near.append((X, M, Q, wait.copy(), L))\n", "near.append((X, M, Q, wait.copy(), L))\n                with open(part, \"wb\") as file: pickle.dump((rows, near, apart), file, 4)\n                os._exit(0)\n")
put("        except Exception as e: line =", "        except Exception as e:\n            if child: print(name, \"round\", r, \"broke:\", repr(e)[:300], flush=True); os._exit(1)\n            line =")
put("        finally: os.rmdir(", "        finally:\n            if not child: os.rmdir(")
put("        try:\n            for r in range(ROUNDS):", "        child = False\n        try:\n            for r in range(ROUNDS):")
shutil.copy(S + "looks68.py", S + "looks68_b.py"); open(S + "looks68.tmp", "w").write(s); os.replace(S + "looks68.tmp", S + "looks68.py")
