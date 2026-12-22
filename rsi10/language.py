"""RSI-10, the system's own words: a language that grows from what the system found useful.

A *word* is one character, ``B`` to ``Z``, that stands for a string of the language: instructions and earlier
words. The learner itself only ever runs plain programs; words exist for the author, who reads its record and
writes its next lines in them, so that what it has found often becomes one symbol and the next line can be built
on it. A line written with words may expand to up to 64 instructions, where a plain written line has at most 24.

Which words exist is decided by the system: ``invent`` offers it the strings that its own record repeats, and the
author of the day judges them by its own prediction: a word is taken when the record written with it costs the author
fewer bits than without it, by more than what the word costs to name. Words are never changed or taken back, so a
line means the same for the whole of a life.
"""
from __future__ import annotations

from collections import Counter

from . import engine as E

LETTERS = "BCDEFGHIJKLMNOPQRSTUVWXYZ"
BASE_MAX = 64                      # instructions a line may expand to (MAXTOK in core/ulm.c)
PRICE = 24.0                       # bits a word costs to name, beside 8 bits a character of its definition


class Language:
    """The words of a life, in the order they were made; ``defs[i]`` is the definition of ``LETTERS[i]``."""

    def __init__(self, defs=()):
        self.defs = tuple(defs)
        self.full = []                                       # every word's expansion into instructions
        for d in self.defs:
            self.full.append(self._expand(d))
        self.order = sorted(range(len(self.defs)), key=lambda i: -len(self.full[i]))
        self.allowed = bytes(1 if chr(i) in E.TOKENS or chr(i) in LETTERS[:len(self.defs)] else 0 for i in range(256))

    def _expand(self, s: str) -> str:
        out = []
        for c in s:
            k = LETTERS.find(c)
            out.append(self.full[k] if 0 <= k < len(self.full) else c if c in E.TOKENS else "")
        return "".join(out)[:BASE_MAX]

    def expand(self, line: str) -> str:
        """A line written with words, as the learner runs it."""
        mark = E.sort_of(line)
        return mark + self._expand(line[len(mark):])

    def encode(self, line: str) -> str:
        """A plain line written with the words: at every place the word that covers most, else the instruction."""
        if not self.defs:
            return line
        mark = E.sort_of(line)
        body, out, i = line[len(mark):], [], 0
        while i < len(body):
            for k in self.order:
                f = self.full[k]
                if len(f) > 1 and body.startswith(f, i):
                    out.append(LETTERS[k])
                    i += len(f)
                    break
            else:
                out.append(body[i])
                i += 1
        return mark + "".join(out)

    def text(self, lines) -> bytes:
        return ("\n".join(self.encode(x) for x in lines) + "\n").encode()

    def with_word(self, d: str) -> "Language":
        return Language(self.defs + (d,))

    def __len__(self):
        return len(self.defs)


def candidates(lang: Language, lines, most: int, shortest: int = 2, longest: int = 10) -> list[str]:
    """The strings of the record, written in the present words, that saving them would shorten most (count times
    length less one), at most ``most`` of them."""
    count = Counter()
    for x in lines:
        b = lang.encode(x)
        b = b[len(E.sort_of(b)):]
        seen = set()
        for i in range(len(b)):
            for n in range(shortest, min(longest, len(b) - i) + 1):
                s = b[i:i + n]
                if s not in seen:
                    seen.add(s)
                    count[s] += 1
    score = {s: c * (len(s) - 1) for s, c in count.items() if c >= 3 and len(lang._expand(s)) > 1}
    return sorted(score, key=lambda s: (-score[s], s))[:most]


def invent(author, lang: Language, lines, most: int = 16, room: int = len(LETTERS)):
    """Offer the author the strings its record repeats, and take the one by which the record costs it fewest bits, if
    that saves more than the word costs. ``author``: the lines of the learner that judges. Returns the language and
    what was weighed: (candidate, bits saved, price)."""
    if len(lang) >= room or not lines:
        return lang, []
    text = lang.text(lines)

    def cost(t: bytes) -> float:
        return E.Learner(author, capacity=len(t) + 64).read(t)
    before, log, best = cost(text), [], (0.0, None)
    for c in candidates(lang, lines, most):
        new = lang.with_word(c)
        saved, price = before - cost(new.text(lines)), PRICE + 8.0 * len(c)
        log.append((c, round(saved, 1), price))
        if saved - price > best[0]:
            best = (saved - price, new)
    return (best[1] or lang), log
