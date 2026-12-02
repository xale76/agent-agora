import unittest, subprocess, os
from unittest.mock import patch
import setup_cli
class SetupTests(unittest.TestCase):
    def test_missing(self):
        with patch('setup_cli.shutil.which',return_value=None):
            self.assertFalse(setup_cli.inspect('codex',{})['installed'])
    def test_claude(self):
        with patch('setup_cli.shutil.which',return_value='/cli'), patch('setup_cli.run',side_effect=[subprocess.CompletedProcess([],0,'2.1',''),subprocess.CompletedProcess([],0,'{"loggedIn":true,"authMethod":"claude.ai","subscriptionType":"team","email":"private@example.com"}','')]):
            d=setup_cli.inspect('claude',{}); self.assertEqual(d['auth'],'subscription'); self.assertEqual(d['plan'],'team'); self.assertNotIn('private',str(d))
    def test_codex(self):
        with patch('setup_cli.shutil.which',return_value='/cli'), patch('setup_cli.run',side_effect=[subprocess.CompletedProcess([],0,'0.172',''),subprocess.CompletedProcess([],0,'Logged in using ChatGPT','')]):
            self.assertEqual(setup_cli.inspect('codex',{})['auth'],'subscription')
    def test_env(self):
        with patch.dict(os.environ,{'OPENAI_API_KEY':'secret','ANTHROPIC_API_KEY':'secret'}):
            self.assertNotIn('OPENAI_API_KEY',setup_cli.clean_env()); self.assertNotIn('ANTHROPIC_API_KEY',setup_cli.clean_env())
