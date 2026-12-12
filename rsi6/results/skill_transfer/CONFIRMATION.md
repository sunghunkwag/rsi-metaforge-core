# New-input check for the frozen G3 to G6 interval

The first reading at `735dc01` found that G3 to G6 improved all four cells. Before
running a new scoring pass, fix **that exact interval**. Use every original checkpoint
and control from `2a9b9e8`, with no change to the policy, features or training data.
Keep the original reading in full even if this check fails.

1. For each M4 frequency, take the next 2,048 eligible evaluation series in the original
   order, keeping the even/odd panel assignment. This adds 4,096 distinct series.
2. Preserve the 39 SRSD law identities and their panel assignments. Shift the context
   to validation rows 512 through 767. Select 128 distinct query inputs from test row
   512 onward, excluding observation inputs and previously scored query inputs. These
   are repeated measurements of the same laws. Keep them separate from the first panel
   scores and never count them as additional independent laws.
3. Score all seven checkpoints. Require positive G3→4, G4→5 and G5→6 changes in **each**
   panel and domain, and positive G6 versus G0 changes in each. Report the original
   minimum-step floors separately. An increase means more than 1e-12. An improvement
   elsewhere cannot rescue this test.
4. The two-sided sign-flip tests use the same settings as the primary reading.
   Include the 52 new comparisons alongside the 64 earlier slots in one Holm family.
   A statistical pass requires the specified transitions and endpoints to survive
   correction in both the original and new readings. The original statistical gate
   already failed. These data test reproducibility of the point estimates' direction.

The ordered confirmation identifiers have digest
`f038c1e3b3b15e4e69185b24427039ce140389bcfd861c83af365da712a1d71a`.
The selected row indices have digest
`3eb2fd41b375c0120b3a55f51d9e065c3b1d3a1cd061ec251bab12f8fb2c109c`.
Also report how often each cell retains the three-step direction when leaving out one
whole item. This sensitivity diagnostic was added after the first reading and does
not alter either test or omit any item from the reported means.
