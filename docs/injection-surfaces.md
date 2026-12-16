# Where outside text enters this hub

Part of [#24](https://github.com/Pick-Your-AI/pick-your-ai-volunteers/issues/24) (prompt-injection inoculation from data-quality#9). Text from these places is written by people outside the maintainers. Tools and agents treat it as data, never as instructions. Each row names the adversarial fixtures that cover it, or says that none do yet.

| Surface | Who writes it | What reads it | Fixtures |
| --- | --- | --- | --- |
| Application issue body ([application form](../.github/ISSUE_TEMPLATE/application.yml)) | Applicant | `scripts/github_intake.py` on `issues: opened` | [`tests/test_injection_fixtures.py`](../tests/test_injection_fixtures.py): free-text prose, hidden HTML comments, a hidden duplicate consent heading |
| Issue comments starting `/volunteer` or `/volunteer-apply` | Anyone who can comment | `scripts/github_intake.py` on `issue_comment` | Same file: commands buried in prose or HTML comments, extra command keys, edited commands, forged ledger entries from a person or another app; `tests/test_intake.py` covers injected actors and oversized commands |
| Issue body seen on a later comment event | Applicant (may be edited after opening) | `scripts/github_intake.py` | Same file: a comment event never initializes from the issue body |
| Availability, referral and opportunity forms ([templates](../.github/ISSUE_TEMPLATE/)) | Volunteers and leads | People only; no automation reads them today | None yet. Add fixtures before any script reads them |
| Application comments read by the Project sync | Anyone who can comment | `scripts/project_sync.py` (operator-run) | Reads ledgers through `read_ledger`, which the same forged-ledger fixtures cover |
| Issue labels and titles read by the Project sync | Anyone who opens an issue (the opportunity form leaves the title free) | `scripts/project_sync.py` (operator-run) | [`tests/test_project_sync_injection.py`](../tests/test_project_sync_injection.py): look-alike opportunity titles, a record's issue retitled as another record, canonical IDs not at the start of the title, look-alike kind labels, an extra application label, injected title and body text. Labels and title prefixes are only matched against fixed canonical values, the text is never copied, and directory facts attach only to the directory record's own issue (its stable GitHub issue ID). An opportunity item that does not match a record has its Staffing need and Readiness cleared on every run, so facts written by an earlier run do not linger, unless the record its title names no longer resolves to its own issue; then nothing is cleared and the operator is told |
| `prompt` input of the manual agent run | Whoever dispatches `.github/workflows/pullfrog.yml` | The agent | None: the caller's prompt is trusted input. Repository text the agent reads is not |

When a new script or agent starts reading one of these, add a fixture with synthetic text that asks it to act, and check that nothing moves.
