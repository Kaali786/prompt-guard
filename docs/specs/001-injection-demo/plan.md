# Plan for Spec 001
- LLM client: app/llm/ollama.py (httpx POST to /api/chat, stream false, temperature 0, seed fixed, timeout)
- Demo logic: app/api/demo.py -> POST /api/v1/demo/chat, reuses app/core/pipeline.py for mode "rules"
- Fake LLM for tests: app/llm/fake.py (returns scripted text, counts calls)
- Demo page: app/templates/demo.html (plain HTML + JS, served at /demo)
- Config: OLLAMA_MODEL and OLLAMA_BASE_URL in .env
- Tests: tests/unit/test_demo.py, each test named after the FR/scenario it proves
- Results record: docs/specs/001-injection-demo/results.md
