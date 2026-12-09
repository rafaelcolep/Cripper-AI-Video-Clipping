import unittest
from unittest.mock import Mock, patch
from types import SimpleNamespace
from caption_refine import refine_clip


class CaptionRefineTest(unittest.TestCase):
    def setUp(self):
        self.original = [{
            'start': 0,
            'end': 1,
            'text': 'nere',
            'words': [{
                'word': 'nere',
                'start': 0,
                'end': 1
            }]
        }]

    def test_refinement(self):
        word = SimpleNamespace(
            word='nele',
            start=0,
            end=1,
            probability=0.85
        )
        segment = SimpleNamespace(words=[word])
        engine = Mock()
        engine.device = 'cuda'
        engine.read_block.return_value = ([segment], Mock())

        with patch('caption_refine.Transcriber', return_value=engine):
            refined, report = refine_clip(
                'clip.mp4', self.original, 1, 'pt', 'cuda', 4
            )

        self.assertEqual(refined[0]['words'][0]['word'], 'nele')
        self.assertEqual(refined[0]['words'][0]['probability'], 0.85)
        self.assertEqual(self.original[0]['words'][0]['word'], 'nere')
        self.assertEqual(report['status'], 'refined')
        engine.close.assert_called_once()

    def test_empty_refinement(self):
        engine = Mock()
        engine.read_block.return_value = ([], Mock())

        with patch('caption_refine.Transcriber', return_value=engine):
            refined, report = refine_clip(
                'clip.mp4', self.original, 1, 'pt', 'cuda', 4
            )

        self.assertEqual(refined, self.original)
        self.assertEqual(report['status'], 'fallback')
        engine.close.assert_called_once()

    def test_cuda_failure(self):
        with patch(
            'caption_refine.Transcriber',
            side_effect=RuntimeError('CUDA failed')
        ):
            refined, report = refine_clip(
                'clip.mp4', self.original, 1, 'pt', 'cuda', 4
            )

        self.assertEqual(refined, self.original)
        self.assertEqual(report['status'], 'fallback')
