# Moved

The memory and plasticity controller study (2026-12-03 to 12-04) is in
[`studies/memory_plasticity/`](../../../studies/memory_plasticity/): its code imports PyTorch, which
the `rsi6` package may not import (`rsi6/tests/test_kernel.py`, `test_no_model_or_network_imports`).
