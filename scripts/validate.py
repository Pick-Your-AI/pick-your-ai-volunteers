import json
import re
import subprocess
from pathlib import Path
from datetime import datetime, timezone
from jsonschema import Draft202012Validator, FormatChecker
from program import fresh

ROOT = Path(__file__).resolve().parents[1]


# Team descriptions are copied from GitHub, where some name the people who lead the team.
# The public directory must not export them (docs/operators.md).
LEAD_NAME = re.compile(
    r"\b(?:initial\s+|interim\s+|co-?)?lead(?:er)?s?\s*(?:[:\u2013\u2014-]|(?:is|are|was|were)\b)"  # "Lead: x", "Leaders are x"
    r"|\blead(?:er)?s?\s+\w+\s*:"                                         # "Lead maintainer: x"
    r"|\bmaintainers?(?:\(s\))?\s*:"                                      # "Maintainers: x"
    r"|\b(?:led|lead|maintained|owned)\s+by\b"                             # "Led by x", "Owned by x"
    r"|\b(?:owners?|contacts?|point\s+of\s+contact|poc)\s*(?:[:\u2013\u2014-]|(?:is|are)\b)"  # "Owner - x"
    r"|(?<![\w.])@[A-Za-z0-9][A-Za-z0-9-]*",                           # "@login" (not an e-mail or "Folding@home")
    re.I,
)


def names_a_lead(description):
    return bool(LEAD_NAME.search(description or ''))


# An opportunity must not tell applicants a team is empty when the live read found members.
# Member presence alone does not fill a role (docs/model.md), so only the wording is checked.
EMPTY_PREDICATE = re.compile(r"\b(?:is|are)\s+(?:recorded\s+as\s+)?empty\b|\bhas\s+no\s+members\b", re.I)
GENERIC_TEAM_EMPTY = re.compile(
    r"\b(?:(?:this|the)\s+)?(?:specialty\s+|lead\s+)?team\s+(?:(?:is|are)\s+(?:recorded\s+as\s+)?empty|has\s+no\s+members)\b",
    re.I,
)


def _named_subject_team(prefix: str, linked: list[dict]) -> dict | None:
    """Return the linked team whose full name ends ``prefix`` (longest match wins)."""
    best: dict | None = None
    best_len = 0
    for team in linked:
        name = (team.get('name') or '').strip()
        if not name or len(name) <= best_len:
            continue
        if re.search(rf"(?<!\w){re.escape(name)}$", prefix, re.I):
            best = team
            best_len = len(name)
    return best


def _text_calls_populated_team_empty(text: str, linked: list[dict], empty_teams: list[dict]) -> bool:
    for clause in re.split(r'[.;!?\n]+', text or ''):
        for match in EMPTY_PREDICATE.finditer(clause):
            prefix = clause[:match.start()].rstrip()
            subject_team = _named_subject_team(prefix, linked)
            if subject_team is not None:
                if subject_team['membership_observation'] == 'members_present':
                    return True
                continue
            if GENERIC_TEAM_EMPTY.search(clause) and not empty_teams:
                return True
    return False


def stale_empty_claims(directory):
    teams = {t['id']: t for t in directory['teams']}
    stale = []
    for o in directory['opportunities']:
        linked = [teams[t] for t in o.get('team_ids', []) if t in teams]
        populated = [t for t in linked if t['membership_observation'] == 'members_present']
        if not populated:
            continue
        empty_teams = [t for t in linked if t['membership_observation'] != 'members_present']
        if _text_calls_populated_team_empty(o.get('description') or '', linked, empty_teams) or _text_calls_populated_team_empty(o.get('priority_rationale') or '', linked, empty_teams):
            stale.append(o['id'])
    return stale


# The CES 2027 brief publishes coverage by role and broad window only (volunteers #12):
# no roster, exact travel or sleep windows, handles or contact details. The pattern below is a
# tripwire for common formats, not a guarantee: names and dates still need a human read.
COVERAGE_BRIEF = 'opportunities/ces-2027-role-brief.md'
COVERAGE_HEADING = '## What coverage can be shared'
COVERAGE_STATES = {'unconfirmed', 'covered', 'needs handoff'}
COVERAGE_PRIVATE = re.compile(
    r"(?<![\w.])@[A-Za-z0-9][A-Za-z0-9-]*"                  # "@login"
    r"|[\w.+-]+@[\w-]+\.[\w.-]+"                           # e-mail address
    r"|\+\d[\d ().-]{7,}\d"                                # international phone
    r"|(?<![\w-])(?:\(\d{3}\)\s*|\d{3}[-. ])\d{3}[-. ]\d{4}\b"  # 202-555-0123, (202) 555-0123, 555.010.0000
    r"|\b\d{1,2}(?::\d{2})?\s*[ap]\.?m\b\.?"                 # 11pm, 7 a.m., 9:30 AM
    r"|\b\d{1,2}:\d{2}\b"                                  # 16:00
    r"|\b(?:[01]\d|2[0-3])[0-5]\d\s*(?:h|hrs?|hours|utc|gmt|z)\b"  # 1600h, 0900 UTC
    r"|\b(?:[01]\d|2[0-3])[0-5]\d\s*[\u2013\u2014-]\s*(?:[01]\d|2[0-3])[0-5]\d\b",  # 2300-0700
    re.I,
)


def _table_after(lines, start):
    """Rows (as cell lists) of the first Markdown table at or after line ``start``, header and divider skipped."""
    i = start
    while i < len(lines) and not lines[i].lstrip().startswith('|'):
        if i > start and lines[i].startswith('## '):
            return []
        i += 1
    rows = []
    while i < len(lines) and lines[i].lstrip().startswith('|'):
        rows.append([cell.strip() for cell in lines[i].strip().strip('|').split('|')])
        i += 1
    return rows[2:]


def coverage_problems(text):
    """Problems with the brief's public coverage table: every role once, a broad window, a public state, nothing private."""
    lines = text.splitlines()
    roles = [row[0] for row in _table_after(lines, 0)]
    try:
        start = next(n for n, line in enumerate(lines) if line.strip() == COVERAGE_HEADING)
    except StopIteration:
        return [f'missing section "{COVERAGE_HEADING}"']
    rows = _table_after(lines, start)
    if not rows:
        return ['coverage section has no table']
    problems = []
    listed = [row[0] for row in rows]
    for role in roles:
        if listed.count(role) != 1:
            problems.append(f'role "{role}" must appear exactly once in the coverage table')
    for role in listed:
        if role not in roles:
            problems.append(f'coverage row "{role}" is not a role in the brief')
    for row in rows:
        if len(row) < 3:
            problems.append(f'coverage row "{row[0]}" needs role, window and state')
            continue
        if not row[1]:
            problems.append(f'coverage row "{row[0]}" has no window')
        if row[2].strip('`*_ ').lower() not in COVERAGE_STATES:
            problems.append(f'coverage row "{row[0]}" has state "{row[2]}"; use unconfirmed, covered or needs handoff')
        for cell in row:
            hit = COVERAGE_PRIVATE.search(cell)
            if hit:
                problems.append(f'coverage row "{row[0]}" publishes "{hit.group(0)}"; keep handles, contacts and exact times private')
    return problems


def validate_authority(policy, ids):
    schema = json.loads((ROOT / 'schemas/authority.v2.schema.json').read_text(encoding='utf-8'))
    Draft202012Validator(schema, format_checker=FormatChecker()).validate(policy)
    identities = [record['github_user_id'] for record in policy['reviewers'].values()]
    assert len(identities) == len(set(identities)), 'Reviewer account IDs must be unique'
    for record in policy['reviewers'].values():
        assert set(record['destinations'] + record['escalation_approvers']) <= policy['reviewers'].keys()
    assert set(policy['fallbacks'].values()) <= policy['reviewers'].keys()
    order = ['team_reviewer', 'repository_maintainer', 'repository_lead', 'parent_team_reviewer', 'organization_fallback']
    for scope, route in policy['routes'].items():
        assert scope in ids, 'Unknown routing scope'
        ranks = [order.index(step['role']) for step in route]
        assert ranks == sorted(ranks), 'Routing roles out of order'
        assert len({step['reviewer'] for step in route}) == len(route), 'Repeated routing recipient'
        assert all(step['reviewer'] in policy['reviewers'] for step in route)


def markdown_pages(root=ROOT):
    """Every tracked Markdown file, so a page outside docs/ cannot gain a dead local link unnoticed."""
    try:
        listed = subprocess.run(['git', '-C', str(root), 'ls-files', '-z', '--', '*.md'], capture_output=True, check=True).stdout
        return sorted(root / name for name in listed.decode('utf-8').split('\0') if name)
    except (OSError, subprocess.CalledProcessError):  # not a git checkout (e.g. a source archive)
        return sorted(p for p in root.rglob('*.md')
                      if not any(part.startswith('.') and part != '.github' for part in p.relative_to(root).parts))


def broken_local_links(pages, root=ROOT):
    broken = []
    for page in pages:
        for target in re.findall(r'\]\(([^)]+)\)', page.read_text(encoding='utf-8')):
            if '://' not in target and not target.startswith('#') and not (page.parent / target.split('#')[0]).exists():
                try:
                    shown = page.relative_to(root).as_posix()
                except ValueError:  # a page outside root: fall back to its name
                    shown = page.name
                broken.append(f'{shown}: {target}')
    return broken


def validate():
    d = json.loads((ROOT / 'data/directory.v1.json').read_text(encoding='utf-8'))
    schema = json.loads((ROOT / 'schemas/directory.v1.schema.json').read_text(encoding='utf-8'))
    Draft202012Validator(schema, format_checker=FormatChecker()).validate(d)
    kinds = ('teams', 'repositories', 'projects', 'roles', 'opportunities', 'routing_policies')
    ids = [r['id'] for kind in kinds for r in d[kind]]
    assert len(ids) == len(set(ids)), 'Duplicate ID'
    for kind in kinds:
        for r in d[kind]:
            for key, target in [('team_ids', 'teams'), ('repository_ids', 'repositories'), ('project_ids', 'projects'), ('role_ids', 'roles')]:
                assert set(r.get(key, [])) <= {v['id'] for v in d[target]}, 'Dangling relation'
            if r.get('parent_team_id'):
                assert r['parent_team_id'] in {v['id'] for v in d['teams']}
            if 'github' in r:
                assert r['github']['url'].startswith(('https://github.com/Pick-Your-AI/', 'https://github.com/orgs/Pick-Your-AI/'))
                assert fresh(r['verified_at'], datetime.now(timezone.utc)), 'Stale directory evidence: refresh live source'
    assert all(o['routing_policy_id'] in {r['id'] for r in d['routing_policies']} for o in d['opportunities'])
    policy = json.loads((ROOT / 'data/authority.v2.json').read_text(encoding='utf-8'))
    validate_authority(policy, ids)
    # Prevent accidentally exporting internal-directory or application fields.
    assert 'internal-discussion' not in json.dumps(d)
    # Team descriptions are copied from GitHub; never export the people they name as leads.
    assert not any(names_a_lead(t['description']) for t in d['teams']), 'Team description names a lead: strip it before export'
    stale = stale_empty_claims(d)
    assert not stale, f'Opportunity says its team is empty, but the team has members: {stale}'
    problems = coverage_problems((ROOT / COVERAGE_BRIEF).read_text(encoding='utf-8'))
    assert not problems, f'{COVERAGE_BRIEF} coverage table: {problems}'
    broken = broken_local_links(markdown_pages())
    assert not broken, f'Broken local links: {broken}'
    print(f'Validated {len(ids)} canonical records; no private application data loaded.')


if __name__ == '__main__':
    validate()
