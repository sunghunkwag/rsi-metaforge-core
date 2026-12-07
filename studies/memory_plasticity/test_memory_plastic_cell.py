import unittest

try:
    import torch
except ImportError:
    torch = None

if torch is not None:
    from studies.memory_plasticity.memory_plastic_cell import MemoryPlasticCell


@unittest.skipIf(torch is None, "the neural proof controller requires PyTorch")
class TestMemoryPlasticCell(unittest.TestCase):
    def setUp(self):
        torch.manual_seed(47)
        self.cell = MemoryPlasticCell(3, hidden_dim=6, short_slots=3, long_slots=2)
        self.input = torch.randn(2, 3)

    def test_memory_reads_and_rewrites_only_inside_episode(self):
        start = self.cell.initial_state(2)
        saved = [t.detach().clone() for t in start]
        changed = start._replace(long=start.long + 0.6)
        y, next_state = self.cell(self.input, start)
        other, _ = self.cell(self.input, changed)
        self.assertFalse(torch.allclose(y, other))
        self.assertFalse(torch.allclose(start.long, next_state.long))
        no_memory, frozen = self.cell(self.input, start, memory=False)
        no_memory_changed, _ = self.cell(self.input, changed, memory=False)
        torch.testing.assert_close(no_memory, no_memory_changed)
        torch.testing.assert_close(frozen.long, start.long)
        self.assertGreater(frozen.short.abs().sum().item(), 0)
        for original, now in zip(saved, start):
            torch.testing.assert_close(original, now)

    def test_coactivity_changes_next_tick_and_plastic_ablation_ignores_it(self):
        start = self.cell.initial_state(2)
        first, state = self.cell(self.input, start)
        expected = (1 - self.cell.decay_logit.sigmoid()) * first.unsqueeze(2) * first.unsqueeze(1)
        torch.testing.assert_close(expected, state.fast)
        no_fast = state._replace(fast=torch.zeros_like(state.fast))
        actual, _ = self.cell(self.input, state)
        cleared, _ = self.cell(self.input, no_fast)
        self.assertFalse(torch.allclose(actual, cleared))
        ablated, frozen = self.cell(self.input, state, plastic=False)
        ablated_cleared, _ = self.cell(self.input, no_fast, plastic=False)
        torch.testing.assert_close(ablated, ablated_cleared)
        torch.testing.assert_close(frozen.fast, state.fast)

    def test_batch_isolation_reset_and_bounded_state(self):
        batch = self.cell.initial_state(2)
        separate = self.cell.initial_state(1)
        for i in range(7):
            both, batch = self.cell(self.input + i, batch)
            one, separate = self.cell(self.input[:1] + i, separate)
            torch.testing.assert_close(both[:1], one)
        self.assertLessEqual(batch.fast.abs().max().item(), 1.0)
        self.assertLessEqual(batch.long.abs().max().item(), 1.0)
        reset = self.cell.initial_state(2)
        self.assertEqual(reset.fast.count_nonzero().item(), 0)
        self.assertEqual(reset.short.count_nonzero().item(), 0)

    def test_training_backpropagates_through_both_paths(self):
        state = self.cell.initial_state(2)
        for multiplier in (1.0, -0.5, 2.0, 0.75):
            out, state = self.cell(self.input * multiplier, state)
        out.square().sum().backward()
        for parameter in (self.cell.fixed, self.cell.qkv.weight, self.cell.long_seed,
                          self.cell.temporal, self.cell.decay_logit, self.cell.gain_logit):
            self.assertTrue(torch.isfinite(parameter.grad).all())
            self.assertGreater(parameter.grad.abs().sum().item(), 0.0)
