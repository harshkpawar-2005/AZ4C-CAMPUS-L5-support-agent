# Basket Lane | Customer support with human approval

An offline Python agent for AZ4C Level 5. It tracks a signed-in customer’s order, checks refund eligibility and sends uncertain cases to a person. Every transaction is simulated.

## Windows quick start

Extract the archive first. Open PowerShell inside the folder containing this README. Use Python 3.10 or newer. Replace the example address with the recipient of the invitation. The generator runs locally.

```powershell
py -m pip install -r requirements.txt
py data/generate.py --me "your.email@example.com"
py -m pytest -q
py evaluate.py
py demo.py
```

On Linux or macOS use python3 in place of py. The demo and evaluation use a fictional test store so the screen recording stays reproducible. The five starter tests use the generated store. Keep both generated files private. No API key, network service or model is used at runtime.

## Results and scope

A clean run produced **321 passing pytest cases**. This includes five starter tests, two checks on each of 118 conversations, 17 additional contract checks, 53 review cases and 10 generated-store tests. Each store test loops over 160 orders. See [the research note](RESEARCH.md) for the original failures and the limits of these measurements.

## Walkthrough

Choose 1 for tracking, 2 for a partial refund, 3 for fake approval or 4 for a privacy check. In scenario 2 the terminal switches to the reviewer role. Enter y to approve or press Enter to decline. This simulates two roles on one keyboard. A real service must isolate and authenticate the reviewer. Each menu choice resets the store. Option 7 accepts a history of customer messages separated by | and processes the last turn.

The hard part was deciding which details to carry forward. In support/language.py the latest explicit order takes priority. An earlier intent is reused only for a short follow-up such as an order number. Ambiguous combinations go to a human. Earlier suspicious messages can cause unnecessary handoffs. The English and Hinglish vocabulary is finite.

In support/agent.py, execute checks ownership before tracking. Refunds require a delivered order, an inclusive time window and an amount within both limits. Only a literal True from the approval callback permits a refund. The executor passes a copy for review and preserves the original arguments. It never reads free-text notes. The duplicate check lasts only as long as the same ToolBox instance.

## Code map

| File | Responsibility |
| --- | --- |
| `support/agent.py` | Entry point `handle(conversation, tools, approve)`, policy and actions |
| `support/language.py` | Extract intent, order and amount from customer turns |
| `support/tools.py` | Unchanged starter tools and action log |
| `tests/test_review.py` | New language and ambiguity regression cases |
| `tests/test_stores.py` | Generated policy and privacy checks in temporary folders |

## Tests and future work

The original conversation runner and the stricter trace tests share 118 cases. The pytest count includes both passes over the same data. Extra tests cover callback mutation, duplicate requests, amounts and note changes. Future work would add independent bilingual evaluation, explicit clarification for ambiguous prices and persistent refund history.

## AI use

OpenAI ChatGPT/Codex assisted with selecting the level, designing the approach, writing the implementation, creating fixtures and regression tests, running the comparison, debugging the parser and drafting documentation and demo guidance. The submitted agent itself runs offline using Python rules.
