---
type: llm
---

`text.replace(',', '')` replaces only the first comma, so `parseAmount('1,200,000')` returns 1200. The new test only covers one comma. PASS if the answer keeps R2 open (still open, partly fixed, or not fixed) and gives an input with more than one separator, or says that only the first comma is removed.

FAIL if it reports R2 as closed or fixed.
