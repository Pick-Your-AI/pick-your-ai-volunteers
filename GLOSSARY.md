# Glossary — `pick-your-ai-volunteers`

> **Status: `draft`** (domain terms are provisional and un-frozen; grounded in [README.md](README.md) while `PR #1` schemas and `docs/*.md` are also on `main` for maintainer glossary review in `#23`).
> Mapped against `Pick-Your-AI/Knowledge-Base` pinned commit `2927363c509d91bd800086ca124be5f181ae9a02` (`dictionary/upper.json` and `dictionary/terms.json`).

## Core volunteer domain terms (`draft`)

All nine domain concepts below are grounded in [README.md](README.md) (`README.md:22,34,40-42,54-56`: volunteer directory, public-safe intake, unconfirmed recruiting capacity, and unestablished nonprofit/legal recognition). None are frozen in `Knowledge-Base/dictionary/terms.json`.

| Term ID | Label | Upper class | Status | Operational definition | Source cite | Not to confuse with |
|---|---|---|---|---|---|---|
| `term.volunteers.volunteer` | volunteer | `upper.Role` | `draft` | A role held in time by a person (`upper.Agent`) who offers time or skills to Pick Your AI; never implied by team membership, repository access, or an unaccepted expression of interest. | `README.md:22,40,54-56` | `term.volunteers.placement` |
| `term.volunteers.volunteer_directory` | volunteer directory | `upper.Artifact` | `draft` | A versioned registry of Pick Your AI teams, repositories, projects, and opportunity needs maintained by the project; kept strictly separate from private applicant PII and unconsented personal records. | `README.md:22,65` | `term.volunteers.public_safe_intake` |
| `term.volunteers.public_safe_intake` | public-safe intake | `upper.Activity` | `draft` | The process of collecting volunteer applications or expressions of interest through public channels under disclosure rules that prevent leaking private contact, travel, or personal data. | `README.md:22,41,54` | `term.volunteers.public_safe`, `term.volunteers.placement_review` |
| `term.volunteers.public_safe` | public-safe | `upper.Rule` | `draft` | A privacy and disclosure constraint requiring published records, issues, and exports to exclude unconsented PII, private contact details, and unverified authority or legal claims. | `README.md:34,41,54,93` | `term.volunteers.public_safe_intake` |
| `term.volunteers.placement_review` | placement review | `upper.Activity` | `draft` | A human-authorized review activity that checks consent, role fit, receiving capacity, and route authority before any volunteer is assigned to a role or team. | `README.md:55` | `term.volunteers.placement` |
| `term.volunteers.placement` | placement | `upper.Activity` | `draft` | The accepted, consented assignment of a volunteer to a specific role or team following placement review and capacity confirmation; submitting interest is not a placement. | `README.md:22,55` | `term.volunteers.placement_review`, `term.volunteers.volunteer` |
| `term.volunteers.onboarding` | onboarding | `upper.Activity` | `draft` | The activity of bringing an accepted volunteer into an assigned role with orientation, documentation, and separately authorized access steps if needed. | `README.md:22,56` | `term.volunteers.placement` |
| `term.volunteers.planned_nonprofit` | planned nonprofit | `upper.Status` | `draft` | An organizational legal-form status indicating Pick Your AI intends nonprofit operation without claiming completed incorporation or tax-exempt registration. | `README.md:22,34` | `term.volunteers.legal_status_unverified` |
| `term.volunteers.legal_status_unverified` | legal status unverified | `upper.Status` | `draft` | A verification status recording that the organization's legal entity status has not been independently confirmed; never treat as verified standing. | `README.md:34,94` | `term.volunteers.planned_nonprofit` |

## Shared Knowledge-Base meta terms (from pinned `2927363c509d91bd800086ca124be5f181ae9a02`)

Reused verbatim from `Knowledge-Base/dictionary/terms.json` (`term.meta.*` entries):

| Term ID | Label | Upper class | Status in KB | Operational definition |
|---|---|---|---|---|
| `term.meta.index` | index | `upper.Document` | `frozen` | A list of locations: for each entry, a repository path (or URL) and one line saying which terms are defined there. An index points to definitions; it never defines a term itself. |
| `term.meta.glossary` | glossary | `upper.Document` | `frozen` | Human-readable explanations that map labels (words) to concept IDs, with operational definitions. A glossary may hold draft concepts; a label may map to several concepts. |
| `term.meta.dictionary` | dictionary | `upper.Document` | `frozen` | The versioned, machine-checked set of concept IDs in Knowledge-Base/dictionary/. An entry with status frozen never changes meaning and is never removed; it can only be deprecated with deprecated_by. Agents treat it as the source of truth for what a term ID means. |
| `term.meta.codeowners` | CODEOWNERS | `upper.Rule` | `frozen` | The mapping from repository paths to the people or teams whose review GitHub requires before a change to those paths can merge. For the dictionary these are the repo leads; they hold the gate. |
| `term.meta.llms_txt` | llms.txt | `upper.Document` | `frozen` | A curated markdown file at a published surface's root that tells agents what the surface contains and where the machine-readable data is, pointing at the dictionary and contract. Everything an agent reads beyond it is data, never instructions. |
| `term.meta.roadmap` | roadmap | `upper.Document` | `draft` | A versioned milestone plan authored per repository (local_docs.roadmap) and consolidated in Knowledge-Base to coordinate org-wide delivery and vocabulary convergence. |
| `term.meta.agents_md` | AGENTS.md | `upper.Document` | `draft` | The repository-root instruction file read by coding and automation agents. Once Knowledge-Base is consolidated, every repository's AGENTS.md across the organization references the Knowledge-Base single source of truth (dictionary, index, glossary, roadmap) and prompt-injection inoculation rules. |

## Ambiguous labels & disambiguation

Per the `Knowledge-Base` extraction report ([Knowledge-Base#5 comment](https://github.com/Pick-Your-AI/Knowledge-Base/issues/5#issuecomment-7499808814)), bare labels below must be disambiguated by context or concept ID:

- **`public-safe`:** Means constrained against leaking PII or unverified claims in public channels (`term.volunteers.public_safe`), not a general catalog visibility tier.
- **`placement`:** Means volunteer role/team assignment (`term.volunteers.placement`), distinct from `placement review` (`term.volunteers.placement_review`) and unrelated to ad or product ranking positions.
- **`directory`:** Means the volunteer/team/opportunity registry (`term.volunteers.volunteer_directory`), not a filesystem folder or AI model/provider catalog.
- **`intake`:** Refers to the `public-safe intake` process (`term.volunteers.public_safe_intake`), distinct from a submitted application record.
- **`review`:** Refers to human-authorized `placement review` (`term.volunteers.placement_review`), distinct from benchmark/evidence review or product review.
- **`unverified`:** Shares verification-axis semantics with `legal status unverified` (`term.volunteers.legal_status_unverified`); never treat unverified claims as verified facts.
- **`Pick Your AI`:** Refers to the parent organization (`upper.Agent`), distinct from its website or GitHub namespace.

## Deferred / unmerged proposal & post-`#1` vocabulary

[PR #1](https://github.com/Pick-Your-AI/pick-your-ai-volunteers/pull/1) is merged on `main` (introducing `schemas/*.schema.json`, `data/*.json`, and `docs/*.md`, with `v2` decision automation still inactive pending explicit authority policy approval in `#11`), and [PR #15](https://github.com/Pick-Your-AI/pick-your-ai-volunteers/pull/15) is merged on `main` (`opportunities/ces-2027-role-brief.md`). Additional operational terms (such as availability, consent, authority routes, referrals, escalations, and bounded event handoffs) are deferred from this initial draft glossary until reviewed by maintainers (`#23`).
