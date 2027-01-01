# PromptGuard Threat Model

## 1. What PromptGuard does (2-3 sentences)

## 2. Assets (what we protect)
- System prompt (hidden instructions given to the AI)
- User prompts and AI responses
- Sensitive data users may include (emails, phone numbers, API keys)
- Attack-signature database (used by RAG)
- Security logs and audit trail
- Dashboard accounts and passwords
- The fine-tuned model files

## 3. Trust boundaries
TB1: User/browser -> PromptGuard API (untrusted input enters)
TB2: Uploaded documents / web content -> PromptGuard (untrusted)
TB3: PromptGuard -> LLM (Ollama) (we send only approved prompts)
TB4: LLM -> PromptGuard (the AI's answer is untrusted until checked)
TB5: PromptGuard -> database/logs
TB6: Admin/analyst browser -> dashboard
TB7: Signature dataset -> retrieval (retrieved text is untrusted evidence)

## 4. Abuse cases (table: ID, attack, which boundary, what we do about it)
