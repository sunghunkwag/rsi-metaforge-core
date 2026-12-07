# A memory and plasticity controller for Metamath proof search

> **Location.** This study was written into the `rsi6` package on 2026-12-04 and moved here on
> 2026-12-07: the package imports no model or network library (`rsi6/tests/test_kernel.py`,
> `test_no_model_or_network_imports`), and its kernel test failed while these files were in it.
> Nothing in the study was changed except its import paths and the links below.

This opt-in controller reads the public hypotheses and conclusion of a theorem and adjusts how MetaForge ranks candidate premises. It combines a joint read/write operation over two memory arrays with an activity-dependent connection matrix inside one recurrent cell. The [upstream analysis](UPSTREAM.md) maps the actual Sakana AI implementations to the design decisions here.

```mermaid
flowchart LR
  S[Hypotheses and conclusion] --> D[Token embedding and synaptic input]
  D --> R[Rolling short-term slots]
  R --> A[Joint attention and gated rewrite]
  L[Long-term slots] --> A
  A -->|carry across ticks| L
  A --> H[Per-channel temporal readout]
  H -->|decayed outer product| F[Fast connection matrix]
  F -->|next token| D
  H -->|final theorem context| C[Goal-conditioned candidate score]
  M[Frozen M3 logits] --> P[Smoothed premise probabilities]
  C --> P
  P --> T[Budgeted typed proof search]
  T --> K[Metamath kernel]
```

**Token processing.** A deterministic hash maps statement symbols into 257 trainable embedding buckets. Separate delimiters mark essential hypotheses and the conclusion. One tick processes one public token. Each batch item has its own 16-component hidden state, four short-term slots, three long-term slots and a 16-by-16 fast matrix. Short slots carry the rolling synaptic inputs. Joint attention rewrites slot content through a learned gate. The rewritten short slots determine the current activation, and rewritten long slots carry information into the next tick. Decayed outer products of activations update the fast matrix used by the next synaptic transformation. Its scale is bounded relative to the learned fixed weights.

**Premise selection.** The final theorem context and the existing categorical goal features determine coefficients for the candidate feature bins. Their bounded correction is added to M3 logits before the existing smoothing, bit-cost conversion, structural filter and search. The context stays fixed during a theorem's search, so a cached order for a subgoal remains valid. The kernel verifies every returned proof. A new theorem starts from a fresh episode; training changes the parameters shared across episodes. The long slots and fast weights themselves are local to the statement being read.

**Implementation choices.** This is an independently implemented, small proof-specific hybrid. It uses single-head attention, a gated slot rewrite, a channel-wise temporal readout and a decayed coactivity matrix. Sakana's training code, full Transformer block, neuron-level MLPs and pretrained weights are not dependencies. See the [cell](memory_plastic_cell.py), [proof-search adapter](memory_plastic_prover.py) and [training and evaluation CLI](dev_memory_plastic.py).

## Running it

Use a Python environment with NumPy and PyTorch and set `OPENBLAS_NUM_THREADS=1`. Run from the root of this checkout. The trainer and evaluator create new output files.

```sh
python -m rsi6.fetch setmm
python -m studies.memory_plasticity.dev_memory_plastic train --out controller.pt
python -m studies.memory_plasticity.dev_memory_plastic evaluate --checkpoint controller.pt --out evaluation.json
python -m unittest studies.memory_plasticity.test_memory_plastic_cell studies.memory_plasticity.test_memory_plastic_prover
```

To use the trained controller for one theorem, supply the same base XModel and an eligible library of earlier statements:

```python
import torch
from rsi6.kernel.problem import Meter
from studies.memory_plasticity.memory_plastic_prover import ProofMemoryController, prove_with_controller

checkpoint = torch.load("controller.pt", map_location="cpu", weights_only=True)
controller = ProofMemoryController()
controller.load_state_dict(checkpoint["state_dict"])
controller.eval()
proof = prove_with_controller(db, library, label, base_model, controller, Meter(1000))
```

## Paired development result

The [protocol](PLAN.md) was fixed before evaluation. On the first 32 auxiliary theorems, M3 found 22 training proofs with 61 premise decisions. With seed 17 and three passes, the 8,037-parameter controller's mean training loss per theorem was 1.699, 1.582 and 1.488. The [trained CPU checkpoint](controller.pt) is directly usable with the API above. The experiment used Python 3.12.14, PyTorch 2.15.0+cpu and NumPy 2.5.4.

| Configuration on the next 32 theorems | Verified proofs | Total meter reading | CPU seconds |
| --- | ---: | ---: | ---: |
| Frozen M3 | 20 | 16,453 | 6.52 |
| Trained controller, both switches off | 21 | 15,211 | 8.27 |
| Joint memory only | 21 | 15,208 | 8.83 |
| Fast synapses only | 21 | 15,246 | 8.31 |
| Both enabled | 21 | 15,208 | 8.84 |

The full controller proved `spi` at 345 units, and M3 exhausted its 1,000-unit allowance. Every controller variant gained this same theorem and retained all 20 baseline successes. Ablating fast synapses from the full controller changed eight per-theorem meter readings, and ablating the joint memory path changed eight. Neither switch changed a returned proof on this panel. Switching off memory bypasses joint attention and gating, including their effect on short slots; the rolling short window remains active.

The meter counts attempted unifications. Exhaustion records a final refused charge of one. CPU is single-run process time, including library construction, encoding when used, search and kernel rechecking. The full controller reduced aggregate meter readings while taking about 36% more CPU than M3. The separate replay rechecked the checkpoint hash, split, costs and every training and evaluation proof. All four inference settings share one checkpoint trained with both mechanisms enabled. This small historical development panel establishes operability and one additional proof for the trained controller. It cannot attribute that gain to either mechanism or establish cross-generation improvement. [Per-target proofs, timings and checkpoint digest](evaluation.json)
