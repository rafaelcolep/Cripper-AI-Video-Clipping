import os
import sysconfig
from pathlib import Path

DLL_HANDLES = []


def prepare_cuda():
    if os.name == 'nt':
        root = Path(sysconfig.get_path('platlib')) / 'nvidia'
        dirs = [root / name / 'bin' for name in ('cublas', 'cudnn')]
        for directory in dirs:
            if directory.is_dir():
                path = str(directory)
                DLL_HANDLES.append(os.add_dll_directory(path))
                os.environ['PATH'] = path + os.pathsep + os.environ['PATH']

    import ctranslate2
    if ctranslate2.get_cuda_device_count() < 1:
        raise RuntimeError('GPU CUDA nao encontrada.')

    if 'int8_float32' not in ctranslate2.get_supported_compute_types('cuda'):
        raise RuntimeError('GPU sem suporte ao INT8 Float32.')


def cache_tag(model, beam, device):
    if beam == 1 and device == 'cpu':
        return model
    return f'{model}_b{beam}_{device}'


def load_whisper(name, device, threads):
    from faster_whisper import WhisperModel

    if device == 'cuda':
        prepare_cuda()

    return WhisperModel(
        name,
        device=device,
        compute_type='int8_float32' if device == 'cuda' else 'int8',
        cpu_threads=threads,
        num_workers=1
    )


class Transcriber:
    def __init__(self, name, device, threads, beam):
        self.name = name
        self.requested = device
        self.device = 'cpu' if device == 'cpu' else 'cuda'
        self.threads = threads
        self.beam = beam
        self.model = None

        try:
            self.load()
            return
        except (RuntimeError, OSError, ImportError) as exc:
            if device != 'auto':
                raise
            print(f'CUDA indisponivel: {exc}', flush=True)

        self.fallback()

    def load(self):
        print(
            f'Carregando Whisper {self.name} | '
            f'{self.device.upper()} | Beam {self.beam}',
            flush=True
        )
        self.model = load_whisper(
            self.name, self.device, self.threads
        )

    def fallback(self):
        self.model = None
        self.device = 'cpu'
        print('Continuando na CPU com a mesma qualidade.', flush=True)
        self.load()

    def read_block(self, audio, language, progress):
        def run():
            result, info = self.model.transcribe(
                str(audio),
                language=language,
                word_timestamps=True,
                vad_filter=True,
                beam_size=self.beam
            )
            block = []
            for segment in result:
                block.append(segment)
                progress(segment)
            return block, info

        try:
            return run()
        except (RuntimeError, OSError, ImportError) as exc:
            if self.requested != 'auto' or self.device != 'cuda':
                raise
            print(f'Falha CUDA no bloco: {exc}', flush=True)

        self.fallback()
        return run()

    def close(self):
        self.model = None
