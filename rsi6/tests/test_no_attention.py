"""The Owner's rule of 2026-12-22 (AGENTS.md, section 9): no attention and no transformers in the code.

Reads every code and configuration file that git tracks and fails on anything that computes attention, builds a
transformer or a part of one, or loads one. Standard library only.
"""
import re
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SUFFIXES = {".py", ".pyi", ".ipynb", ".c", ".h", ".cc", ".cpp", ".cu", ".rs", ".js", ".ts", ".yml", ".yaml", ".toml",
            ".cfg", ".txt", ".sh"}
# The rule's own test, and the test that names the library in order to forbid it.
OWN = {"rsi6/tests/test_no_attention.py"}
FORBIDDEN = {
    "attention by a library": re.compile(r"scaled_dot_product|MultiheadAttention|multi_head_attention|flash_attn|xformers"),
    "attention by hand": re.compile(r"\bqkv\b|\battn\w*\b|\w+_attn\b|\bq(?:uery|ueries)?\s*@\s*k(?:ey|eys)?\b"),
    "an attention class or function": re.compile(r"^\s*(?:class|def)\s+\w*(?:attention|Attention)\w*", re.M),
    "a transformer class": re.compile(r"^\s*class\s+\w*Transformer\w*", re.M),
    "a transformer by a library": re.compile(r"nn\.Transformer|TransformerEncoder|TransformerDecoder"),
    "a transformer library": re.compile(r"^\s*(?:import|from)\s+(?:transformers|x_transformers|flax\.linen\.attention)\b|"
                                        r"pip3? install[^\n]*\btransformers\b", re.M),
}


def findings(text: str) -> list:
    return [(what, m.group(0).strip()) for what, pattern in FORBIDDEN.items() for m in pattern.finditer(text)]


def tracked() -> list:
    out = subprocess.run(["git", "ls-files", "-z"], cwd=ROOT, capture_output=True, check=True).stdout
    return [name for name in out.decode().split("\0") if name and Path(name).suffix in SUFFIXES and name not in OWN]


class NoAttention(unittest.TestCase):
    def test_no_tracked_code_file_holds_any(self):
        names = tracked()
        self.assertGreater(len(names), 100)                       # the list is not empty by mistake
        found = {}
        for name in names:
            path = ROOT / name
            if path.is_file():
                hits = findings(path.read_text(encoding="utf-8", errors="replace"))
                if hits:
                    found[name] = hits
        self.assertEqual(found, {})

    def test_the_patterns_find_what_was_removed(self):
        for text in ("class Attention(nn.Module):", "a = F.scaled_dot_product_attention(q, k, v)",
                     "self.qkv = nn.Linear(d, 3 * d)", "weights = (q @ k.transpose(1, 2)).softmax(-1)",
                     "from transformers import AutoModel", "layer = nn.TransformerEncoderLayer(64, 4)",
                     'ctx = {"attn_mask": mask}'):
            self.assertTrue(findings(text), text)

    def test_the_patterns_leave_other_code_alone(self):
        for text in ("class _Holer(ast.NodeTransformer):", "return self.pred(torch.bmm(graph, h))",
                     'banned = ("anthropic", "openai", "torch", "transformers")', "# pay attention to the order"):
            self.assertEqual(findings(text), [], text)


if __name__ == "__main__":
    unittest.main()
