# Repository Index — `pick-your-ai-volunteers`

> Inventory of verified files on `main` and the local vocabulary foundation introduced for review (`#20`–`#24`). An index points to where definitions and rules live; it does not define domain terms itself.

## Verified files on `main` (commit `19cff98`)

| Path | Role & vocabulary scope |
|---|---|
| [README.md](README.md) | Repository overview, program scope (`README.md:22,40-42,54-56`), unverified nonprofit/legal status notice (`README.md:34`), public-safe intake boundary, unconfirmed recruiting capacity, and disabled decision automation (`PR #44`). |
| [LICENSE](LICENSE) | MIT license (`PR #14`, merged). |
| [CONTRIBUTING.md](CONTRIBUTING.md), [AGENTS.md](AGENTS.md), [paseo.json](paseo.json), [requirements.txt](requirements.txt) | Contributor rules, agent instructions (including the published escalation route, `PR #37`), worktree lifecycle config, and Python dependencies (`PR #1`, merged). |
| `schemas/*.schema.json`, `data/*.json`, [public/directory.v1.json](public/directory.v1.json) | Versioned directory, application, decision, authority (`v2`, unresolved policy inactive), project, and verification artifacts (`PR #1`, merged; generated outputs via `scripts/generate.py`). |
| `.github/ISSUE_TEMPLATE/*.yml`, `.github/pull_request_template.md`, `.github/showcase.yml` | Public-safe application, availability, opportunity, and referral issue forms and repository templates (`PR #1`, merged). |
| [.github/workflows/intake.yml](.github/workflows/intake.yml), [.github/workflows/validate.yml](.github/workflows/validate.yml), [.github/workflows/project-sync.yml](.github/workflows/project-sync.yml) | Intake, validation, and operator project sync workflows (`PR #1`, `PR #35`, `PR #45`, merged; decision automation remains disabled pending explicit authority approval). |
| [.github/workflows/pullfrog.yml](.github/workflows/pullfrog.yml), [.github/workflows/pullfrog-routine.yml](.github/workflows/pullfrog-routine.yml), [.github/workflows/pullfrog-final.yml](.github/workflows/pullfrog-final.yml), [.github/scripts/pullfrog_context.py](.github/scripts/pullfrog_context.py), [.github/scripts/pullfrog_routine.py](.github/scripts/pullfrog_routine.py), [.github/scripts/pullfrog_final.py](.github/scripts/pullfrog_final.py) | Manual `workflow_dispatch` Pullfrog agent runner (`actions/checkout@d23441a…` v6, `pullfrog/pullfrog@bc44c37…` v0.1.187; `PR #19`, `PR #38`, merged) that takes an explicit caller `prompt`, and routine/final review workflows with their scripts (`PR #49`, merged). None of them defines domain schemas. |
| `scripts/*.py`, `tests/*.py`, `docs/*.md` | Generator, validator, intake, sync, program scripts, unit tests (including adversarial prompt-injection fixtures, `PR #39` and `PR #41`), and operator/volunteer docs including branded standard-doc copies (`PR #1`, `PR #33`, `PR #36`, `PR #47`, `PR #48`, merged). |
| `assets/*` (`PROMPTS.md`, `icon.png`, `social-preview.png`), `docs/images/*` (`banner.png`, `card.svg`, `.showcase.json`), [.gitattributes](.gitattributes), [.gitignore](.gitignore) | Showcase imagery, prompts, assets, and repository configuration present on `main`. |
| [.brand-check.yml](.brand-check.yml), [.github/workflows/brand-check.yml](.github/workflows/brand-check.yml), [.github/CODEOWNERS](.github/CODEOWNERS) | Warn-mode brand-check CI workflow running all six brand checks, brand-kit guidance in `AGENTS.md`, and brand-kit exception ownership (`PR #26`, `PR #28`, `PR #43`, merged). |
| [data/directory.v1.json](data/directory.v1.json), [public/directory.v1.json](public/directory.v1.json), [docs/directory.md](docs/directory.md) | Directory refreshed from live GitHub reads (`PR #29`, merged); lead names are no longer exported from team descriptions (`PR #31`, merged). |
| [opportunities/ces-2027-role-brief.md](opportunities/ces-2027-role-brief.md) | CES 2027 opt-in role briefs and private handoffs, linked from `README.md` (`PR #15`, merged; `#12`, open). |

## Vocabulary foundation files (this change)

| Path | Role & vocabulary scope |
|---|---|
| [INDEX.md](INDEX.md) | This repository inventory of verified `main` files, vocabulary foundation docs, and unmerged proposals. |
| [GLOSSARY.md](GLOSSARY.md) | Draft domain glossary grounded in `README.md` plus shared Knowledge-Base meta terms, upper-class attachments, and label disambiguations. |
| [ROADMAP.md](ROADMAP.md) | Local milestone plan grounded in issues and PRs (`#1`, `#2`–`#8`, `#11`, `#12`, `#20`–`#24`). |
| [llms.txt](llms.txt) | Static AI-reader entry point referencing the pinned Knowledge-Base dictionary, planned-nonprofit/unverified-legal-status boundaries, privacy-safe intake rules, and prompt-injection inoculation. |
| [AGENTS.md](AGENTS.md) | Root agent instructions extending `PR #1`'s operational rules with local vocabulary docs, Knowledge-Base dictionary references, privacy-safe intake rules, and untrusted external text handling. |
| [.github/CODEOWNERS](.github/CODEOWNERS) | Preserves `.brand-check.yml` ownership (`PR #26`) and adds scoped review ownership for the vocabulary foundation files and `.github/CODEOWNERS` under `@Pick-Your-AI/lead-maintainers-volunteers`. |

## Upstream vocabulary single source of truth

- Pinned `Pick-Your-AI/Knowledge-Base` revision: `2927363c509d91bd800086ca124be5f181ae9a02`
  - Upper ontology classes: [`dictionary/upper.json`](https://github.com/Pick-Your-AI/Knowledge-Base/blob/2927363c509d91bd800086ca124be5f181ae9a02/dictionary/upper.json)
  - Dictionary terms: [`dictionary/terms.json`](https://github.com/Pick-Your-AI/Knowledge-Base/blob/2927363c509d91bd800086ca124be5f181ae9a02/dictionary/terms.json)
- Paired Knowledge-Base handback target: `vocab/pick-your-ai-volunteers.yaml` (`handback: draft`).

## Proposed / unmerged work (not yet on `main`)

The files and structures below exist only in tracking issues or inactive configs and MUST NOT be treated as merged or active on `main`:

- **Unresolved `v2` authority policy activation (`#11`, `docs/unblocking.md`):** Guarded workflows and `data/authority.v2.json` are merged from `PR #1`, while decision automation stays disabled until explicit authority policy approval.
- **Paused staffing & leadership opportunity records (`#2`–`#8`):** Open issues labeled `status:blocked`; recruiting is paused with unknown openings and unconfirmed receiving capacity.
- **Vocabulary foundation & Knowledge-Base handback (`#20` to `#24`):** The index (`#20`) and glossary (`#21`) issues are completed. The issues for CODEOWNERS (`#22`), dictionary freeze selection (`#23`), and `llms.txt` / inoculation (`#24`) are still open.
