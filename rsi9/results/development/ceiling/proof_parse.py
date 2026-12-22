"""The theorems of propositional calculus in set.mm as lines of text: hypotheses, goal, and the last step of the human proof."""
import json, re, sys
src = open('set.mm', encoding='ascii').read()
end = src.index('Predicate calculus with equality:  Tarski')            # the region the repository's searches have read; nothing after it is looked at
toks = re.sub(r'\$\(.*?\$\)', ' ', src[:end].rsplit('$(', 1)[0], flags=re.S).split()
frames, scope, i, out, labels = [[]], None, 0, [], {}
def join(s): return ''.join(s[1:])                                        # without the typecode |-
while i < len(toks):
    t = toks[i]
    if t == '${': frames.append([]); i += 1; continue
    if t == '$}': frames.pop(); i += 1; continue
    if t in ('$c', '$v', '$d'): i = toks.index('$.', i) + 1; continue
    lab, kind = t, toks[i + 1]
    if kind in ('$f', '$e', '$a'):
        j = toks.index('$.', i); body = toks[i + 2:j]; i = j + 1
        if kind == '$e': frames[-1].append((lab, body))
        elif kind == '$f': frames[-1].append((lab, None))
        else: labels[lab] = ([h for f in frames for h in f if h[1]], body)
        continue
    assert kind == '$p', (lab, kind)
    j = toks.index('$=', i); k = toks.index('$.', j); body, proof = toks[i + 2:j], toks[j + 1:k]; i = k + 1
    hyps = [h for f in frames for h in f if h[1]]; labels[lab] = (hyps, body)
    if body[0] != '|-': continue
    if proof[0] == '(':
        q = proof.index(')'); names, code = proof[1:q], ''.join(proof[q + 1:])
        steps, n = [], 0
        for c in code:
            if c == 'Z': continue
            if 'U' <= c <= 'Y': n = n * 5 + ord(c) - ord('U') + 1
            else: steps.append(n * 20 + ord(c) - ord('A')); n = 0
        vars_ = None; last = steps[-1]
        # mandatory hypotheses come first: those $f whose variables occur, and every $e
        used = set(sum([h[1] for h in hyps], []) + body)
        m = len(hyps) + len([1 for v in ('ph','ps','ch','th','ta','et','ze','si','rh','mu','la','ka') if v in used]) + len([v for v in used if re.fullmatch(r'[a-z]', v)])
        root = names[last - m] if 0 <= last - m < len(names) else None
    else: root = proof[-1]
    out.append({'label': lab, 'hyps': [join(h[1]) for h in hyps], 'goal': join(body), 'root': root})
json.dump(out, open('prop.json', 'w'))
print(len(out), 'theorems;', sum(o['root'] is None for o in out), 'without a root;', len({o['root'] for o in out}), 'different last steps'); print(out[:3], out[1500])
