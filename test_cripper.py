import unittest
import shutil
import subprocess
import tempfile
from pathlib import Path
from unittest.mock import patch
from cripper import write_subtitles, candidates, render
from storage import clips
from smartedit import rank_local

class Tests(unittest.TestCase):
    @unittest.skipUnless(shutil.which('ffmpeg') and shutil.which('ffprobe'), 'FFmpeg ausente')
    def test_manual_framing(self):
        with tempfile.TemporaryDirectory() as d:
            folder = Path(d)
            source = folder / 'source.mp4'
            subprocess.run(['ffmpeg','-v','error','-y','-f','lavfi','-i','color=red:s=640x360:r=30:d=0.3','-vf','drawbox=x=320:y=0:w=320:h=360:color=blue:t=fill','-c:v','libx264','-threads','1',str(source)],check=True)
            for mode, samples in [('left',[(640,0)]),('right',[(640,2)]),('split',[(320,0),(960,2)])]:
                with self.subTest(mode=mode):
                    output = folder / (mode+'.mp4')
                    render(source,output,[],{'start':0,'end':.3},mode,720,1,30,'clean','cpu')
                    size = subprocess.check_output(['ffprobe','-v','error','-select_streams','v:0','-show_entries','stream=width,height','-of','csv=p=0',str(output)],text=True).strip()
                    self.assertEqual(size,'720,1280')
                    for y, channel in samples:
                        pixel = subprocess.check_output(['ffmpeg','-v','error','-i',str(output),'-vf',f'crop=2:2:360:{y}','-frames:v','1','-pix_fmt','rgb24','-f','rawvideo','-threads','1','pipe:1'])
                        self.assertGreater(pixel[channel],180)
                        self.assertLess(pixel[2-channel],70)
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
