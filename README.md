<!-- showcase:banner:start -->
<p align="center">
  <img src="docs/images/banner.png" alt="pick-your-ai-volunteers by Pick Your AI" width="100%">
</p>
<!-- showcase:banner:end -->

<!-- showcase:nav:start -->
**Pick Your AI** · [All repositories](https://github.com/Pick-Your-AI) · [Docs](docs/) · [Contributing](CONTRIBUTING.md) · [Security](https://github.com/Pick-Your-AI/.github/blob/main/SECURITY.md)
<!-- showcase:nav:end -->

<div align="center">

# Pick Your AI — Volunteers

<!-- showcase:badges:start -->
![Language Python](https://img.shields.io/badge/language-Python-115E59)
![Type Dataset](https://img.shields.io/badge/type-Dataset-0F766E)
![License MIT](https://img.shields.io/badge/license-MIT-115E59)
<!-- showcase:badges:end -->

<!-- showcase:tagline:start -->
**Volunteer directory, public-safe intake, placement and onboarding for Pick Your AI (being set up as a non-profit).**
<!-- showcase:tagline:end -->

</div>

---

## About

Help make AI architecture, compatibility, costs, and evidence easier to understand. This hub supports community contributions to Pick Your AI's open research, documentation, education, and software. The [documented direction](https://github.com/Pick-Your-AI/.github/blob/main/profile/README.md) is public benefit through transparent comparisons, learning, and community participation; intended benefits are not measured outcomes or a legal qualification.

> [!NOTE]
> **Legal & nonprofit disclaimer:** Pick Your AI is a **volunteer project that is being set up as a non-profit**. Incorporation, formal nonprofit recognition, fiscal sponsorship, and charitable donation eligibility are **not established by this program**. This hub neither solicits donations nor authorizes financial or legal commitments.

[Browse the directory](docs/directory.md) · [Opportunities and priority needs](docs/opportunities.md) · [Apply on GitHub](https://github.com/Pick-Your-AI/pick-your-ai-volunteers/issues/new?template=application.yml) · [Operator Project (#14)](https://github.com/orgs/Pick-Your-AI/projects/14)

## Findings

- **Recruiting capacity is currently unconfirmed.** Expressions of interest are welcome; submitting an application does not promise acceptance, a mentor, or repository access.
- **Public intake only:** The application form is public (visible to everyone, including search engines). No confidential or restricted intake channel is installed.
- **Guarded governance automation:** Decision automation (`data/authority.v2.json` `enabled: false`) remains disabled until the proposed authority policy receives explicit organizational approval.

## Method

```mermaid
flowchart LR
  A["Public Application Form<br/>(application.yml)"] --> B["Public-Safe Intake Check<br/>(github_intake.py)"]
  B --> C["Reviewer & Capacity Check<br/>(consent required for referrals)"]
  C --> D["Agreed First Task<br/>(receiving repo owner)"]
  D --> E["Work Stays in Owning Repo"]
```

1. **Apply with public-safe details only:** Share only your GitHub identity, interests, public-safe skills, approximate availability, and support needs via the [public application form](https://github.com/Pick-Your-AI/pick-your-ai-volunteers/issues/new?template=application.yml). Never post legal names, contact details, health information, or credentials.
2. **Placement review and referral consent:** A designated reviewer confirms a bounded task, authority, and capacity before acceptance. Any proposed referral to another team or repository requires your explicit agreement on your original application issue.
3. **Onboarding in the owning repository:** After acceptance, agree on a small first task and follow the receiving repository's contribution guide and conduct policy.

## Data and Sources

### Documentation Map

| Guide | Audience | Covers |
| --- | --- | --- |
| [Volunteer guide](docs/volunteer-guide.md) | Contributors | Applying, referrals, onboarding, check-ins, and withdrawing (`/volunteer`) |
| [Team / Repository / Project directory](docs/directory.md) | All | Public-safe view generated from `data/directory.v1.json` (private repos and member/lead names excluded) |
| [Opportunities and staffing needs](docs/opportunities.md) | Contributors | Priority leadership and contribution areas (unconfirmed recruiting capacity) |
| [CES 2027 volunteer roles](opportunities/ces-2027-role-brief.md) | Contributors | Five opt-in bounded tasks and private handoff boundaries |
| [Conduct and reporting concerns](docs/conduct.md) | All | Community conduct standards and escalation channels |
| [Review and escalation](docs/review.md) | Reviewers | Intake review workflow, decision states, and escalation paths |
| [Leadership and limits of authority](docs/leadership.md) | Maintainers | Authority boundaries; forms and comments never grant repo membership or permissions |
| [Maintainer and operator guide](docs/operators.md) | Operators | Intake hygiene, Project #14 sync (`scripts/project_sync.py`), audit comments, and directory refresh |
| [Versioned model & identity v2](docs/model.md), [identity-v2.md](docs/identity-v2.md) | Maintainers | Canonical schema contracts (`schemas/`) and recommendation model |
| [Future volunteer.pickyour.ai integration](docs/integration.md) | Maintainers | Planned public export contract (`public/directory.v1.json`) |
| [Injection surfaces](docs/injection-surfaces.md) | Operators | Untrusted-input boundaries and adversarial prompt-injection test fixtures |
| [Prior work](docs/prior-work.md), [verification](docs/verification.md), [unblocking](docs/unblocking.md) | Maintainers | Discovery record, verification gates, and evidence needed to unblock staffing |

## Reproduce

Install the pinned validation dependencies (`requirements.txt`) and run all checks from the repository root (Python 3.12):

```bash
python -m pip install -r requirements.txt
python scripts/validate.py
python -m unittest discover -s tests -v
python scripts/generate.py --check
```

Operators synchronizing Project #14 categorical fields use an authenticated `gh` CLI with `python scripts/project_sync.py` (reads public issues only; never copies issue bodies into Project text fields).

## Limits

- **Scope boundary:** Work stays in its owning repository. Volunteer applications and staffing records stay here; this hub does not alter research submission contracts or replace an existing issue's assignee.
- **No private data or credentials:** `scripts/validate.py` rejects exported team lead names, private repository references, broken local links, and malformed decision schemas. GitHub issue history is an operational audit log, not immutable or confidential storage.
- **Legal and financial boundary:** This hub does not solicit donations, offer paid employment, or establish tax-deductible eligibility.

## Notes

### Contributor routing

Read [CONTRIBUTING.md](CONTRIBUTING.md) and [AGENTS.md](AGENTS.md). For a blocked decision or escalation, follow [docs/review.md](docs/review.md) and the [organization escalation route](https://github.com/Pick-Your-AI/.github/blob/main/docs/governance/ESCALATION.md).

## License

Original scripts, schemas, and documentation are licensed under the [MIT License](LICENSE).
