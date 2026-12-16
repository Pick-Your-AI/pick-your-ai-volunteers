# Volunteer hub

Read CONTRIBUTING.md, docs/operators.md and docs/review.md before editing. Preserve existing issue assignees and audit comments. Use isolated branches; never weaken organization review rules. No role titles, team membership or repository permissions prove volunteer selection authority. Keep unresolved policy inactive. Never collect private applicant data or automatically invite anyone. Generated files come from scripts/generate.py. Synthetic identities belong only in tests. Do not edit imported research contracts.

## Decisions and escalation

Ask in the issue or PR first. If a decision is stuck or nobody responds, follow the [escalation guide](https://github.com/Pick-Your-AI/.github/blob/main/docs/governance/ESCALATION.md) and this repository's entry, ID `1439294441`, in the [routing policy](https://github.com/Pick-Your-AI/.github/blob/main/governance/escalation-policy.json). The route is [Lead Maintainers - Volunteers](https://github.com/orgs/Pick-Your-AI/teams/lead-maintainers-volunteers) → its GitHub team maintainers, then CompleteDotTech. Resolve current people with a fresh read, because team membership and access are not accepted ownership. Record any vacant stage and use its [approved interim fallback](https://github.com/Pick-Your-AI/.github/blob/main/docs/governance/DECISIONS.md#interim-fallbacks). This route covers repository questions. Volunteer applications follow [docs/review.md](docs/review.md), whose reviewer authority stays separate and inactive until its own decision. To join a team, start in the Pick Your AI Discord: request the GitHub organization through the bot, then use the bot's team picker, where the team's leads and maintainers vote. Nobody is invited to a team directly.

## Brand and styling

Pick Your AI's look is defined once, in the [brand kit](https://github.com/Pick-Your-AI/pick-your-ai-brand-kit). Follow it instead of inventing styles:

- **Colours:** use the kit's design tokens (`--color-*` from a vendored `tokens/tokens.css` that keeps its version header). Never add a colour that is not in the [palette](https://github.com/Pick-Your-AI/pick-your-ai-brand-kit/blob/main/colours.md); for a tint, `color-mix()` a token.
- **Type:** Space Grotesk, DM Sans and IBM Plex Mono through `--font-display`, `--font-body` and `--font-mono`, self-hosted. No Google Fonts or other font CDNs.
- **Logo and name:** copy logo files from the kit's [`logo/`](https://github.com/Pick-Your-AI/pick-your-ai-brand-kit/tree/main/logo) unchanged; never redraw, recolour or regenerate them. Write the name **Pick Your AI**, not "PickYour.AI" or "PickYourAI".
- **Accessibility:** light and dark themes, WCAG 2.2 AA contrast in both, a visible focus ring, and never colour alone for status.
- **Images:** follow the kit's [imagery rules](https://github.com/Pick-Your-AI/pick-your-ai-brand-kit/blob/main/imagery.md) and record provenance for every generated image.
- **Changes:** a new colour, font or logo variant starts as a Decision issue in the brand kit repository, not as a local edit. The `brand-check` CI job reports drift.
