import unittest,tempfile,time
from pathlib import Path
from unittest.mock import patch
import app

class RecoveryTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
  app.PROJECTS=Path(self.tmp.name);app.select_project('recovery');app.CFG['mock']=True
 def wait(self):
  end=time.monotonic()+5
  while app.BUSY and time.monotonic()<end:time.sleep(.02)
  self.assertFalse(app.BUSY)
 def test_followup(self):
  app.add('codex','**Comando B**: esegui ```powershell\n echo 1\n```')
  for msg in ['finito','fatto','dammi comando C','prosegui']:
   self.assertEqual(app.route_message(msg,'auto')['agents'],['codex'])
  self.assertEqual(app.route_message('@claude finito','auto')['agents'],['claude'])
  self.assertEqual(len(app.route_message('finito','parallel')['agents']),2)
 def test_idle_only(self):
  app.RUNNING.add('codex');app.LAST_EVENT['codex']=time.monotonic()-301
  try:
   self.assertEqual(app.activity_details()['codex']['level'],'check')
  finally:app.RUNNING.clear();app.LAST_EVENT.clear()
 def test_failure_and_recovery(self):
  def fail(agent):
   app.DRAFTS[agent]='partial answer';raise RuntimeError('simulated failure')
  with patch.object(app,'invoke',side_effect=fail):
   app.start('@gpt command',mode='auto',duration=1);self.wait()
  cp=app.recovery_state();self.assertEqual(cp['status'],'failed');self.assertEqual(cp['agent'],'codex')
  self.assertTrue(any('partial answer' in m['text'] for m in app.history()))
  with patch.object(app,'invoke',return_value='checked [DONE]') as inv:
   app.recover_turn('claude','recovery',cp['user_id'],1);self.wait()
   self.assertEqual(inv.call_args.args[0],'claude');self.assertTrue(inv.call_args.args[2])
  self.assertEqual(app.recovery_state()['status'],'complete')
  with self.assertRaises(ValueError):app.recover_turn('claude','recovery',cp['user_id'])
 def test_restart_checkpoint(self):
  app.add('user','test');app.save_checkpoint(status='running',agent='codex',user_id=app.history()[-1]['id']);app.select_project('other');self.assertIsNone(app.recovery_state());app.select_project('recovery');self.assertEqual(app.recovery_state()['status'],'interrupted')
