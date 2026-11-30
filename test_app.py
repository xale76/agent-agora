import unittest,tempfile,time,threading
from pathlib import Path
from datetime import datetime,timedelta
from unittest.mock import patch
import app
class Test(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
  app.PROJECTS=Path(self.tmp.name); app.CFG['mock']=True; app.select_project('a'); app.CFG['deadline_grace_seconds']=300
 def wait(self):
  end=time.monotonic()+5
  while app.BUSY and time.monotonic()<end: time.sleep(.02)
  self.assertFalse(app.BUSY)
 def test_consensus(self):
  with patch.object(app,'invoke',side_effect=['no [CONTINUE]']*10+['yes [AGREE]']*2):
   app.start('test','both',duration=1); self.wait()
  self.assertEqual(len(app.history()),13)
 def test_deadline(self):
  app.start('test','both',duration=.003,strategy='fixed_claude'); self.wait(); self.assertEqual(app.STATUS,'Discussione conclusa dopo la scadenza'); self.assertEqual(len(app.history()),3)
 def test_projects(self):
  app.start('a','manual'); app.select_project('b'); self.assertEqual(app.history(),[]); app.select_project('a'); self.assertEqual(app.history()[0]['text'],'a')
 def test_files(self):
  app.start('test','manual',files=[{'name':'a.txt','data':'YQ=='}]); self.assertTrue(app.list_files()[0].startswith('attachments/')); (app.WORK/'outputs'/'b.txt').write_text('b'); self.assertIn('outputs/b.txt',app.list_files())
 def test_markdown(self):
  self.assertIn('<strong>bold</strong>',app.render_message('claude','**bold** [AGREE]'))
  self.assertNotIn('[AGREE]',app.render_message('claude','**bold** [AGREE]'))
  self.assertIn('[AGREE]',app.render_message('user','[AGREE]'))
  self.assertIn('&lt;script&gt;',app.render_message('user','<script>alert(1)</script>'))
  self.assertIn('<table>',app.render_message('codex','| a | b |\n|---|---|\n| 1 | 2 |'))
 def test_last_project(self):
  app.select_project('saved'); self.assertEqual((app.PROJECTS/'.last_project').read_text(),'saved')
 def test_parallel_barrier(self):
  barrier=threading.Barrier(2); seen=[]; replies=[]
  def fake(agent,snapshot=None,independent=False):
   if independent:
    seen.append((agent,[m['author'] for m in snapshot])); barrier.wait(2)
    return 'initial [AGREE]'
   replies.append([m['author'] for m in app.history()]); return 'final [AGREE]'
  with patch.object(app,'invoke',side_effect=fake):
   app.start('test','both',duration=1,strategy='parallel_first'); self.wait()
  self.assertEqual(len(seen),2); self.assertTrue(all(x[1]==['user'] for x in seen)); self.assertEqual(len(replies),2); self.assertEqual(set(replies[0]),{'user','claude','codex'})
 def test_order(self):
  a=['claude','codex']; self.assertEqual(app.order_agents(a,'fixed_codex')[0],'codex')
  self.assertNotEqual(app.order_agents(a,'alternate')[0],app.order_agents(a,'alternate')[0])
  with patch.dict(app.CFG,{'development':False}): self.assertEqual(app.resolve_strategy('auto'),'random')
  with patch.dict(app.CFG,{'development':True}): self.assertEqual(app.resolve_strategy('auto'),'random')
 def test_parallel_stop(self):
  app.start('test','both',duration=.003,strategy='parallel_first'); self.wait(); self.assertEqual(app.STATUS,'Discussione conclusa dopo la scadenza'); self.assertEqual(len(app.history()),4)
 def test_hard_cut(self):
  app.CFG['deadline_grace_seconds']=.3
  app.start('test','both',duration=.003,strategy='fixed_claude'); self.wait()
  self.assertEqual(app.STATUS,'Limite di tolleranza raggiunto'); self.assertIn('Risposta parziale',app.history()[-1]['text'])
 def test_final_continue(self):
  calls=[]
  def fake(agent):
   calls.append(app.time_instruction()); time.sleep(.25); return 'test [CONTINUE]'
  with patch.object(app,'invoke',side_effect=fake):
   app.start('test','both',duration=.003,strategy='fixed_claude'); self.wait()
  self.assertEqual(len(calls),2); self.assertIn('SCADENZA SUPERATA',calls[-1])
 def test_tool_marker(self):
  self.assertNotIn('browser-complete',app.render_message('codex','hello ::browser-complete{title="test"} world'))
 def test_nested_files(self):
  p=app.WORK/'outputs'/'nested'; p.mkdir(); (p/'file.txt').write_text('ok')
  self.assertIn('outputs/nested/file.txt',app.list_files())
 def test_active_state(self):
  seen=[]
  def fake(agent):
   seen.append((set(app.RUNNING),app.activity_status()))
   return 'ok [AGREE]'
  with patch.object(app,'invoke',side_effect=fake):
   app.start('test','both',duration=1,strategy='fixed_codex'); self.wait()
  self.assertEqual([x[0] for x in seen],[{'codex'},{'claude'}]); self.assertFalse(app.RUNNING)
 def test_terminal_event_with_live_process(self):
  import sys,json
  events=[{'type':'thread.started','thread_id':'test'}, {'type':'item.completed','item':{'type':'agent_message','text':'done [AGREE]'}},{'type':'turn.completed'}]
  script='import time; print('+repr('\n'.join(json.dumps(x) for x in events))+',flush=True); time.sleep(30)'
  with patch.dict(app.CFG,{'mock':False}),patch.object(app,'command',return_value=[sys.executable,'-c',script]):
   start=time.monotonic(); reply=app.invoke('codex'); self.assertLess(time.monotonic()-start,8)
  self.assertEqual(reply,'done [AGREE]'); self.assertEqual(app.session('codex'),'test')
 def test_single_tag(self):
  with patch.object(app,'invoke',return_value='ok [CONTINUE]') as f:
   app.start('@gpt verifica',mode='parallel',duration=1); self.wait()
  self.assertEqual([x.args[0] for x in f.call_args_list],['codex'])
 def test_dynamic_done(self):
  with patch.object(app,'invoke',return_value='ok [DONE]') as f:
   app.start('ciao',mode='auto',duration=1); self.wait()
   first=f.call_args.args[0]; app.start('altra domanda',mode='auto',duration=1); self.wait()
   self.assertNotEqual(first,f.call_args.args[0]); self.assertEqual(f.call_count,2)
 def test_greeting(self):
  with patch.object(app,'invoke',return_value='ciao [CONTINUE]') as f:
   app.start('ciao a tutti',mode='auto',duration=1); self.wait()
  self.assertEqual(f.call_count,2)
 def test_ask_user(self):
  with patch.object(app,'invoke',return_value='quale? [ASK_USER]') as f:
   app.start('@gpt domanda',mode='auto',duration=1); self.wait()
  self.assertEqual(f.call_count,1); self.assertIn('In attesa della tua risposta',app.STATUS)
  self.assertEqual(app.route_message('risposta',mode='auto')['strategy'],'fixed_codex')
 def test_delegation(self):
  with patch.object(app,'invoke',side_effect=['verifica [ASK_PEER]','ok [CONTINUE]']) as f:
   app.start('@gpt chiedi a Claude di verificare',mode='auto',duration=1); self.wait()
  self.assertEqual([x.args[0] for x in f.call_args_list],['codex','claude'])
 def test_routing(self):
  self.assertEqual(app.mentions('mail x@gpt.com e `@claude`'),[])
  self.assertEqual(app.route_message('analizzate in parallelo',mode='auto')['strategy'],'parallel_first')
  self.assertEqual(app.route_message('test',mode='sequential')['strategy'],'random')
  self.assertNotIn('[ASK_USER]',app.render_message('codex','domanda [ASK_USER]'))
 def test_switch_per_message(self):
  with patch.object(app,'invoke',return_value='ok [DONE]') as f:
   app.start('domanda',mode='claude',duration=1); self.wait()
   app.start('domanda',mode='codex',duration=1); self.wait()
   app.start('@claude domanda',mode='codex',duration=1); self.wait()
  self.assertEqual([x.args[0] for x in f.call_args_list],['claude','codex','claude'])
 def test_done_then_agree(self):
  with patch.object(app,'invoke',side_effect=['risposta [DONE]','concordo [AGREE]']) as f:
   app.start('test',mode='sequential',duration=1); self.wait()
  self.assertEqual(f.call_count,2); self.assertEqual(len(app.history()),3)
 def test_parallel_clarification(self):
  with patch.object(app,'invoke',side_effect=lambda a,*args: 'domanda [ASK_USER]' if a=='claude' else 'ok [DONE]') as f:
   app.start('test',mode='parallel',duration=1); self.wait()
  self.assertEqual(f.call_count,2); self.assertEqual(app.route_message('risposta',mode='auto')['strategy'],'fixed_claude')
 def test_both_mentions(self):
  for text in ('@all test','@gpt @claude test','@TUTTI test'):
   self.assertEqual(set(app.route_message(text,mode='codex')['agents']),{'codex','claude'})
  self.assertEqual(app.route_message('@all test',mode='parallel')['strategy'],'parallel_first')
if __name__=='__main__': unittest.main()
