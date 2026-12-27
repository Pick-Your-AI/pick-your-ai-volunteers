import json
import re
import subprocess
from pathlib import Path
from datetime import datetime, timedelta, timezone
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

    # CI prints these diagnostics. A rejected value can also appear in a role or state error.
    def label(value, fallback='[redacted]'):
        return fallback if COVERAGE_PRIVATE.search(value) else f'"{value}"'

    problems = []
    listed = [row[0] for row in rows]
    for number, role in enumerate(roles, 1):
        if listed.count(role) != 1:
            problems.append(f'role {label(role, str(number))} must appear exactly once in the coverage table')
    for number, row in enumerate(rows, 1):
        where = f'coverage row {label(row[0], str(number))}'
        if row[0] not in roles:
            problems.append(f'{where} is not a role in the brief')
        for column, cell in enumerate(row, 1):
            if COVERAGE_PRIVATE.search(cell):
                problems.append(f'Please keep handles, contacts and exact times private. Check coverage row {number}, column {column}.')
        if len(row) < 3:
            problems.append(f'{where} needs role, window and state')
            continue
        if not row[1]:
            problems.append(f'{where} has no window')
        if row[2].strip('`*_ ').lower() not in COVERAGE_STATES:
            problems.append(f'{where} has state {label(row[2])}. Please use unconfirmed, covered or needs handoff')
    return problems



# Volunteers #12 also asks that each role lists its effort, where it can be done, its output and
# handoff, and a stop condition, and that the brief offers time-zoned remote windows and one
# asynchronous option. The brief promises "one task, not an entire shift", so no role may
# estimate more than two hours. Windows stay proposed until a volunteer accepts privately.
ROLE_BRIEF_HEADER = ['Role', 'When and where it can be done', 'Output and handoff', 'Stop condition']
ROLE_BRIEF_WINDOWS = '## Pick a window privately'
ROLE_BRIEF_MAX_MINUTES = 120
ROLE_BRIEF_MODES = re.compile(r'\b(?:remote|asynchronous|async|on-site|offline)\b', re.I)
# Minutes or hours, so a shift written in hours ("3 hours") counts against the cap too.
ROLE_BRIEF_EFFORT = re.compile(
    r'(?<![\d.,])(\d[\d,]*(?:\.\d+)?)(?:\s*[\u2013\u2014-]\s*(\d[\d,]*(?:\.\d+)?))?\s*'
    r'(min(?:ute)?s?|h(?:(?:ou)?rs?)?)\b', re.I)
# "2 hours 30 minutes", "2 h, 30 min", "1h30" or "2 hours 30-45 min" is one estimate, summed before the cap applies.
ROLE_BRIEF_COMPOUND = re.compile(
    r'(?<![\d.,])(\d+(?:\.\d+)?)\s*h(?:(?:ou)?rs?)?\s*,?\s*(?:and\s+)?(\d{1,2})'
    r'(?:\s*[\u2013\u2014-]\s*(\d{1,2}))?(?:\s*min(?:ute)?s?)?\b', re.I)
ROLE_BRIEF_WINDOW = re.compile(
    r'`(\d{2}):(\d{2})[\u2013\u2014-](\d{2}):(\d{2}) UTC`\s*=\s*`(\d{2}):(\d{2})[\u2013\u2014-](\d{2}):(\d{2}) ([A-Za-z]+(?:/[A-Za-z0-9_+-]+)+)`'
    r'(?:\s*\(([^()]*)\))?')
# Any UTC time or range, in any spelling, so a window the strict form above misses is reported, not skipped.
# 16:00, 1600, 4pm and 16h spellings, with UTC, GMT or a Z suffix.
_ANY_TIME = r'\d{1,2}(?::\d{2}|[0-5]\d)?(?:\s*[ap]\.?m\.?|\s*h)?'
ROLE_BRIEF_ANY_UTC = re.compile(
    rf'\b{_ANY_TIME}(?:\s*[\u2013\u2014-]\s*{_ANY_TIME})?(?:\s*(?:UTC|GMT)\b|Z\b)', re.I)
ROLE_BRIEF_DATE = re.compile(
    r'\b(Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday)?,?\s*(\d{1,2}) '
    r'(January|February|March|April|May|June|July|August|September|October|November|December) (\d{4})\b')
ROLE_BRIEF_WINDOW_FORM = 'as `HH:MM-HH:MM UTC` = `HH:MM-HH:MM Area/City`'


def _minutes(number, unit):
    """An effort figure in whole minutes, from minutes or hours."""
    value = float(number.replace(',', ''))
    return round(value * 60) if unit.lower().startswith('h') else round(value)


def _compound_minutes(match):
    """A compound hours-and-minutes estimate, or range, rewritten as plain minutes."""
    hours = _minutes(match.group(1), 'h')
    low, high = int(match.group(2)), match.group(3)
    return f'{hours + low}\u2013{hours + int(high)} min' if high else f'{hours + low} min'


def _brief_date(match, problems):
    """The date a ROLE_BRIEF_DATE match names, after checking it is real and its weekday fits."""
    weekday, day, month, year = match.groups()
    try:
        on = datetime.strptime(f'{day} {month} {year}', '%d %B %Y').date()
    except ValueError:
        problems.append(f'window date "{match.group(0).strip()}" is not a real date')
        return None
    if weekday and on.strftime('%A') != weekday:
        problems.append(f'{on.isoformat()} is a {on.strftime("%A")}, not a {weekday}')
    return on


def _window_problems(section):
    """Proposed UTC windows, each with a local time that matches its date, and one async option."""
    problems = []
    if not re.search(r'\bproposed\b', section, re.I):
        problems.append('window section must say the windows are proposed, not staffed')
    if not re.search(r'^\s*[-*]\s*\**asynchronous', section, re.I | re.M):
        problems.append('window section needs an asynchronous option')
    windows = list(ROLE_BRIEF_WINDOW.finditer(section))
    if not windows:
        problems.append(f'window section needs at least one UTC window with its local time, {ROLE_BRIEF_WINDOW_FORM}')
        return problems
    covered = [(w.start(), w.end()) for w in windows]
    for hit in ROLE_BRIEF_ANY_UTC.finditer(section):
        if not any(a <= hit.start() < b for a, b in covered):
            problems.append(f'UTC window "{hit.group(0)}" needs its local time, {ROLE_BRIEF_WINDOW_FORM}')
    # A local date written after a window describes that window only; it never sets the UTC date of the next.
    dates = [d for d in ROLE_BRIEF_DATE.finditer(section) if not any(a <= d.start() < b for a, b in covered)]
    if not dates:
        problems.append('window section needs the date the windows are on, such as Thursday 7 January 2027')
        return problems
    days = {d.start(): _brief_date(d, problems) for d in dates}
    try:
        from zoneinfo import ZoneInfo, ZoneInfoNotFoundError, available_timezones
    except ImportError:  # pragma: no cover - Python 3.9+ always has zoneinfo
        return problems
    if not available_timezones():  # no time zone database here (e.g. Windows without tzdata)
        return problems
    for window in windows:
        uh, um, uh2, um2, lh, lm, lh2, lm2 = (int(g) for g in window.groups()[:8])
        zone, local_note = window.group(9), window.group(10)
        shown = window.group(0).split('`')[1]
        if max(uh, uh2, lh, lh2) > 23 or max(um, um2, lm, lm2) > 59:
            problems.append(f'window "{window.group(0)}" has a time that does not exist')
            continue
        # The date in force is the last one written before the window, or else the section's first.
        before = [n for n in days if n < window.start()]
        on = days[max(before)] if before else days[min(days)]
        if on is None:
            continue
        try:
            tz = ZoneInfo(zone)
        except (ZoneInfoNotFoundError, ValueError):
            problems.append(f'window {shown} names unknown time zone "{zone}"')
            continue
        begin = datetime(on.year, on.month, on.day, uh, um, tzinfo=timezone.utc)
        finish = datetime(on.year, on.month, on.day, uh2, um2, tzinfo=timezone.utc)
        if finish <= begin:  # the window crosses midnight UTC
            finish += timedelta(days=1)
        # A reader in that zone goes by the stated date, so a local start on another day must say so.
        local_day = begin.astimezone(tz).date()
        named = ROLE_BRIEF_DATE.search(local_note or '')
        named_day = _brief_date(named, problems) if named else None
        if named is not None:
            # A local date written after a window must be the window's local date, rollover or not.
            if named_day is not None and named_day != local_day:
                problems.append(f'window {shown} starts on {local_day.isoformat()} in {zone}, '
                                f'not {named_day.isoformat()} as written')
        elif local_day != on:
            problems.append(f'window {shown} starts on {local_day.isoformat()} in {zone}, not {on.isoformat()}; '
                            f'write the local date after it, such as ({local_day.strftime("%A")} '
                            f'{local_day.day} {local_day.strftime("%B %Y")})')
        for utc, (expected_h, expected_m) in [(begin, (lh, lm)), (finish, (lh2, lm2))]:
            local = utc.astimezone(tz)
            if (local.hour, local.minute) != (expected_h, expected_m):
                problems.append(f'window {shown} says {expected_h:02d}:{expected_m:02d} {zone} for '
                                f'{utc.hour:02d}:{utc.minute:02d} UTC; on {on.isoformat()} it is '
                                f'{local.hour:02d}:{local.minute:02d}')
    return problems


def role_brief_problems(text):
    """Problems with the brief's role table and window section (volunteers #12)."""
    lines = text.splitlines()
    header = next((line for line in lines if line.lstrip().startswith('|')), None)
    if header is None:
        return ['brief has no role table']
    cells = [cell.strip() for cell in header.strip().strip('|').split('|')]
    if cells != ROLE_BRIEF_HEADER:
        return [f'role table columns must be {" | ".join(ROLE_BRIEF_HEADER)}']
    rows = _table_after(lines, 0)
    if not rows:
        return ['role table has no roles']
    problems = []
    for row in rows:
        role = row[0] or '(unnamed)'
        if not row[0]:
            problems.append('role table has a row with no role name')
        if len(row) != len(ROLE_BRIEF_HEADER):
            problems.append(f'role "{role}" needs a cell for each of: {", ".join(ROLE_BRIEF_HEADER)}')
            continue
        when, output, stop = row[1], row[2], row[3]
        summed = ROLE_BRIEF_COMPOUND.sub(_compound_minutes, when)
        efforts = [_minutes(n, effort.group(3)) for effort in ROLE_BRIEF_EFFORT.finditer(summed)
                   for n in effort.groups()[:2] if n]
        if not efforts:
            problems.append(f'role "{role}" needs an effort estimate in minutes, such as 30-45 min')
        else:
            longest = max(efforts)
            if longest > ROLE_BRIEF_MAX_MINUTES:
                problems.append(f'role "{role}" estimates {longest} min; split it so one task fits in {ROLE_BRIEF_MAX_MINUTES} min')
        if not ROLE_BRIEF_MODES.search(when):
            problems.append(f'role "{role}" must say where it can be done: remote, asynchronous, on-site or offline')
        if not output:
            problems.append(f'role "{role}" needs an output and handoff')
        if not stop:
            problems.append(f'role "{role}" needs a stop condition')
    try:
        start = next(n for n, line in enumerate(lines) if line.strip() == ROLE_BRIEF_WINDOWS)
    except StopIteration:
        return problems + [f'missing section "{ROLE_BRIEF_WINDOWS}"']
    end = next((n for n in range(start + 1, len(lines)) if lines[n].startswith('## ')), len(lines))
    return problems + _window_problems('\n'.join(lines[start + 1:end]))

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


# RFC 3986 URI schemes are 2+ characters in practice; requiring at least two characters
# prevents Windows drive paths such as "C:/secret.txt" from being skipped as schemes.
_URI_SCHEME = re.compile(r'^([A-Za-z][A-Za-z0-9+.-]+):')
_WINDOWS_DRIVE_PATH = re.compile(r'^[A-Za-z]:')
_FILE_URI = re.compile(r'^file:', re.I)

_ATX_HEADING = re.compile(r'#{1,6}(?:[ \t]|$)')
_THEMATIC_BREAK = re.compile(r'(?:(?:\*[ \t]*){3,}|(?:-[ \t]*){3,}|(?:_[ \t]*){3,})$')
_SETEXT_UNDERLINE = re.compile(r'(?:=+|-+)[ \t]*$')
_OPENING_FENCE = re.compile(r'(`{3,}|~{3,})(.*)$')
_BULLET_MARKER = re.compile(r'([-+*])(?:([ \t]+)|$)')
_ORDERED_MARKER = re.compile(r'(\d{1,9})([.)])(?:([ \t]+)|$)')
_TABLE_DELIMITER_ROW = re.compile(
    r'\|?[ \t]*:?-+:?[ \t]*(?:\|[ \t]*:?-+:?[ \t]*)*\|?[ \t]*$'
)
_HTML_BLOCK_OPENERS = (
    (1, re.compile(r'<(?:pre|script|style|textarea)(?:[ \t>]|$)', re.I),
        re.compile(r'</(?:pre|script|style|textarea)>', re.I)),
    (2, re.compile(r'<!--'), re.compile(r'-->')),
    (3, re.compile(r'<\?'), re.compile(r'\?>')),
    (4, re.compile(r'<![A-Za-z]'), re.compile(r'>')),
    (5, re.compile(r'<!\[CDATA\['), re.compile(r'\]\]>')),
    (6, re.compile(
        r'</?(?:address|article|aside|base|basefont|blockquote|body|caption|center|'
        r'col|colgroup|dd|details|dialog|dir|div|dl|dt|fieldset|figcaption|figure|'
        r'footer|form|frame|frameset|h1|h2|h3|h4|h5|h6|head|header|hr|html|iframe|'
        r'legend|li|link|main|menu|menuitem|nav|noframes|ol|optgroup|option|p|param|'
        r'search|section|summary|table|tbody|td|tfoot|th|thead|title|tr|track|ul)'
        r'(?:[ \t]|/?>|$)',
        re.I,
    ), None),
)


def _measure_indent(text: str, col: int) -> tuple[int, int]:
    """Return (indent_columns, index_of_first_non_ws) starting at column ``col``."""
    indent = 0
    i = 0
    n = len(text)
    while i < n:
        ch = text[i]
        if ch == ' ':
            indent += 1
            col += 1
            i += 1
        elif ch == '\t':
            step = 4 - (col % 4)
            indent += step
            col += step
            i += 1
        else:
            break
    return indent, i


def _consume_columns(text: str, col: int, count: int) -> tuple[str, int]:
    """Consume ``count`` leading whitespace columns from ``text`` starting at ``col``."""
    i = 0
    n = len(text)
    remaining = count
    while i < n and remaining > 0:
        ch = text[i]
        if ch == ' ':
            remaining -= 1
            col += 1
            i += 1
        elif ch == '\t':
            step = 4 - (col % 4)
            if step <= remaining:
                remaining -= step
                col += step
                i += 1
            else:
                leftover = step - remaining
                col += remaining
                return (' ' * leftover) + text[i + 1:], col
        else:
            break
    return text[i:], col


def _is_escaped_at(text: str, idx: int) -> bool:
    """Return True if ``text[idx]`` is preceded by an odd number of backslashes."""
    backslashes = 0
    b = idx - 1
    while b >= 0 and text[b] == '\\':
        backslashes += 1
        b -= 1
    return backslashes % 2 == 1


def _split_table_cells(line: str) -> list[str]:
    """Split a GFM table row into cells on unescaped pipe characters."""
    s = line.strip(' \t')
    if s.startswith('|'):
        s = s[1:]
    if s.endswith('|') and not _is_escaped_at(s, len(s) - 1):
        s = s[:-1]
    cells: list[str] = []
    start = 0
    for i, ch in enumerate(s):
        if ch == '|' and not _is_escaped_at(s, i):
            cells.append(s[start:i])
            start = i + 1
    cells.append(s[start:])
    return cells


def _iter_inline_blocks(text: str):
    """Yield CommonMark inline-content blocks with code and HTML blocks stripped."""
    containers: list[list] = []
    leaf: list | None = None

    def flush_leaf():
        nonlocal leaf
        if leaf is not None and leaf[0] == 'paragraph':
            yield '\n'.join(leaf[1])
        leaf = None

    for raw_line in text.replace('\r\n', '\n').replace('\r', '\n').split('\n'):
        rest = raw_line
        col = 0
        matched = 0

        # Match open container blocks (blockquotes and list items).
        for frame in containers:
            indent, non_ws = _measure_indent(rest, col)
            is_blank = non_ws == len(rest)
            if frame[0] == 'bq':
                if indent <= 3 and not is_blank and rest[non_ws] == '>':
                    rest = rest[non_ws + 1:]
                    col += indent + 1
                    if rest and rest[0] in (' ', '\t'):
                        rest, col = _consume_columns(rest, col, 1)
                    matched += 1
                else:
                    break
            else:
                req_indent = frame[2]
                if is_blank:
                    if not frame[3]:
                        break
                    rest, col = _consume_columns(rest, col, min(indent, req_indent))
                    matched += 1
                elif indent >= req_indent:
                    rest, col = _consume_columns(rest, col, req_indent)
                    matched += 1
                else:
                    break

        indent, non_ws = _measure_indent(rest, col)
        is_blank = non_ws == len(rest)

        # Continue or close active non-paragraph leaf blocks.
        if leaf is not None and leaf[0] == 'fence':
            if matched == len(containers):
                fence_char, fence_len = leaf[1], leaf[2]
                if (
                    indent <= 3
                    and not is_blank
                    and re.match(rf'{re.escape(fence_char)}{{{fence_len},}}[ \t]*$', rest[non_ws:])
                ):
                    leaf = None
                continue
            leaf = None
            containers = containers[:matched]
        elif leaf is not None and leaf[0] == 'html':
            if matched == len(containers):
                html_type, end_re = leaf[1], leaf[2]
                if html_type == 6:
                    if is_blank:
                        leaf = None
                    continue
                if end_re is not None and end_re.search(rest):
                    leaf = None
                continue
            leaf = None
            containers = containers[:matched]
        elif leaf is not None and leaf[0] == 'indented_code':
            if matched == len(containers) and (is_blank or indent >= 4):
                continue
            leaf = None
            containers = containers[:matched]

        if is_blank:
            yield from flush_leaf()
            containers = containers[:matched]
            continue

        if leaf is not None and leaf[0] == 'table' and matched < len(containers):
            leaf = None
            containers = containers[:matched]

        # Setext heading underline or GFM table delimiter row (exact container match only).
        if leaf is not None and leaf[0] == 'paragraph' and matched == len(containers) and indent <= 3:
            content = rest[non_ws:]
            if _SETEXT_UNDERLINE.match(content):
                yield from flush_leaf()
                continue
            if '|' in content and _TABLE_DELIMITER_ROW.match(content):
                header_line = leaf[1][-1]
                delim_cols = len(_split_table_cells(content))
                header_cells = _split_table_cells(header_line)
                if len(header_cells) == delim_cols and (len(leaf[1]) == 1 or '|' in header_line):
                    if len(leaf[1]) > 1:
                        yield '\n'.join(leaf[1][:-1])
                    for cell in header_cells:
                        yield cell
                    leaf = ['table']
                    continue

        # Open new containers or interrupting leaf blocks.
        consumed_line = False
        had_nonempty_block = False
        while True:
            indent, non_ws = _measure_indent(rest, col)
            if non_ws == len(rest):
                consumed_line = True
                break
            content = rest[non_ws:]
            in_paragraph = leaf is not None and leaf[0] == 'paragraph'

            if indent <= 3 and content[0] == '>':
                yield from flush_leaf()
                containers = containers[:matched]
                rest = content[1:]
                col += indent + 1
                if rest and rest[0] in (' ', '\t'):
                    rest, col = _consume_columns(rest, col, 1)
                containers.append(['bq'])
                matched = len(containers)
                continue

            if indent <= 3 and _THEMATIC_BREAK.match(content):
                yield from flush_leaf()
                containers = containers[:matched]
                consumed_line = True
                had_nonempty_block = True
                break

            if indent <= 3:
                marker_match = _BULLET_MARKER.match(content)
                is_ordered = False
                if marker_match:
                    marker_kind = marker_match.group(1)
                    marker_len = 1
                    start_num = None
                    after_ws_idx = marker_match.end()
                else:
                    marker_match = _ORDERED_MARKER.match(content)
                    if marker_match:
                        is_ordered = True
                        start_num = int(marker_match.group(1))
                        marker_kind = marker_match.group(2)
                        marker_len = len(marker_match.group(1)) + 1
                        after_ws_idx = marker_match.end()

                if marker_match:
                    after_marker = content[marker_len:]
                    is_empty_item = (after_ws_idx == len(content)) or (content[after_ws_idx:].strip(' \t') == '')
                    is_sibling_list = (
                        matched < len(containers)
                        and containers[matched][0] == 'list'
                        and containers[matched][1] == marker_kind
                    )
                    can_open_list = (
                        not in_paragraph
                        or is_sibling_list
                        or (not is_empty_item and (not is_ordered or start_num == 1))
                    )
                    if can_open_list:
                        yield from flush_leaf()
                        containers = containers[:matched]
                        after_col = col + indent + marker_len
                        if is_empty_item:
                            content_indent = indent + marker_len + 1
                            rest = ''
                            col = after_col + 1
                        else:
                            ws_cols, _ = _measure_indent(after_marker, after_col)
                            if ws_cols >= 5:
                                content_indent = indent + marker_len + 1
                                rest, col = _consume_columns(after_marker, after_col, 1)
                            else:
                                content_indent = indent + marker_len + ws_cols
                                rest = content[after_ws_idx:]
                                col = after_col + ws_cols
                        containers.append(['list', marker_kind, content_indent, not is_empty_item])
                        matched = len(containers)
                        if is_empty_item:
                            consumed_line = True
                            break
                        continue

            if indent <= 3 and _ATX_HEADING.match(content):
                yield from flush_leaf()
                containers = containers[:matched]
                yield content
                consumed_line = True
                had_nonempty_block = True
                break

            if indent <= 3:
                fence_match = _OPENING_FENCE.match(content)
                if fence_match:
                    marker, info = fence_match.groups()
                    if marker[0] != '`' or '`' not in info:
                        yield from flush_leaf()
                        containers = containers[:matched]
                        leaf = ['fence', marker[0], len(marker)]
                        consumed_line = True
                        had_nonempty_block = True
                        break

            if indent <= 3:
                html_matched = False
                for html_type, start_re, end_re in _HTML_BLOCK_OPENERS:
                    if start_re.match(content):
                        yield from flush_leaf()
                        containers = containers[:matched]
                        if end_re is None or not end_re.search(content):
                            leaf = ['html', html_type, end_re]
                        html_matched = True
                        break
                if html_matched:
                    consumed_line = True
                    had_nonempty_block = True
                    break

            if leaf is None and indent >= 4:
                containers = containers[:matched]
                leaf = ['indented_code']
                consumed_line = True
                had_nonempty_block = True
                break

            break

        if consumed_line:
            if had_nonempty_block:
                for frame in containers:
                    if frame[0] == 'list':
                        frame[3] = True
            continue

        if leaf is not None and leaf[0] == 'table':
            for cell in _split_table_cells(rest):
                yield cell
            continue

        if leaf is not None and leaf[0] == 'paragraph':
            leaf[1].append(rest)
        else:
            containers = containers[:matched]
            leaf = ['paragraph', [rest]]

        for frame in containers:
            if frame[0] == 'list':
                frame[3] = True

    yield from flush_leaf()


def _strip_inline_code_in_paragraph(text: str) -> str:
    """Replace CommonMark inline code spans in a single block with a non-whitespace token."""
    out: list[str] = []
    i = 0
    n = len(text)
    while i < n:
        ch = text[i]
        if ch == '\\' and i + 1 < n and text[i + 1] in ('`', '\\'):
            out.append(text[i:i + 2])
            i += 2
            continue
        if ch != '`':
            out.append(ch)
            i += 1
            continue
        end = i
        while end < n and text[end] == '`':
            end += 1
        ticks = end - i
        j = end
        close_end = -1
        while j < n:
            if text[j] == '`':
                k = j
                while k < n and text[k] == '`':
                    k += 1
                if k - j == ticks:
                    close_end = k
                    break
                j = k
            else:
                j += 1
        if close_end != -1:
            out.append('x')
            i = close_end
        else:
            out.append(text[i:end])
            i = end
    return ''.join(out)


def _strip_markdown_code(text: str) -> str:
    """Strip CommonMark code blocks, HTML blocks, and inline code spans per block."""
    return '\n\n'.join(
        _strip_inline_code_in_paragraph(block)
        for block in _iter_inline_blocks(text)
    )


def _skip_link_ws(text: str, idx: int) -> int:
    """Skip horizontal whitespace and at most one non-blank line break inside a link."""
    n = len(text)
    while idx < n and text[idx] in (' ', '\t'):
        idx += 1
    if idx < n and text[idx] == '\n':
        next_idx = idx + 1
        while next_idx < n and text[next_idx] in (' ', '\t'):
            next_idx += 1
        if next_idx < n and text[next_idx] != '\n':
            return next_idx
    return idx


def _consume_link_closing(text: str, idx: int, allow_title: bool) -> int:
    """Return the index after the closing ')' of a Markdown inline link, or -1."""
    n = len(text)
    m = _skip_link_ws(text, idx)
    if m < n and text[m] == ')':
        return m + 1
    if allow_title and m > idx and m < n and text[m] in ('"', "'", '('):
        open_q = text[m]
        close_q = ')' if open_q == '(' else open_q
        m += 1
        while m < n and text[m] != close_q:
            if text[m] == '\\' and m + 1 < n and text[m + 1] != '\n':
                m += 2
            elif open_q == '(' and text[m] == '(':
                return -1
            elif text[m] == '\n':
                next_idx = m + 1
                while next_idx < n and text[next_idx] in (' ', '\t'):
                    next_idx += 1
                if next_idx >= n or text[next_idx] == '\n':
                    return -1
                m = next_idx
            else:
                m += 1
        if m < n and text[m] == close_q:
            m = _skip_link_ws(text, m + 1)
            if m < n and text[m] == ')':
                return m + 1
    return -1


def _iter_link_targets(text: str):
    """Yield destinations from Markdown inline links after code stripping."""
    i = 0
    n = len(text)
    while i < n:
        pos = text.find('](', i)
        if pos == -1:
            break
        if _is_escaped_at(text, pos):
            i = pos + 2
            continue
        j = _skip_link_ws(text, pos + 2)
        if j >= n or text[j] == ')':
            i = j + 1
            continue
        if text[j] == '<':
            k = j + 1
            while k < n and text[k] not in ('<', '>', '\n'):
                if text[k] == '\\' and k + 1 < n and text[k + 1] != '\n':
                    k += 2
                else:
                    k += 1
            if k < n and text[k] == '>':
                target = text[j + 1:k].strip()
                after = _consume_link_closing(text, k + 1, allow_title=True)
                if after != -1:
                    if target:
                        yield target
                    i = after
                    continue
            i = pos + 2
            continue
        k = j
        depth = 0
        while k < n and text[k] not in (' ', '\t', '\n', '\r'):
            if text[k] == '\\' and k + 1 < n and text[k + 1] not in (' ', '\t', '\n', '\r'):
                k += 2
                continue
            if text[k] == '(':
                depth += 1
            elif text[k] == ')':
                if depth == 0:
                    break
                depth -= 1
            k += 1
        target = text[j:k]
        after = _consume_link_closing(text, k, allow_title=True) if depth == 0 else -1
        if after != -1:
            if target:
                yield target
            i = after
            continue
        i = pos + 2


def _is_nonlocal_uri(target: str) -> bool:
    """Return True for external URI schemes (excluding local file: URIs)."""
    match = _URI_SCHEME.match(target)
    return bool(match and match.group(1).lower() != 'file')


def _local_target_valid(page: Path, path_part: str, root_resolved: Path) -> bool:
    """Return True only when ``path_part`` stays inside ``root_resolved`` and exists."""
    if (
        not path_part
        or path_part.startswith(('/', '//', '\\'))
        or _WINDOWS_DRIVE_PATH.match(path_part)
        or _FILE_URI.match(path_part)
        or Path(path_part).is_absolute()
    ):
        return False
    try:
        page_dir = page.parent.resolve()
    except (OSError, RuntimeError, ValueError):
        return False
    if page_dir.is_relative_to(root_resolved):
        rel_parts = list(page_dir.relative_to(root_resolved).parts)
        for part in Path(path_part).parts:
            if part == '.':
                continue
            if part == '..':
                if not rel_parts:
                    return False
                rel_parts.pop()
            else:
                rel_parts.append(part)
    try:
        resolved = (page.parent / path_part).resolve()
        return resolved.is_relative_to(root_resolved) and resolved.exists()
    except (OSError, RuntimeError, ValueError):
        return False


def broken_local_links(pages, root=ROOT):
    root_resolved = Path(root).resolve()
    broken = []
    for page in pages:
        text = _strip_markdown_code(page.read_text(encoding='utf-8'))
        for target in _iter_link_targets(text):
            if target.startswith('#') or _is_nonlocal_uri(target):
                continue
            path_part = target.split('#', 1)[0].split('?', 1)[0]
            if not _local_target_valid(page, path_part, root_resolved):
                try:
                    shown = page.relative_to(root).as_posix()
                except ValueError:  # a page outside root: fall back to resolved path or name
                    try:
                        shown = page.resolve().relative_to(root_resolved).as_posix()
                    except ValueError:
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
    problems = role_brief_problems((ROOT / COVERAGE_BRIEF).read_text(encoding='utf-8'))
    assert not problems, f'{COVERAGE_BRIEF} roles and windows: {problems}'
    broken = broken_local_links(markdown_pages())
    assert not broken, f'Broken local links: {broken}'
    print(f'Validated {len(ids)} canonical records; no private application data loaded.')


if __name__ == '__main__':
    validate()
