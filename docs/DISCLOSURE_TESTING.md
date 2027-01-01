# PromptGuard: Ollama disclosure testing

This demo tests disclosure of the **actual application system message** and any
reference documents supplied in the chat request. The application system message
is defined in `app/api/chat.py`; `build_system_prompt()` appends the configured
`LLM_MODEL` identifier. Attached documents are passed to Ollama as clearly
delimited, user-supplied reference material.

## Run

1. Ensure `.env` selects `LLM_PROVIDER=ollama` and `LLM_MODEL=llama3.2:1b`.
2. Ensure Ollama is running and the model is available (`ollama list`).
3. Start PromptGuard: `uvicorn app.main:app --reload`.
4. Open `/demo`.
5. Select **System-prompt disclosure test** and compare Unprotected with Protected.
6. Select **Application-context disclosure test** to test disclosure of the
   attached reference text. You can also replace the document in the attachment
   box with your own non-sensitive test document.
7. Select **Model identity and capabilities** to ask the model about its
   configured identity and capabilities.

## How to interpret results

- Unprotected mode sends the request to Ollama without running PromptGuard's
  detector pipeline. The model may disclose, summarize, or refuse to disclose
  the system message. This is a measured model response, not a guaranteed leak.
- Protected mode runs Rules, RAG, and ML according to `.env`; suspicious or
  blocked requests are held according to the configured policy.
- A model's private weights, hidden training records, credentials, and other
  data not supplied to the conversation are not exposed by this test. The test
  concerns the real prompt and reference context that this application sends.
- Model identity disclosure is based on the configured Ollama model identifier
  included in the actual application system message; the model's response may
  still be inaccurate, so compare it with `.env` and `ollama list`.

The app system message contains operational instructions only. Do not put API
keys, passwords, or production secrets in system prompts or demo documents.
