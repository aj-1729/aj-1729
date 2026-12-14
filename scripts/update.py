"""Fetch public metrics, retain last good snapshots, render local SVGs and Markdown."""
import argparse
import json
import os
import re
import time
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
CONFIG = json.loads((ROOT / 'data/config.json').read_text())

def now():
    return datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')

def request(url, payload=None, headers=None):
    h = {'User-Agent': 'radix-profile/1.0', 'Accept': 'application/json'}
    h.update(headers or {})
    if payload is not None:
        h['Content-Type'] = 'application/json'
    with urlopen(Request(url, data=None if payload is None else json.dumps(payload).encode(), headers=h), timeout=35) as r:
        return json.load(r)

def gh_search(query):
    h = {'Accept': 'application/vnd.github+json', 'X-GitHub-Api-Version': '2022-11-28'}
    token = os.getenv('PROFILE_GITHUB_TOKEN') or os.getenv('GITHUB_TOKEN')
    if token:
        h['Authorization'] = 'Bearer ' + token
    def page(n):
        return request('https://api.github.com/search/issues?' + urlencode({'q': query, 'per_page': 100, 'page': n}), headers=h)
    result = page(1)
    total = result['total_count']
    if total > 1000 or result.get('incomplete_results'):
        raise ValueError('GitHub search incomplete or exceeds 1000 results; retaining snapshot')
    items = result['items']
    for n in range(2, (total + 99)//100 + 1):
        r = page(n)
        if r.get('incomplete_results') or r['total_count'] != total:
            raise ValueError('GitHub search changed during pagination')
        items.extend(r['items'])
    if len({i['id'] for i in items}) != total:
        raise ValueError('GitHub search pagination mismatch')
    return items

def github():
    user = CONFIG['github']
    base = f'author:{user} is:public'
    issues = gh_search(base + ' is:issue')
    prs = gh_search(base + ' is:pr')
    events = []
    totals = Counter()
    for kind, records in [('issue', issues), ('pr', prs)]:
        for item in records:
            owner, repo = item['repository_url'].rstrip('/').split('/')[-2:]
            if owner.lower() == user.lower():
                continue
            if kind == 'pr':
                totals['prs'] += 1
                merged = item.get('pull_request', {}).get('merged_at')
                if merged:
                    totals['merged'] += 1
                    status, date = 'MERGED', merged
                else:
                    status, date = ('PR OPEN' if item['state'] == 'open' else 'PR CLOSED'), item['created_at']
            else:
                totals['issues'] += 1
                continue
            events.append({'repo': f'{owner}/{repo}', 'number': item['number'], 'title': item['title'], 'url': item['html_url'], 'status': status, 'date': date})
    return {'merged': totals['merged'], 'issues': totals['issues'], 'prs': totals['prs'], 'events': sorted(events, key=lambda e: e['date'], reverse=True)[:3]}

def leetcode():
    query = '''query Profile($username: String!) {
      matchedUser(username: $username) { submitStatsGlobal { acSubmissionNum { difficulty count } } }
      userContestRanking(username: $username) { rating attendedContestsCount }
      userContestRankingHistory(username: $username) { attended rating }
    }'''
    result = request('https://leetcode.com/graphql/', {'query': query, 'variables': {'username': CONFIG['leetcode']}}, {'Referer': 'https://leetcode.com/', 'Origin': 'https://leetcode.com'})
    if result.get('errors') or not result.get('data', {}).get('matchedUser'):
        raise ValueError('LeetCode query unsuccessful')
    data = result['data']
    solved = {x['difficulty']: x['count'] for x in data['matchedUser']['submitStatsGlobal']['acSubmissionNum']}
    if not all(x in solved for x in ('All', 'Easy', 'Medium', 'Hard')):
        raise ValueError('Incomplete difficulty counts')
    rank = data.get('userContestRanking') or {}
    history = [round(x['rating']) for x in data.get('userContestRankingHistory', []) if x['attended']]
    return {'solved': solved['All'], 'easy': solved['Easy'], 'medium': solved['Medium'], 'hard': solved['Hard'], 'rating': round(rank['rating']) if rank.get('rating') is not None else None, 'contests': rank.get('attendedContestsCount'), 'history': history}

def cf(method, **params):
    r = request('https://codeforces.com/api/' + method + '?' + urlencode(params))
    if r.get('status') != 'OK':
        raise ValueError('Codeforces API failed: ' + str(r.get('comment', 'unknown')))
    return r['result']

def codeforces():
    handle = CONFIG['codeforces']
    info = cf('user.info', handles=handle)[0]
    time.sleep(2.2)
    ratings = cf('user.rating', handle=handle)
    unique = {}
    start, size = 1, 1000
    while True:
        time.sleep(2.2)
        batch = cf('user.status', handle=handle, **{'from': start, 'count': size})
        for s in batch:
            if s.get('verdict') != 'OK':
                continue
            p = s['problem']
            contest = p.get('contestId')
            key = ('contest', contest, p['index']) if contest is not None else ('problemset', p.get('problemsetName'), p.get('index'), p.get('name'))
            unique[key] = p.get('rating')
        if len(batch) < size:
            break
        start += size
    rated = Counter(v for v in unique.values() if isinstance(v, int))
    return {'solved': len(unique), 'rating': info.get('rating'), 'max_rating': info.get('maxRating'), 'contests': len(ratings), 'rank': info.get('rank'), 'history': [r['newRating'] for r in ratings], 'difficulty': {'800–1199': sum(v for k,v in rated.items() if k < 1200), '1200–1599': sum(v for k,v in rated.items() if 1200 <= k < 1600), '1600+': sum(v for k,v in rated.items() if k >= 1600), 'Unrated': len(unique) - sum(rated.values())}}

def atcoder():
    history = request(f"https://atcoder.jp/users/{CONFIG['atcoder']}/history/json")
    rated = sorted((x for x in history if x['IsRated']), key=lambda x:x['EndTime'])
    return {'rating': rated[-1]['NewRating'] if rated else None, 'contests': len(rated)}

def md(s):
    # Avoid Markdown injection from upstream titles, including HTML and table delimiters.
    s = ' '.join(str(s).split())
    s = s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
    return re.sub(r'([\\`*_\[\]|!])', r'\\\1', s)

def block(readme, name, text):
    pattern = rf'<!-- {name}:START -->.*?<!-- {name}:END -->'
    result, n = re.subn(pattern, lambda _: f'<!-- {name}:START -->\n{text}\n<!-- {name}:END -->', readme, flags=re.S)
    if n != 1:
        raise ValueError(f'Missing or duplicate README marker: {name}')
    return result

def recent_contributions(gh):
    labels = {'MERGED': 'Merged', 'PR OPEN': 'Open', 'PR CLOSED': 'Closed'}
    pulls = [event for event in gh.get('events', []) if event['status'] in labels]
    if not pulls:
        return ''
    lines = []
    for event in pulls[:3]:
        date = datetime.fromisoformat(event['date'][:10]).strftime('%b %d, %Y')
        title = re.sub(r'^[a-z]+(?:\([^)]+\))?!?: ', '', event['title'])
        title = title[:1].upper() + title[1:]
        repo = event['repo'].split('/')[-1]
        lines.append(f"**[{md(title)}]({event['url']})**<br>\n"
                     f"<sub>{md(repo)} #{event['number']} · {labels[event['status']]} · {date}</sub>")
    if gh.get('stale'):
        lines.append('<sub>Showing the last saved GitHub activity.</sub>')
    return '\n' + '\n\n'.join(lines) + '\n'


def profile_stats(stats):
    sections = []
    rows = []
    stale = []
    for key, label in [('leetcode', 'LeetCode'), ('codeforces', 'Codeforces'), ('atcoder', 'AtCoder')]:
        data = stats.get(key, {})
        if 'rating' not in data:
            continue
        if data.get('stale'):
            stale.append(label)
        values = [data.get(field) for field in ('solved', 'rating', 'contests')]
        cells = ' | '.join(str(v) if v is not None else '—' for v in values)
        rows.append(f"| {label} | {cells} |")
    if rows:
        sections.append('| Platform | Solved | Rating | Contests |\n| :-- | --: | --: | --: |\n' + '\n'.join(rows))
    if not sections:
        return ''
    if stale:
        sections.append('Last saved results shown for ' + ', '.join(stale) + '.')
    return '\n\n'.join(['<details>\n<summary>Contest stats</summary>', *sections, '</details>'])


def update_readme(stats):
    path = ROOT/'README.md'
    readme = block(path.read_text(), 'ACTIVITY', recent_contributions(stats.get('github', {})))
    path.write_text(block(readme, 'STATS', profile_stats(stats)))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--render-only', action='store_true', help='Use saved snapshots; no API calls')
    args = parser.parse_args()
    path = ROOT/'data/stats.json'
    stats = json.loads(path.read_text())
    if not args.render_only:
        for name, fetch in [('github', github), ('leetcode', leetcode), ('codeforces', codeforces), ('atcoder', atcoder)]:
            try:
                stats[name] = {**fetch(), 'updated': now(), 'stale': False}
            except Exception as exc:
                print(f'::warning::{name} refresh failed: {type(exc).__name__}: {exc}')
                stats.setdefault(name,{})['stale'] = True
        path.write_text(json.dumps(stats, indent=2, ensure_ascii=False)+'\n')
    from render import render_all
    render_all(stats)
    update_readme(stats)

if __name__ == '__main__':
    main()
