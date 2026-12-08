import unittest
from unittest.mock import Mock, patch
from speech_engine import Transcriber, cache_tag


class SpeechEngineTest(unittest.TestCase):
    def test_cache_separation(self):
        self.assertEqual(cache_tag('base', 1, 'cpu'), 'base')
        self.assertNotEqual(
            cache_tag('small', 1, 'cuda'),
            cache_tag('small', 5, 'cuda')
        )

    def test_auto_load_fallback(self):
        cpu = Mock()
        with patch(
            'speech_engine.load_whisper',
            side_effect=[RuntimeError('CUDA unavailable'), cpu]
        ):
            engine = Transcriber('small', 'auto', 4, 1)
            self.assertEqual(engine.device, 'cpu')
            self.assertIs(engine.model, cpu)

    def test_auto_block_fallback(self):
        gpu, cpu = Mock(), Mock()

        def broken():
            yield 'incomplete'
            raise RuntimeError('CUDA failed')

        gpu.transcribe.return_value = (broken(), Mock())
        cpu.transcribe.return_value = (iter(['complete']), Mock())

        with patch(
            'speech_engine.load_whisper',
            side_effect=[gpu, cpu]
        ):
            engine = Transcriber('small', 'auto', 4, 1)
            block, info = engine.read_block('audio.wav', 'pt', Mock())
            self.assertEqual(block, ['complete'])
            self.assertEqual(engine.device, 'cpu')

    def test_explicit_cuda_failure(self):
        with patch(
            'speech_engine.load_whisper',
            side_effect=RuntimeError('CUDA unavailable')
        ):
            with self.assertRaises(RuntimeError):
                Transcriber('small', 'cuda', 4, 1)
