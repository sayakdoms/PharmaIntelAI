import unittest
from unittest.mock import patch
import subprocess, json, os
from live_research import execute, SLOTS
from live_worker import redact

class LiveTests(unittest.TestCase):
    @patch('live_research.subprocess.run')
    def test_isolation(self, run):
        run.return_value=subprocess.CompletedProcess([],0,stdout='{"ok":true,"result":{"record":{}}}')
        with patch.dict(os.environ,{'GOOGLE_API_KEY':'owner-secret','TAVILY_API_KEY':'owner-secret','LANGSMITH_API_KEY':'trace-secret'}):
            for key in ('a'*25,'b'*25):
                execute('Pfizer Inc.','gemini-3.5-flash-lite',key,'t'*25)
                args,kwargs=run.call_args
                self.assertNotIn(key,str(args)); self.assertNotIn(key,str(kwargs['env']))
                self.assertNotIn('GOOGLE_API_KEY',kwargs['env']); self.assertNotIn('LANGSMITH_API_KEY',kwargs['env'])
                self.assertEqual(json.loads(kwargs['input'])['google'],key)
                self.assertEqual(kwargs['timeout'],180)
    @patch('live_research.subprocess.run')
    def test_invalid(self, run):
        with self.assertRaises(ValueError): execute('Pfizer','gemini-3.5-flash-lite','','')
        run.assert_not_called()
    @patch('live_research.subprocess.run',side_effect=subprocess.TimeoutExpired('worker',180))
    def test_timeout_releases_capacity(self, run):
        with self.assertRaises(subprocess.TimeoutExpired): execute('Pfizer','gemini-3.5-flash-lite','a'*25,'b'*25)
        self.assertTrue(SLOTS.acquire(False)); self.assertTrue(SLOTS.acquire(False))
        SLOTS.release(); SLOTS.release()
    @patch('live_research.subprocess.run')
    def test_provider_key_format(self, run):
        run.return_value=subprocess.CompletedProcess([],0,stdout='{"ok":true,"result":{}}')
        execute('Pfizer','gemini-3.5-flash-lite','key.with+symbols','tavily-key')
        with self.assertRaises(ValueError): execute('Pfizer','gemini-3.5-flash-lite','key with space','tavily-key')
        self.assertEqual(run.call_count,1)
    def test_redaction(self):
        self.assertEqual(redact({'x':['secret']},['secret']),{'x':['[REDACTED]']})
if __name__=='__main__': unittest.main()
