import json,tempfile,time,unittest,sys
from pathlib import Path
from unittest.mock import patch
import app,decision_graph

class BackfillTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup)
        p=patch.object(app,'PROJECTS',Path(tmp.name));p.start();self.addCleanup(p.stop)
        app.select_project('legacy');app.STOP.clear()
    def wait(self):
        end=time.monotonic()+5
        while app.BUSY and time.monotonic()<end:time.sleep(.01)
        self.assertFalse(app.BUSY)
    def node(self,mid,quote,title='Decisione A',kind='DECISION',key='n'):
        return {'key':key,'kind':kind,'title':title,'detail':'descrizione','source':'','message_id':mid,'quote':quote,'links':[]}
    def test_inline_ask(self):
        msg='Proposta.\n\n[ASK_USER] Vuoi procedere?'
        self.assertEqual(app.reply_action(msg),'ASK_USER')
        self.assertNotIn('[ASK_USER]',app.render_message('codex',msg))
        self.assertIn('Vuoi procedere?',app.render_message('codex',msg))
        self.assertIn('[ASK_USER]',app.render_message('user',msg))
    def test_full_history_incremental_rescan(self):
        app.add('user','decisione iniziale')
        for i in range(45):app.add('claude','testo '+str(i))
        app.session('codex','chat-sid')
        first=app.history()[0]['id']; node=self.node(first,'decisione iniziale'); raw=json.dumps({'nodes':[node]})
        with patch.object(app,'invoke',return_value=raw) as fn:
            app.start_graph();self.wait();self.assertIn('decisione iniziale',fn.call_args.kwargs['extraction_prompt'])
        self.assertEqual(app.graph_job_state()['status'],'complete');g=app.graph_state();self.assertEqual(g['nodes'][0]['message_id'],first);self.assertEqual(g['nodes'][0]['author'],'user');self.assertEqual(app.session('codex'),'chat-sid')
        with app.db() as c:decision_graph.review(c,g['nodes'][0]['id'],'approved')
        app.add('codex','nuova decisione');mid=app.history()[-1]['id']
        with patch.object(app,'invoke',return_value=json.dumps({'nodes':[self.node(mid,'nuova decisione','B')]})) as fn:
            app.start_graph();self.wait();self.assertIn('nuova decisione',fn.call_args.kwargs['extraction_prompt']);self.assertNotIn('testo 44',fn.call_args.kwargs['extraction_prompt'])
        self.assertEqual(app.graph_cursor(),mid);self.assertEqual(len(app.graph_state()['nodes']),2)
        with patch.object(app,'invoke',return_value=raw):app.start_graph(rescan=True);self.wait()
        g=app.graph_state();self.assertEqual(len(g['nodes']),2);self.assertEqual(g['nodes'][0]['status'],'approved');self.assertEqual(len(g['reviews']),1)
    def test_bad_provenance_no_cursor_advance(self):
        app.add('user','originale');mid=app.history()[0]['id']
        with patch.object(app,'invoke',return_value=json.dumps({'nodes':[self.node(mid,'inventata')]})):app.start_graph();self.wait()
        self.assertEqual(app.graph_job_state()['status'],'error');self.assertEqual(app.graph_cursor(),0);self.assertEqual(app.graph_state()['nodes'],[])
    def test_explicit_chat_command(self):
        app.add('user','originale')
        with patch.object(app,'invoke',return_value='{"nodes":[]}') as fn:
            app.start('@claude genera il decision graph',mode='auto');self.wait();self.assertEqual(fn.call_args.args[0],'claude');self.assertTrue(fn.call_args.kwargs['independent'])
        self.assertEqual(len(app.history()),1)
    def test_split_large_message(self):
        original='abcdef'*9000
        batches=decision_graph.batches([{'id':9,'author':'user','text':original}]);self.assertGreater(len(batches),1)
        self.assertEqual(''.join(m['text'] for b in batches for m in b),original)
    def test_new_session_commands(self):
        app.session('codex','old-c');app.session('claude','old-a')
        with patch.dict(app.CFG,{'development':True,'web':True}):
            c=app.command('codex','',True,extraction=True);a=app.command('claude','',True,extraction=True)
        self.assertNotIn('old-c',c);self.assertNotIn('old-a',a);self.assertIn('read-only',c);self.assertIn('web_search=disabled',c);self.assertIn('plan',a)
    def test_cli_extraction_session_separation(self):
        app.add('user','decisione A');mid=app.history()[0]['id'];app.session('codex','chat-sid')
        raw=json.dumps({'nodes':[self.node(mid,'decisione A')]})
        events=[{'type':'thread.started','thread_id':'extract-sid'},{'type':'item.completed','item':{'type':'agent_message','text':raw}},{'type':'turn.completed'}]
        script='import sys,json; sys.stdin.read(); '+ ';'.join('print('+repr(json.dumps(e))+',flush=True)' for e in events)
        with patch.dict(app.CFG,{'mock':False}),patch.object(app,'command',return_value=[sys.executable,'-c',script]):
            app.start_graph();self.wait()
        self.assertEqual(app.graph_job_state()['status'],'complete');self.assertEqual(app.session('codex'),'chat-sid');self.assertEqual(len(app.graph_state()['nodes']),1)
    def test_project_isolation(self):
        app.add('user','originale')
        with patch.object(app,'invoke',return_value='{"nodes":[]}'):app.start_graph();self.wait()
        self.assertGreater(app.graph_cursor(),0);app.select_project('second');self.assertEqual(app.graph_cursor(),0);self.assertIsNone(app.graph_job_state())
    def test_stop(self):
        app.add('user','originale')
        def fake(*a,**kw):
            app.STOP.wait(2);raise InterruptedError()
        with patch.object(app,'invoke',side_effect=fake):app.start_graph();app.STOP.set();self.wait()
        self.assertEqual(app.graph_job_state()['status'],'stopped');self.assertEqual(app.graph_cursor(),0)
        app.STOP.clear()
if __name__=='__main__':unittest.main()
