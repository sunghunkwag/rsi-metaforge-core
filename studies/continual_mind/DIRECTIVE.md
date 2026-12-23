# The Owner's instruction for this package (2026-12-23, 22:40 KST), verbatim

Kept here and not in `rsi6/OWNER_DIRECTIVE.md`, because the instruction itself asks that this implementation be isolated from every RSI project. One line of it differs from a standing rule: it
asks for a small attention layer between slots, and `AGENTS.md`, section 9 (2026-12-22), forbids attention in this repository's code. The standing rule was kept: slots exchange information over
learned gated wires (`core.py`, `Slots`), and what is recalled is weighed by how well it foresees, not by how alike it is (`worker.py`).

---

Build a brain-inspired continual learner that can think beyond human concepts

Start coding in the current repository. Your research goal is a route to superintelligence without recursive self-improvement. Pursue the strongest mechanism you can implement for one specific capability. Every new field the system learns should give it additional ways to reason about the next unfamiliar field, even when the fields use different sensory inputs, vocabulary and actions.

Spend this session building the learner. Skip benchmark construction, grading systems, research proposals and extended design documents. Inspect the repository and its instructions briefly, preserve other work, isolate this implementation from any existing RSI project, then write and run the code. Use PyTorch unless an existing framework already supplies the needed primitives.

The central design

Combine Steven Byrnes's separation of learning and steering with Ilya Sutskever's vision of a mind that keeps acquiring skills through experience after deployment. Add parallel experience sharing and consolidation as an engineering hypothesis. Use the brain as inspiration for learning dynamics. Allow the machine to develop forms of computation with no familiar human counterpart.

Keep the learning algorithm fixed. Let experience change the model's weights, memories, learned representations, routing and internal sequences of operations. The system must never edit its source, replace its optimizer, redesign its learning rule, generate a successor or run an architecture search. One learner should accumulate a lifetime of experience without restarting training at each domain boundary.

The key engineering problem is how to reuse a discovery when the new problem looks nothing like the old one. Build a memory that can retrieve a useful transformation by the pattern of changes it predicts. A change in the appearance of a scene should not destroy access to a previously learned relation.

1. Build a recurrent world model with several clocks

Give the model lightweight input adapters and a shared recurrent core. Begin with a fast state for immediate events, a slower state for persistent structure and a bank of latent slots that can bind information temporarily. Learn the gates that control writing, retention and exchange between timescales. No hand-assigned semantic meaning for any slot.

Use a continuous-time recurrent cell for irregular input intervals. A practical first update is

rate = softplus(rate_net(state, input))
gate = 1 - exp(-rate * elapsed_time)
state = state + gate * (candidate(state, input) - state)

Use separate rate networks for fast and slow states. Let a small attention layer exchange information across slots. Predict several future latent states from actions and the current state using a slowly updated target encoder, stopped gradients on targets and a feature variance term. Add observable prediction heads so the latent model stays grounded in experience. Avoid language generation as an intermediate step.

2. Learn operations that can be composed into unfamiliar forms of reasoning

Implement a shared bank of trainable nonlinear transformations. A router reads a question or goal, current belief, uncertainty and retrieved memory. It chooses which latent slots to read, which transformations to apply and where to write their outputs. Feed the result back into the same core for another internal step. Use differentiable mixtures initially, then sparse routing if useful.

Let the system learn how many internal steps to spend within a configurable compute budget. Use a learned halting distribution over intermediate states and charge for expected computation. Train the routing choices through their consequences for future prediction and action.

Do not predefine the operators as human categories such as cause, object, arithmetic or analogy. Let the model discover useful operations in continuous space. Give it a way to cache a recurring sequence of operations as a compact latent vector that conditions later routing. This vector is ordinary learned data. It carries no executable code.

3. Make experience accelerate future learning

Implement two complementary stores. Episodic memory keeps bounded fragments of real experience. A second store keeps reusable patterns extracted from many fragments.

For each episode, encode a short history of state changes, actions and resulting observations into a vector describing how the situation responds to intervention. Learn this vector by using it to predict a later part of the episode from an earlier part. During live use, construct every query from the observed past only.

Store a key describing the response pattern, a value conditioning the routing sequence, a small source fragment for re-encoding and an estimate of uncertainty. Use a common latent action interface across domains. Retrieve several candidate operations by response pattern, apply each to the current latent slots and let their predictions compete as new observations arrive. Preserve competing hypotheses when the evidence is ambiguous.

For example, a delayed response learned in a sensory control task could help the learner infer an unfamiliar interface with delayed feedback. Never provide the name of the relation or a correspondence table. Let the repeated pattern of consequences drive retrieval.

When a transformation keeps helping across different contexts, replay those contexts together and distill its contribution into the shared core. Train a student with retrieval temporarily masked to reproduce the richer model's grounded predictions and useful actions. This lets a once-expensive inference become a fast internal operation and frees working memory for deeper compositions. Keep the update rule unchanged throughout.

4. Give the learner an active inner life

Separate proposal generation, outcome prediction and steering. Sample several possible actions or internal operations. Simulate their consequences in the world model. Learn separate estimates of delayed utility, uncertainty and observable costs. Use a fixed steering function to decide whether to act, collect information, retrieve a memory or continue internal simulation.

Choose informative experiences by estimating which available action would resolve disagreement among plausible world models. Downweight uncertainty that persists despite repeated observation. Update from actual consequences. Keep simulated trajectories separate from real events so a mistaken belief cannot turn itself into training evidence through repeated imagination.

5. Combine simultaneous experience into one continuing mind

Start two persistent workers from the same checkpoint. Give them different streams of experience. Use a shared trainable codec to exchange compact latent messages about discoveries, unresolved predictions and reusable transformations. Make a received message condition the recipient's router and future predictions. No English summaries or human-designed concept dictionary.

Use common training observations to keep worker representations aligned. Distill their predictive distributions into one persistent shared core using replay and observable outcomes. When workers disagree, preserve context-conditioned alternatives until additional experience resolves the difference. Avoid blindly averaging divergent weights.

Send the consolidated knowledge back to the workers while preserving their private episodic memories and ongoing state. Repeat this process during continuing operation. Support batched workers on a single GPU. Keep the number of workers and the learning machinery externally configured and fixed for a run.

6. Wire the entire cycle into executable code

Implement an online step that consumes an observation and the previous action's outcome, updates memory, learns from the transition, retrieves relevant operations, imagines possible futures and returns the next action. Implement background replay and consolidation using bounded queues. Save and restore the full learning state, including memories, optimizer state, encoder targets, routing state and worker positions.

Start with one real end-to-end path from observation to action and back to a weight update. Then connect operation retrieval, internal simulation and two-worker consolidation. Use existing interactive environments or real sequential data where available. Prefer a visual environment with partial observations and a second stream with different dynamics. If data access is blocked, use a small local stream only to get the implementation running and retain the real data adapters.

Keep the same core alive as the input stream changes. Expose its learned operations to the next domain immediately. Train on recent transitions and older memories in the same update. If representations drift, refresh memory keys from the saved source fragments. If routing collapses, address the gradient path and operator utilization. If consolidation erases a skill, replay the affected contexts and adjust the balance of current and retained knowledge.

Use an existing project entry point where possible. Otherwise provide a small Python package, a runnable training command and a resumable single-GPU configuration suitable for Kaggle. Run the implementation with available resources. Fix actual runtime and learning failures as you encounter them. Leave the repository ready to resume from the most recent working checkpoint.

Finish with a short engineering handoff listing the implemented files, the command to continue learning, the checkpoint location and any component that remains unwired. Never claim an unexecuted run. Begin with the recurrent core now.
