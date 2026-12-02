"""Regression tests exercising actual loopback HTTP, no provider calls."""
import json, re, threading, tempfile, unittest, urllib.request, urllib.error
from pathlib import Path
from unittest.mock import patch
import app

class HTTPTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        project_patch=patch.object(app,'PROJECTS',Path(self.tmp.name)); project_patch.start(); self.addCleanup(project_patch.stop)
        app.select_project('test')
        self.server=app.ThreadingHTTPServer(('127.0.0.1',0),app.Handler)
        self.thread=threading.Thread(target=self.server.serve_forever,daemon=True); self.thread.start()
        self.addCleanup(self.server.server_close); self.addCleanup(self.server.shutdown)
        self.base='http://127.0.0.1:'+str(self.server.server_port)
        _,page=self.get('/'); self.token=re.search(r"token='([^']+)'",page)[1]
    def get(self,path,token=None):
        req=urllib.request.Request(self.base+path,headers={} if token is None else {'X-Token':token})
        try:
            with urllib.request.urlopen(req,timeout=5) as r: return r.status,r.read().decode()
        except urllib.error.HTTPError as e:
            with e: return e.code,e.read().decode()
    def test_setup_valid(self):
        with patch('setup_cli.status',return_value={'agents':{},'ignored_env':[]}):
            code,body=self.get('/setup-status',self.token); self.assertEqual(code,200); self.assertEqual(json.loads(body)['version'],app.VERSION)
    def test_setup_stale(self):
        with patch('setup_cli.status') as status:
            for token in (None,'stale'):
                code,body=self.get('/setup-status',token); self.assertEqual(code,401); self.assertIn('Session expired',body)
            status.assert_not_called()
    def test_unknown(self):
        self.assertEqual(self.get('/not-a-route',self.token)[0],404)
        self.assertEqual(self.get('/favicon.ico')[0],204)
    def test_setup_error(self):
        with patch('setup_cli.status',side_effect=RuntimeError('test')):
            self.assertEqual(self.get('/setup-status',self.token)[0],503)
    def test_state_version(self):
        code,body=self.get('/state',self.token); self.assertEqual(code,200); self.assertEqual(json.loads(body)['version'],app.VERSION)

    def test_state_does_not_wait_for_file_scan(self):
        import time
        entered=threading.Event(); release=threading.Event()
        def slow(work):
            entered.set(); release.wait(5); return ['outputs/example.txt']
        try:
            with patch.object(app,'list_files',side_effect=slow):
                start=time.monotonic(); code,body=self.get('/state',self.token)
                self.assertEqual(code,200); self.assertLess(time.monotonic()-start,2)
                self.assertTrue(entered.wait(2))
                app.add('user','message during blocked indexing')
                code,body=self.get('/state',self.token)
                self.assertEqual(code,200); self.assertIn('message during blocked indexing',body)
        finally: release.set()
    def test_state_bounded_lock(self):
        import time
        with app.LOCK:
            start=time.monotonic(); code,body=self.get('/state',self.token)
            self.assertEqual(code,503); self.assertLess(time.monotonic()-start,2)
        self.assertEqual(self.get('/state',self.token)[0],200)
    def test_index_skips_dependencies(self):
        out=app.WORK/'outputs'; (out/'.venv').mkdir(); (out/'.venv'/'hidden.txt').write_text('x'); (out/'report.txt').write_text('ok')
        self.assertEqual(app.list_files(app.WORK),['outputs/report.txt'])
        self.assertEqual(self.get('/download?name=outputs/report.txt',self.token),(200,'ok'))
        self.assertEqual(self.get('/download?name=outputs/../chat.sqlite',self.token)[0],404)

    def test_graph_build_http(self):
        import time
        app.add('user','original')
        def post(token):
            req=urllib.request.Request(self.base+'/decision-build',data=json.dumps({'agent':'codex','project':'test'}).encode(),headers={'X-Token':token,'Content-Type':'application/json'})
            try:
                with urllib.request.urlopen(req,timeout=5) as r:return r.status
            except urllib.error.HTTPError as e:return e.code
        self.assertEqual(post('stale'),401)
        with patch.object(app,'invoke',return_value='{"nodes":[]}'):
            self.assertEqual(post(self.token),200)
            end=time.monotonic()+3
            while app.BUSY and time.monotonic()<end:time.sleep(.01)
        self.assertFalse(app.BUSY);code,body=self.get('/state',self.token);self.assertEqual(code,200);self.assertEqual(json.loads(body)['graph_job']['status'],'complete')

if __name__=='__main__': unittest.main()
