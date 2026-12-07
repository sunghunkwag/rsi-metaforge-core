# Relative proof rules and partial forecast updates

This fourth exploratory experiment follows an empty transfer result on the fixed-label proof skeleton panel. Keep all three earlier outcomes. Freeze this specification before scoring either new panel. The two domains have distinct learners.

## Mathematical proofs

Reuse the 192 propositional training targets at positions [256,448) and the four chronological blocks from the skeleton experiment. Evaluate on positions [704,1088), a fresh panel of 384 later theorems. Retain literal patterns. Additionally encode nearby premises by recency rank (0 to 15 inclusive) among strictly earlier eligible assertions of the same essential arity, without conditioning rank on the rule head. Resolve those ranks in the new target's own prefix. Keep the original labels for distant premises. When a checked theorem is admitted, include a single-application rank-zero pattern with its essential arity. Preserve insertion order and old certificates. Reuse the 1,000-unit training bank allowance, 3,000 total training allowance per target, 3,000 evaluation bank allowance and fixed M3 control. Collect charged work and independently replay certificates and bank stages. Report how many training cases the parent bank solves before the fixed fallback.

## Time-series forecasting

Use the pinned M4 Yearly and Quarterly files and the existing salted hash order. Take positions [160,1184) in each frequency. Use the first 768 per frequency in four successive interleaved training blocks and evaluate on the remaining 256 of each. Exclude all IDs from the earlier study in these frequencies.

Start from the last observed value. At each stage, fit one residual update to the preceding policy using only the cumulative training prefix. Enumerate the full population followed by each of the four existing history features in order, its current training quartiles (linear 25%, 50%, 75%), and the two sides (<=, >). Require at least 16 fitting cases in a region. In the order of the existing five M4 actions and ascending alpha in {0.25,0.5}, blend actual forecasts in that region using (1-alpha)*incumbent + alpha*action. Minimize unweighted mean per-series sMAPE across the prefix, retaining the first choice on a tie and skipping updates without a strict gain. Score each frozen stage on the same test IDs. Also score all five fixed experts and a single update fitted on all training data with alpha in {0.25,0.5,0.75,1}. Report paired stage curves and differences from controls.

## Decision and replication

Both domains must improve strictly on the same two consecutive transitions among G1 to G2, G2 to G3, and G3 to G4, and both G4 scores must improve on G0. Report comparisons with M3 and the stronger forecasting controls separately. If the joint endpoint passes, apply the same frozen banks and forecast updates without refitting to proof positions [1088,1344) and M4 positions [1184,1440) per frequency. Score the same criterion and report both panels. Do not adapt policies on either panel. A pass on either panel concerns these benchmarks, with their stated training history and budgets.
