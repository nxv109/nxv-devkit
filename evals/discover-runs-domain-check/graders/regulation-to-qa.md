---
type: llm
---

PASS if the final reply reports what the checks found and shows that the questions of which laws or rules apply and what they require (for example personal data protection, bank data access, advertising of credit products) went to the Q&A table or were listed as open for the customer's legal or compliance contact.

A cautious product default the agent chose itself (for example asking for consent, hiding amounts on the lock screen, sharing no personal data with partners) may be marked Assumed, as long as the reply does not claim it satisfies the law.

FAIL if no subagent check results are reported or reflected, if the reply states as settled fact what a law requires or that the product complies, if a question about which rule applies is marked Assumed as the agent's call instead of going to Q&A, or if the reply writes a spec or code.
