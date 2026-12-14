import unittest
from unittest.mock import patch
import update

class ProfileTests(unittest.TestCase):
    def test_upstream_counts_and_order(self):
        def item(owner, number, kind, merged=None):
            d = {'id': number, 'repository_url': f'https://api.github.com/repos/{owner}/repo', 'number': number, 'title': 'Fix <edge> | case', 'html_url': f'https://github.com/{owner}/repo/{kind}/{number}', 'created_at': '2026-01-01T00:00:00Z', 'state': 'closed' if merged else 'open'}
            if kind == 'pull': d['pull_request'] = {'merged_at': merged}
            return d
        with patch.object(update, 'gh_search', side_effect=[[item('langfuse', 1, 'issues'),item('aj-1729', 2,'issues')],[item('openscad',3,'pull','2026-02-01T00:00:00Z'),item('omegaup',4,'pull')]]):
            result = update.github()
        self.assertEqual((result['merged'],result['issues'],result['prs']),(1,1,2))
        self.assertEqual(result['events'][0]['status'],'MERGED')
        self.assertEqual(len(result['events']), 2)
    def test_codeforces_deduplication(self):
        p={'contestId':1,'index':'A','rating':800}
        with patch.object(update.time,'sleep'), patch.object(update,'cf',side_effect=[[{'rating':1000,'maxRating':1100}],[{'newRating':1000}],[{'verdict':'OK','problem':p},{'verdict':'OK','problem':p},{'verdict':'WRONG_ANSWER','problem':{'contestId':2,'index':'A'}}]]):
            result=update.codeforces()
        self.assertEqual(result['solved'],1)
        self.assertEqual(result['difficulty']['800–1199'],1)
    def test_leetcode_missing_profile(self):
        with patch.object(update,'request',return_value={'data':{'matchedUser':None}}):
            with self.assertRaises(ValueError): update.leetcode()
    def test_markdown_escapes(self):
        self.assertEqual(update.md('<x> | [a]'),'&lt;x&gt; \\| \\[a\\]')
    def test_compact_stats(self):
        self.assertEqual(update.profile_stats({'github': {'stale': True}}), '')
        event = dict(status='PR OPEN', date='2026-01-01', repo='org/repo', number=1, title='Fix <edge>', url='https://github.com/org/repo/pull/1')
        body = update.profile_stats({
            'atcoder': {'rating': None, 'contests': 0, 'stale': True},
        })
        self.assertTrue(body.startswith('<details>'))
        activity = update.recent_contributions({'events': [event] * 5})
        self.assertEqual(activity.count('Fix &lt;edge&gt;'), 3)
        self.assertIn('repo #1 · Open · Jan 01, 2026', activity)
        self.assertNotIn('<details>', activity)
        self.assertIn('| AtCoder | — | — | 0 |', body)
        self.assertIn('Last saved results shown for AtCoder', body)

    def test_readme_markers(self):
        self.assertEqual(update.block('a\n<!-- TEST:START -->\nold\n<!-- TEST:END -->','TEST','new'),'a\n<!-- TEST:START -->\nnew\n<!-- TEST:END -->')

if __name__=='__main__': unittest.main()
