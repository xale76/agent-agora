import json, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
import app, decision_graph, guard_tools

def reply(nodes):
    return 'Discussione.\n```decision-graph\n'+json.dumps({'nodes':nodes})+'\n```\n[DONE]'

class GraphTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        patcher=patch.object(app,'PROJECTS',Path(self.tmp.name));patcher.start();self.addCleanup(patcher.stop)
        app.select_project('graph')
    def test_graph_provenance(self):
        app.add('claude',reply([{'key':'h','kind':'HYPOTHESIS','title':'H','detail':'Detail'},{'key':'d','kind':'DECISION','title':'D','links':[{'to':'h','relation':'derived_from'}]}]))
        g=app.graph_state(); self.assertEqual(len(g['nodes']),2);self.assertEqual(len(g['edges']),1)
        self.assertEqual(g['nodes'][0]['message_id'],app.history()[0]['id']);self.assertEqual(g['nodes'][1]['status'],'proposed')
        self.assertNotIn('decision-graph',app.display_history()[0]['html']);self.assertNotIn('[DONE]',app.display_history()[0]['html'])
        self.assertEqual(len(json.loads(app.graph_memory())['edges']),1)
    def test_cross_turn_and_review(self):
        app.add('claude',reply([{'key':'h','kind':'HYPOTHESIS','title':'H'}])); h=app.graph_state()['nodes'][0]['id']
        app.add('codex',reply([{'key':'d','kind':'DECISION','title':'D','status':'approved','links':[{'to':h,'relation':'derived_from'}]}]))
        d=app.graph_state()['nodes'][-1];self.assertEqual(d['status'],'proposed')
        with app.db() as c: decision_graph.review(c,d['id'],'approved')
        app.select_project('other');self.assertEqual(app.graph_state()['nodes'],[]);app.select_project('graph')
        self.assertEqual(app.graph_state()['nodes'][-1]['status'],'approved');self.assertEqual(len(app.graph_state()['reviews']),1)
    def test_invalid_and_user_content(self):
        nodes=[{'key':'e','kind':'EVIDENCE','title':'No source'},{'key':'x','kind':{},'title':'Invalid'},{'key':'a','kind':'CLAIM','title':'A','links':[{'to':999,'relation':'supports'}]}]
        app.add('user',reply(nodes));self.assertEqual(app.graph_state()['nodes'],[])
        app.add('codex',reply(nodes));self.assertEqual(len(app.graph_state()['nodes']),1);self.assertEqual(app.graph_state()['edges'],[])
        app.add('codex','```decision-graph\ninvalid\n```\n[DONE]');self.assertEqual(len(app.graph_state()['nodes']),1)
    def test_review_nondecision(self):
        app.add('claude',reply([{'key':'h','kind':'CLAIM','title':'H'}]));
        with app.db() as c:
            with self.assertRaises(ValueError):decision_graph.review(c,app.graph_state()['nodes'][0]['id'],'approved')
    def test_output_scope(self):
        o=app.agent_cwd(); self.assertEqual(o,app.WORK/'outputs')
        def permitted(tool,path,write=True):return guard_tools.decision({'tool_name':tool,'tool_input':{'file_path':str(path)}},o,write,False)
        self.assertTrue(permitted('Write',o/'result.md'));self.assertFalse(permitted('Write',o/'../chat.sqlite'));self.assertFalse(permitted('Write',app.ROOT/'app.py'));self.assertFalse(permitted('Write',o/'result.md',False));self.assertTrue(permitted('Read',o.parent/'attachments'/'test.pdf'));self.assertFalse(permitted('Read',app.ROOT/'app.py'));self.assertFalse(permitted('Bash',o))
    def test_symlink_escape(self):
        o=app.agent_cwd();outside=Path(self.tmp.name)/'outside';outside.mkdir();p=o/'alias'
        try:p.symlink_to(outside,target_is_directory=True)
        except OSError:self.skipTest('Symlink unavailable')
        self.assertFalse(guard_tools.decision({'tool_name':'Write','tool_input':{'file_path':str(p/'bad')}},o,True,False))
    def test_session_migration_once(self):
        app.session('codex','old');app.add('user','keep')
        with app.db() as c:c.execute("DELETE FROM app_meta WHERE key='agent_cwd_v08'")
        app.init();self.assertIsNone(app.session('codex'));self.assertEqual(app.history()[0]['text'],'keep')
        app.session('codex','new');app.init();self.assertEqual(app.session('codex'),'new')
