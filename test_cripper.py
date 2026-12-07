import unittest
import tempfile
from pathlib import Path
from unittest.mock import patch
from cripper import write_subtitles, candidates
from storage import clips
from smartedit import rank_local

class Tests(unittest.TestCase):
    def test_highlight(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'test.ass'
            seg=[{'words':[{'word':'Oi','start':0,'end':.5},{'word':'mundo','start':.5,'end':1}]}]
            write_subtitles(p,seg,0,1)
            t=p.read_text()
            self.assertIn(r'{\c&H00DFFF&}OI',t)
            self.assertIn(r'{\c&H00DFFF&}MUNDO',t)
            self.assertEqual(t.count('Dialogue:'),2)
    def test_storage(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); run=root/'source'/'20261207_172251_375188';run.mkdir(parents=True)
            p=run/'clip_01.mp4';p.touch(); (run/'other.mp4').touch(); (root/'source'/'cache.json').touch()
            self.assertEqual(clips(root),[p])
    def test_selection_nonoverlap(self):
        s=[{'start':i,'end':i+5,'text':'Uma historia incrivel.'} for i in range(0,160,5)]
        opts=candidates(s,4,25)
        self.assertEqual(len(opts),4)
        for i,a in enumerate(opts):
            for b in opts[i+1:]: self.assertTrue(a['end']<=b['start'] or b['end']<=a['start'])
    def test_ranking_fallback(self):
        s=[{'start':i,'end':i+5,'text':'Uma historia incrivel.'} for i in range(0,80,5)]
        with patch('smartedit.rank_local',side_effect=OSError('offline')):
            self.assertEqual(candidates(s,2,25,rank_model='test'),candidates(s,2,25))

if __name__=='__main__': unittest.main()
