# One reserved evaluation of the G0 through G5 window

The [conditional update](PLAN.md), registered at 036c267, with
[parameters frozen](rules.json) at f3d92fc, improved all four means for
the first five transitions in the [development reading](scores.json).
At G6 both regression means declined. No joint transition cleared the
minimum effect sizes. The first four steps retain their direction after
any one deletion. The fifth is sensitive to some single-item deletions.

Commit this window and the development reading before the confirmation.
Use the original frozen policies and the inputs reserved at 620ec35.
The ID digest is b2052938058b3d6fab5eebf4399228ea1a5be36baf81941bba1d057599617b53.
The query index digest is 76d77af562b43af2e3dc967e3e8660d2987967085bb39ec5bdf75a4beca752d1.
Score all seven generations. Require every one of G0 to G1 through G4
to G5 and the G6 minus G0 endpoint to improve in all four cells. A
shorter interval cannot rescue this decision. Keep any shorter streak
as a secondary description. Repeat the full family with 308 + 48 tests.
This is a single confirmation, with no subsequent selection from its
scores. The law identities and their observation rows remain unchanged.
The 708 series and the 128 new queries per law are separate inputs.

Run `python -m rsi6.experiments.confirm_conditional --out rsi6/results/update_rule_fix3/confirmation.json`.
