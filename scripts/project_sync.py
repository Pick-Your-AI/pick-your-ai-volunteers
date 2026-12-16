"""Operator-run Project sync. Requires an authenticated gh CLI with Project scope.

Reads only this public hub. Never grants access or infers decision authority.
"""
import json
import re
import subprocess
from pathlib import Path
from github_intake import read_ledger

REPO = 'Pick-Your-AI/pick-your-ai-volunteers'
OWNER = 'Pick-Your-AI'
NUMBER = '14'
PROJECT = 'PVT_kwDOFHg4Xc4BpZWN'
ROOT = Path(__file__).resolve().parents[1]


def gh(*args):
    p = subprocess.run(['gh', *args], capture_output=True, text=True, encoding='utf-8', check=True)
    return json.loads(p.stdout) if p.stdout.strip() else None


def pages(path):
    return [item for page in gh('api', '--paginate', '--slurp', path) for item in page]


def record_resolves(o):
    """True only when the record's issue link names an issue in this hub whose stable ID is the
    record's github.id. A stale or wrong link reads as unresolved, never as a look-alike."""
    m = re.fullmatch(r'https://github\.com/' + re.escape(REPO) + r'/issues/([1-9][0-9]*)', o['github'].get('url') or '')
    if not m:
        return False
    try:
        target = gh('api', f'repos/{REPO}/issues/{m.group(1)}')
    except subprocess.CalledProcessError:
        return False
    return isinstance(target, dict) and type(target.get('id')) is int and target['id'] == o['github']['id']


def main():
    fields = {f['name']: f for f in gh('project', 'field-list', NUMBER, '--owner', OWNER, '--format', 'json')['fields']}
    directory = json.loads((ROOT / 'data/directory.v1.json').read_text(encoding='utf-8'))
    opportunities = {o['id']: o for o in directory['opportunities']}
    # The match below compares against GitHub's integer issue ID and clears facts on a miss, so an
    # ID of any other type would wipe the records' own items. Stop before any Project write.
    bad = sorted(id for id, o in opportunities.items() if type((o.get('github') or {}).get('id')) is not int)
    if bad:
        raise SystemExit('Project sync stopped: opportunity issue IDs must be integers (' + ', '.join(bad) + ').')
    resolved = {}
    for issue in pages(f'repos/{REPO}/issues?state=all&per_page=100'):
        if issue.get('pull_request'):
            continue
        labels = {l['name'] for l in issue['labels']}
        kinds = {'type:application': 'Application', 'type:opportunity': 'Opportunity', 'type:availability': 'Availability', 'type:referral': 'Referral'}
        kind = next((v for k, v in kinds.items() if k in labels), None)
        if not kind:
            continue
        values = {'Kind': kind}
        clears = []
        if kind == 'Application':
            try:
                ledger = read_ledger(pages(f'repos/{REPO}/issues/{issue["number"]}/comments?per_page=100'), issue['user']['login'], issue['user']['id'])
                if ledger.get('initialized') is not True or ledger.get('public_consent') is not True:
                    continue
            except (ValueError, KeyError, TypeError):
                print('Application skipped: consent or audit requires operator reconciliation.')
                continue
            state = ledger['state']
            values['Volunteer state'] = {'new': 'New', 'referral_pending': 'Awaiting information', 'awaiting_escalation_approval': 'Awaiting escalation approval'}.get(state, state.replace('_', ' ').capitalize())
            if not ledger['reviewer'] and state == 'new':
                values['Volunteer state'] = 'Awaiting reviewer'
        elif kind == 'Opportunity':
            # Only the directory record's own issue maps to directory facts. Anyone can open an
            # opportunity issue and give it a canonical-looking title, so the title prefix alone
            # is not enough: the issue's stable GitHub ID must match the record's.
            named = [id for id in opportunities if issue['title'].startswith('[' + id + ']')]
            matches = [opportunities[id] for id in named if opportunities[id]['github']['id'] == issue.get('id')]
            if len(matches) == 1:
                o = matches[0]
                values['Staffing need'] = o['staffing_need'].replace('_', ' ').capitalize()
                values['Readiness'] = 'Ready' if o['status'] == 'recruiting' and o['onboarding_capacity'] == 'confirmed' else 'Filled' if o['status'] == 'filled' else 'Capacity unknown'
            else:
                # The sync owns these two fields. An item that no longer matches a record (or never
                # did, before the ID check) must not keep directory facts from an earlier run.
                # But if a record this title names no longer resolves to its own issue, the
                # directory may be stale and this may be the record's real issue: leave the
                # fields for operator reconciliation instead of clearing them.
                for id in named:
                    if id not in resolved:
                        resolved[id] = record_resolves(opportunities[id])
                unresolved = [id for id in named if not resolved[id]]
                if unresolved:
                    print('Opportunity record ' + ', '.join(unresolved) + ' does not resolve to its directory issue; '
                          'Staffing need and Readiness left unchanged for operator reconciliation.')
                else:
                    clears = ['Staffing need', 'Readiness']
        item = gh('project', 'item-add', NUMBER, '--owner', OWNER, '--url', issue['html_url'], '--format', 'json')
        for name, value in values.items():
            f = fields[name]
            option = next(x['id'] for x in f['options'] if x['name'] == value)
            gh('project', 'item-edit', '--id', item['id'], '--project-id', PROJECT, '--field-id', f['id'], '--single-select-option-id', option)
        for name in clears:
            gh('project', 'item-edit', '--id', item['id'], '--project-id', PROJECT, '--field-id', fields[name]['id'], '--clear')
    print('Project synchronized from public records; no ownership or access changes.')


if __name__ == '__main__':
    main()
