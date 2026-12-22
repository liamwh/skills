import sys, unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from render import render
class ReportTests(unittest.TestCase):
    def test_escape_and_unknown(self):
        s={'schema_version':2,'repository':{'nameWithOwner':'test/repo'},'open_prs':[{'number':1,'title':'<script>alert(1)</script>','url':'javascript:alert(1)'}]}
        a={'schema_version':2,'sections':[{'title':'Summary','findings':[{'text':'<img src=x>','confidence':'unknown','evidence':[]}]}]}
        h,m=render(s,a); self.assertIn('&lt;script&gt;',h); self.assertNotIn('href="javascript:',h); self.assertIn('Unknown — collection unavailable',h); self.assertIn('Summary',m)
    def test_invalid(self):
        with self.assertRaises(ValueError): render({'schema_version':2},{})
    def test_compare(self):
        s={'schema_version':2,'repository':{'nameWithOwner':'test/repo'},'open_prs':[{'number':2}]}; a={'schema_version':2,'sections':[]}; h,m=render(s,a,dict(s,open_prs=[{'number':1}])); self.assertIn('added [2]; no longer listed [1]',m)
