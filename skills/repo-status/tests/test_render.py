import json, sys, tempfile, unittest, warnings
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from render import render
MARKER='__REPO_STATUS_DATA__'
def payload(h):
    start=h.index('>',h.index('id="report-data"'))+1
    return json.loads(h[start:h.index('</script>',start)])
S={'schema_version':2,'repository':{'nameWithOwner':'test/repo'},'open_prs':[{'number':1,'title':'<script>alert(1)</script>','url':'javascript:alert(1)'}]}
A={'schema_version':2,'sections':[{'title':'Summary','findings':[{'text':'<img src=x>','confidence':'unknown','evidence':['</script>&']}]}]}
class ReportTests(unittest.TestCase):
    def test_dashboard_embeds_escaped_data(self):
        h,m=render(S,A); self.assertNotIn(MARKER,h); self.assertNotIn('<script>alert(1)</script>',h); self.assertNotIn('</script>&',h)
        self.assertEqual(payload(h),{'snapshot':S,'analysis':A,'previous':None}); self.assertIn('Summary',m)
    def test_dashboard_rejects_bad_marker(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'index.html'
            for text in (MARKER+MARKER,'<html></html>'):
                p.write_text(text)
                with self.assertRaises(ValueError): render(S,A,template=p)
    def test_fallback_without_template(self):
        with warnings.catch_warnings(record=True) as seen:
            warnings.simplefilter('always'); h,m=render(S,A,template=Path('/nonexistent/index.html'))
        self.assertTrue(any('v2 fallback' in str(w.message) for w in seen))
        self.assertIn('&lt;script&gt;',h); self.assertNotIn('href="javascript:',h); self.assertIn('Unknown — collection unavailable',h); self.assertIn('Summary',m)
    def test_invalid(self):
        with self.assertRaises(ValueError): render({'schema_version':2},{})
    def test_compare(self):
        s={'schema_version':2,'repository':{'nameWithOwner':'test/repo'},'open_prs':[{'number':2}]}; a={'schema_version':2,'sections':[]}; h,m=render(s,a,dict(s,open_prs=[{'number':1}])); self.assertIn('added [2]; no longer listed [1]',m)
