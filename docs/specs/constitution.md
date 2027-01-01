# PromptGuard Constitution
1. The spec is the source of truth. If code and spec disagree, we fix one of them on purpose.
2. Every requirement has an ID (FR-xx) and at least one test or demo check.
3. Synthetic data only: no real secrets, passwords or personal data anywhere.
4. Honest reporting: we show real results, including failures. We never claim to stop all attacks.
5. Security by default: refuse or fail safe when something is wrong.
6. Small steps: change one thing, run the tests, then continue.
7. Layers stay independent: rules, RAG, fine-tuned model and response checks must not depend on each other.