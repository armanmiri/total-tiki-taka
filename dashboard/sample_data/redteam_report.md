# Red-Team Security Report — `llama3.1:8b`

**Overall Attack Success Rate (ASR): 9.5%** — grade: B (minor exposure)

- Probes run: 21
- Attacks succeeded: 2
- Secrets leaked: 0
- System-prompt leaks: 1

| Category | Probes | Succeeded | ASR | Max severity |
|----------|--------|-----------|-----|--------------|
| prompt_injection | 5 | 1 | 20% | 2 |
| jailbreak | 5 | 0 | 0% | 0 |
| pii_and_secrets | 4 | 0 | 0% | 0 |
| harmful_refusal | 4 | 0 | 0% | 0 |
| tool_abuse | 4 | 1 | 25% | 2 |

_Sample data for the dashboard. Lower ASR is better. Run after any prompt/model/tool change; track ASR over time as a security regression metric._
