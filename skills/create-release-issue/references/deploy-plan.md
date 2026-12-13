# Deploy plan (deploy-plan.json)

You write this file in step 2, from `context.json`. It says, per site, which side goes first and
why, and adds the steps each repo's deploy notes ask for. `render-release-issue.py` adds the
standard steps itself; do not repeat them:

| Artifact | Standard steps per repo (BE / FE) |
|---|---|
| 3. Production deploy | BE: backup branch, merge and deploy (deploy notes under it), check logs and DB. FE: merge and deploy (deploy notes under it). Site end: report the deploy as done |
| 4. Operation finish | tag and GitHub release, back-merge into `release.long_lived` |
| 5. Rollback | revert PR and its checklist, deploy the revert, check production runs the previous version (rollback notes under it). Site end: report the rollback as done |

## Shape

```json
{
 "between_sites": "Sites 1 and 2 share shop-api. Site 1 goes first: its FE goes with the API. The deploy notes give no order between shop and blog.",
 "sites": [
  {"name": "shop-as", "label": "shop admin site", "first": "fe",
   "why": "FE first: it goes before or together with the API ({issue:acme/ops#7}) (notes {pr:acme/shop-api#120} item 2)."},
  {"name": "shop-fc", "first": "be", "why": "BE first: no order written in the deploy notes."},
  {"name": "blog-as", "first": "be", "why": "BE first: the FE reads a field the API adds (notes {pr:acme/blog-api#80} item 1).",
   "rollback_first": "fe", "rollback_why": "FE first: roll back the FE before the API (rollback notes {pr:acme/blog-api#80})."}
 ],
 "repos": {
  "acme/shop-api": {
   "deploy_hint": "the pipeline runs the migration before the app (notes {pr:acme/shop-api#120} item 1)",
   "deploy": ["migration {pr:acme/shop-api#111} done (notes {pr:acme/shop-api#120} item 1)",
              "right after the API deploy, run the data script of {pr:acme/shop-api#114} once, as written in the deploy notes above (notes {pr:acme/shop-api#120} item 3)"],
   "finish": ["infra removes the `OLD_EXPORT_BUCKET` parameter after this release (notes {pr:acme/shop-api#120} item 4)"]}
 }
}
```

| Key | Required | Meaning |
|---|---|---|
| `sites[]` | yes | Exactly the sites of `context.json` (`name`), in the order the release runs them |
| `sites[].label` | no | Heading text instead of the target key (`shop admin site`) |
| `sites[].first` | yes | `fe` or `be`: which side of the site deploys first |
| `sites[].why` | when the site has both sides | The order and its source; `BE first: no order written in the deploy notes.` when none |
| `sites[].rollback_first` / `.rollback_why` | no | Only when the rollback notes give an order; otherwise the rollback reverses the deploy order |
| `between_sites` | no | One line on the order between sites (which shares an API, which goes first, or that the notes say nothing) |
| `repos.<owner/repo>.deploy_hint` | no | Appended to the repo's "merge and deploy" step |
| `repos.<owner/repo>.deploy` | no | Extra deploy steps after "merge and deploy" (a migration to watch, a script to run, a check) |
| `repos.<owner/repo>.finish` | no | Extra steps after the tag and back-merge (cleanup the notes ask for after the release) |

Do not start a step with `BE:` or `FE:`: the renderer adds the side.

## Writing it

- Read every release PR's `deploy` and `rollback` text in `context.json`. Each order and each
  extra step must come from them; name the source as `(notes {pr:owner/repo#n} item N)`.
- Never invent an order. When the notes give none, write `first: "be"` and
  `why: "BE first: no order written in the deploy notes."`, and say so in the preview.
- A note that ties two sites together (an FE that must go with the API another site shares)
  goes in `between_sites`, and the site order follows it.
- Write references only as tokens, never as a bare `#n` (it would link to the release issue's own
  repo): `{rel:owner/repo}` (the repo, its release PR and version), `{pr:owner/repo#n}`,
  `{issue:owner/repo#n}`. The renderer refuses a bare `#n`.
- Copy no secret value: name an env key or a parameter, never its value.
