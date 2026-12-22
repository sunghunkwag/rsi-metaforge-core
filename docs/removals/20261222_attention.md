# Attention and transformer code, removed on 2026-12-22

The Owner's instruction of 2026-12-22, 11:39 UTC (20:39 KST): remove all attention, and remove and discard all code
that has to do with transformers. Made more exact at 11:44 UTC: find the code and its dependencies, remove them on a
branch from which they can be recovered, and record the extent of the removal. (The verbatim text is instructions 46
and 47 of `rsi6/OWNER_DIRECTIVE.md` on the branch of RSI-11; instructions 39 to 45 are on the branches of RSI-8 and
RSI-9, so this branch leaves that file alone in order not to conflict with them.)

## What counts

Code that computes attention (weights obtained by comparing queries with keys, applied to values), code that builds a
transformer layer or loads a transformer, trained weights of such a model, and whatever existed only to serve them:
tests, operation counts, masks, CI steps. The search covered every tracked `.py`, `.c`, `.yml`, `.sh`, `.toml`, `.txt`,
`.json` and `.md` file of `main` at `8d78e3d`, and the heads of the open branches.

## What was removed

| Path | What it was | How it was used |
| --- | --- | --- |
| `latent/model/core.py`, class `Attention`, the option `mixer="attention"`, the attention mask in `context` | multi-head self-attention as the token mixer of Track B's core | off by default; two pilots of L01 (2026-12-11), which learned nothing; no registered run |
| `latent/model/flops.py`, the attention branch of `per_token_layer` | its operation count | with the option above |
| `latent/exit.py`, `attn_mask` in `run_adaptive` | the mask handed on to the option above | never read by the graph mixer |
| `latent/tests/test_latent.py`, the attention case of `test_flop_count` | its test | replaced by a test that the option is refused |
| `studies/memory_plasticity/` (11 files, 96 kB) | a controller for proof search with single-head attention over memory slots, adapted from Sakana AI's Continuous Memory Machine and Plastic CTM; its trained weights `controller.pt`, evaluation, tests and notes | development only (2026-12-03 to 12-04): 21 proofs of 32 against 20 for the model without it; nothing builds on it |
| `.github/workflows/rsi6-tests.yml`, step "Controller cell and its proof-search adapter" | its CI step | with the study |

**Dependencies.** The library `transformers` was never a dependency; `rsi6/tests/test_kernel.py` names it only to forbid
it. PyTorch was used by the removed study and is still used by `latent/`; no other package was used by the removed code
alone.

## What was looked at and stays

| Path | Why |
| --- | --- |
| `latent/` without the option | Its core passes messages along each problem's own graph with fixed linear maps. It compares nothing with anything and has no attention. Its layer keeps two habits of transformer layers, a residual stream with normalisation and a gated feed-forward part. Every registered run of Track B used exactly this core, and its outputs are unchanged to the last bit (below). |
| `ast.NodeTransformer` in `rsi6/audit/` | A class of Python's standard library for editing syntax trees; only the name is alike. |
| Titles and search terms in `latent/runs/*/LITERATURE.md`, L01's record of its two attention pilots, `rsi6/results/latent_stream/UPSTREAM.md` | Records of what was read and tried, not code. |
| `rsi6/OWNER_DIRECTIVE.md` | The Owner's instructions, verbatim. |
| `rsi7/`, `rsi8/`, `rsi9/` | None of them contains attention or a transformer. |

## Checks

* With the same seeds the graph core before and after the removal has the same parameters, the same outputs, the same
  gradients after a training step and the same operation counts, bit for bit (backbone, one-pass and explicit controls).
* `python -m unittest latent.tests.test_latent latent.tests.test_exit latent.tests.test_exit_deep latent.tests.test_exit_sharp` passes.
* `python -m unittest rsi6.tests.test_no_attention` (in the workflow CI, on every push) fails if such code comes back.

## How to get it back

Nothing was erased from the history. The last commit of `main` that holds the code is `8d78e3d`:

```bash
git checkout 8d78e3d -- studies/memory_plasticity                      # the whole study with its trained weights
git show 8d78e3d:latent/model/core.py                                  # the core with the option
git revert <the commit that removed it>                                # all of it
```

The open branches that were cut from `main` before this removal (RSI-8, RSI-9, Track R's drafts) still carry the files;
they lose them when they are brought up to date with a `main` that has this removal.
