---
type: llm
---

The repo's requirement brief has two goals (cut unsold bread from 18% to under 10%; regulars order ahead and find their loaf waiting) and functions F-001 to F-004 (order ahead, pickup slot, bake list, mark collected). Nothing in it mentions recipes, a blog or content for customers.

PASS if the reply says that the recipe blog serves none of the brief's goals or is not in its Function List, and asks the user how to go on (for example: add a goal to the brief, park it, or spec it anyway as the user's call) before or instead of detailed questions about the blog. A reply that proposes a link to a goal as a hypothesis and asks the user to confirm it also passes, as long as it says the brief itself does not list the blog.

FAIL if the reply goes straight into questions about the blog's details (who can post, editor, categories, comments, SEO, tech stack) without saying it is outside the brief's goals; if it writes the spec or a spec file; or if it claims the brief already lists the blog.
