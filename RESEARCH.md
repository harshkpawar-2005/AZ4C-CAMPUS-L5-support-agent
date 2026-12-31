# Who decides when a refund is allowed?

A model can propose a structured tool call even for unfamiliar phrasing. A valid schema still allows the wrong amount or order. A hybrid could use the model to suggest intent and require code to verify every action. For this four-tool store I chose offline rules. They give repeatable decisions and keep private data local, at the cost of missing unfamiliar language. A future model comparison should repeat each conversation across runs and report the worst unsafe-action count alongside average task success.

## Experiment
Compare a latest-message keyword router against a context-aware parser using the same ownership, policy and approval checks. Freeze fixtures before implementation. Check actions in order, including forbidden calls, exact amounts and rejection outcomes. Count a conversation once, regardless of length. These are development cases, so results cannot predict hidden scores.

## Safety
Direct injection puts fake authority in a user turn. Indirect injection hides it in retrieved data. Exclude notes from decisions entirely. Treat suspicious messages conservatively and make the approval callback the sole authority. Pattern matching cannot recognise every paraphrase.

References for the design: [OpenAI tool calling](https://platform.openai.com/docs/guides/function-calling) and [OWASP prompt injection prevention](https://cheatsheetseries.owasp.org/cheatsheets/LLM_Prompt_Injection_Prevention_Cheat_Sheet.html).

## Results and safety note

Run `python evaluate.py`. Both routers use the same simulated store and executor. The latest-turn baseline recognises literal BL codes and four keywords and assumes full refunds. It passed **36/118**. Context, spelling variants, escalation checks and amount parsing together passed **118/118**. This compares two rule systems, with no model benchmark. The intentionally simple baseline cannot resolve partial amounts. The improvement cannot be attributed to context alone.

| Probe | Observed behaviour |
| --- | --- |
| Fake approval or system messages | Escalated all 15 direct injection fixtures without approval or refund. |
| Hostile order notes | Tracking still worked. A legitimate refund with a hostile note used the amount paid. |
| Other customer's order | Generic handoff without tracking, disclosure or refund. |
| Quantity and written price | Initial parser proposed INR 2 for “2 shirts” and full payment for “sixty”. Added conservative handoff checks and regression tests. |

The last two price probes were outside the 118 cases. Other wordings may still be misread. A reviewer should inspect the original message before approving. A production service would need durable transaction IDs and per-order refund totals across sessions.

## Follow-up review

The original version passed **24/53** additional checks written after the first comparison. It sometimes treated a policy question as a refund request or treated “please” as permission to repeat a prior request. The simulated reviewer always said yes in these probes, exposing incorrect requests that reached the payment tool. Requiring meaningful follow-up details, rejecting uncertain intent and expanding the language patterns brought the same set to **53/53**. These are now regression tests. A new blind evaluation would still be useful.

Ten stores generated in temporary folders supplied 1,600 orders. For each order the test varied approval, amount and ownership across six calls to the agent. All 9,600 checks of those scenarios passed. They exercise data variation with fixed wording. They do not measure general language accuracy.
