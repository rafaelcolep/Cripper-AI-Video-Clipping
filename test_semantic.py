import json
import tempfile
import unittest
from unittest.mock import patch
from semantic import select, validated
from api import ClipRequest, command

class SemanticTests(unittest.TestCase):
    def setUp(self):
        self.options = [{'start':i*35,'end':i*35+35,'text':f'Trecho {i}','score':3} for i in range(4)]
    def fake(self, payload):
        if not payload.get('prompt'):
            return {}
        rows = json.loads(payload['prompt'])['trechos']
        return {'response':json.dumps({'results':[{'id':x['id'],'score':[10,85,66,20][x['id']], 'title':'Título','reason':'Motivo'} for x in rows]}),'done_reason':'stop'}
    def test_rank_and_cache(self):
        with tempfile.TemporaryDirectory() as d:
            with patch('semantic.generate',side_effect=self.fake) as mock:
                result=select(self.options,3,'auto',d)
                self.assertEqual([c['ai_score'] for c in result],[85,66])
                self.assertEqual([c['start'] for c in result],[35,70])
                self.assertEqual(mock.call_count,3)
            with patch('semantic.generate',side_effect=AssertionError('cache should work')):
                self.assertEqual(select(self.options,3,'auto',d),result)
    def test_invalid(self):
        for score in [101, True, '85']:
            with self.assertRaises(ValueError):
                validated({'results':[{'id':0,'score':score,'title':'x','reason':'x'}]}, {0})
        with self.assertRaises(ValueError):
            validated({'results':[]},{0})
    def test_failure_no_fallback(self):
        with tempfile.TemporaryDirectory() as d, patch('semantic.generate',side_effect=OSError('offline')):
            with self.assertRaises(RuntimeError):
                select(self.options,1,'auto',d)
    def test_command(self):
        cmd=command(ClipRequest(url='https://youtu.be/example', selection='smart',category='humor'))
        self.assertEqual(cmd[cmd.index('--selection')+1],'smart')
        self.assertEqual(cmd[cmd.index('--category')+1],'humor')
    def test_none_accepted(self):
        with tempfile.TemporaryDirectory() as d, patch('semantic.generate',side_effect=self.fake):
            self.assertEqual(select(self.options[:1],1,'auto',d),[])

if __name__=='__main__': unittest.main()
