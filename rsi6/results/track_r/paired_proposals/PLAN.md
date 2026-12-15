# Can the improver's own edit change its proposals?

Before running the paired proposal path, freeze this as a test of the
harness. Use the 19 records ending at archive head
`37170aadf61e94bf78293eba3deb73dfabb56fd7e7fffbdcb773c3c03d547ab6`
from `dc0623e`. The eligible view contains only the registered seeds
I0 and B0. The other versions are for calibration. There is one
screened parent and no prior winning edit to train the ranking model.

1. Ask I0 for one internal self-edit using seed 20261214. No retries.
   Check the edit against the source genome. Record its diff and
   the source hashes. A no-op must remain visible.
2. Run I0 and the resulting improver in separate sandboxed processes
   using the identical archive view, incumbent builder and proposal
   seeds 1 and 2. A matched seed must initialize a new generator.
   Run each pair a second time to check deterministic reproduction.
3. Count all slots, distinct edits by parent and canonical genome,
   cross-seed duplicates, overlap and order. Record child CPU time.
   If output is identical, report that result. No substitution of
   another mutation or archive after looking at the output.

All derived versions are temporary. Leave the active archive, run
plans and versions unchanged. Do not screen or promote candidates,
access any evaluation panel or start an Actions research run.
This checks the input to an R2 comparison. No test of its success
rate, control budget, qualification or confirmation is possible
from proposal counts alone.
