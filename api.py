"""API local do Cripper v0.6. Executar com um unico worker."""
import os
import re
import shutil
import subprocess
import sys
import threading
import uuid
from collections import deque
from datetime import datetime, timezone
from pathlib import Path
from typing import Literal
from urllib.parse import urlsplit

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

ROOT = Path(__file__).resolve().parent
APP_VERSION = '0.9.0'
app = FastAPI(title='Cripper API', version=APP_VERSION)
lock = threading.Lock()
jobs = {}
active = None
PROFILES = {'eco': (720, 2, 'tiny'), 'balanced': (1080, 4, 'base')}
ALLOWED_HOSTS = {'youtube.com', 'www.youtube.com', 'm.youtube.com', 'youtu.be', 'twitch.tv', 'www.twitch.tv', 'clips.twitch.tv', 'kick.com', 'www.kick.com'}


@app.middleware('http')
async def local_only(request: Request, call_next):
    if request.url.hostname not in {'127.0.0.1', 'localhost'}:
        return JSONResponse({'detail': 'Acesso apenas local.'}, status_code=403)
    origin = request.headers.get('origin')
    if origin and origin not in {'http://127.0.0.1:8000', 'http://localhost:8000'}:
        return JSONResponse({'detail': 'Origem nao autorizada.'}, status_code=403)
    if request.method == 'POST' and request.headers.get('content-type', '').split(';')[0].strip().lower() != 'application/json':
        return JSONResponse({'detail': 'Use application/json.'}, status_code=415)
    return await call_next(request)


class ClipRequest(BaseModel):
    url: str = Field(min_length=8, max_length=2048)
    clips: int = Field(default=1, ge=1, le=10)
    seconds: Literal[25, 35, 65] = 35
    profile: Literal['eco', 'balanced'] = 'balanced'
    transcription_device: Literal['auto', 'cpu', 'cuda'] = 'cpu'
    transcription_quality: Literal['profile', 'fast', 'balanced', 'quality'] = 'profile'
    refine_captions: bool = False
    framing: Literal['crop', 'fit', 'track', 'left', 'right', 'split'] = 'crop'
    captions: Literal['viral', 'clean'] = 'viral'
    encoder: Literal['auto', 'cpu'] = 'auto'
    selection: Literal['quick', 'smart'] = 'quick'
    category: Literal['auto','humor','stories','opinions','curiosity','education','emotion'] = 'auto'
    min_score: Literal[0, 50, 65, 80] = 65
    authorized: bool = False


def now():
    return datetime.now(timezone.utc).isoformat()


def validate_url(url):
    try:
        p = urlsplit(url)
        return p.scheme == 'https' and p.hostname in ALLOWED_HOSTS and not p.username and not p.password and p.port in (None, 443) and bool(p.path.strip('/')) and not any(c.isspace() for c in url)
    except ValueError:
        return False


def command(data):
    quality, threads, model = PROFILES[data.profile]
    model, beam = {
        'profile': (model, 1),
        'fast': ('base', 1),
        'balanced': ('small', 1),
        'quality': ('small', 5)
    }[data.transcription_quality]
    return [sys.executable, '-X', 'faulthandler', '-u', str(ROOT / 'longmode.py'), data.url,
            '--mode', 'audio', '--quality', str(quality), '--resolution', str(quality),
            '--threads', str(threads), '--model', model, '--fps', '30',
            '--beam-size', str(beam),
            '--transcription-device', data.transcription_device,
            '--clips', str(data.clips), '--seconds', str(data.seconds),
            '--framing', data.framing, '--captions', data.captions, '--encoder', data.encoder,
            '--selection', data.selection, '--category', data.category, '--min-score', str(data.min_score)] + (['--refine-captions'] if data.refine_captions else [])


def run_job(job_id, data):
    global active
    status, code = 'failed', None
    try:
        env = dict(os.environ, PYTHONUTF8='1', PYTHONIOENCODING='utf-8')
        with subprocess.Popen(command(data), cwd=ROOT, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                              stderr=subprocess.STDOUT, text=True, encoding='utf-8', errors='replace', env=env) as proc:
            # A autorizacao explicita no POST tambem confirma a renderizacao dos trechos.
            try:
                proc.stdin.write('s\n')
                proc.stdin.close()
            except BrokenPipeError:
                pass
            for line in proc.stdout:
                line = line.strip()
                if not line:
                    continue
                with lock:
                    job = jobs[job_id]
                    job['logs'].append(line[-2000:])
                    if line.startswith('Clipes em:'):
                        job['rendered'] = True
                    if 'Transcricao em cache reutilizada' in line:
                        job['transcript_progress'] = 100.0
                    match = re.search(r'(?:Progresso aproximado|Bloco salvo):\s*([\d.]+)%', line)
                    if match:
                        job['transcript_progress'] = max(job['transcript_progress'] or 0, min(100, float(match.group(1))))
            code = proc.wait()
        with lock:
            status = 'completed' if code == 0 and jobs[job_id]['rendered'] else 'no_clips' if code == 0 else 'failed'
    except Exception as exc:
        with lock:
            jobs[job_id]['logs'].append(f'{type(exc).__name__}: {exc}')
    finally:
        with lock:
            jobs[job_id].update(status=status, exit_code=code, finished_at=now())
            active = None


def snapshot(job):
    return {**job, 'logs': list(job['logs'])}


@app.get('/api/health')
def health():
    return {'status': 'online', 'version': APP_VERSION, 'engine_present': (ROOT / 'longmode.py').is_file(),
            'dependencies': {name: shutil.which(name) is not None for name in ('ffmpeg', 'ffprobe')},
            'active_job': active}


@app.get('/api/jobs')
def list_jobs():
    with lock:
        return [snapshot(j) for j in reversed(list(jobs.values()))]


@app.get('/api/jobs/{job_id}')
def get_job(job_id: str):
    with lock:
        if job_id not in jobs:
            raise HTTPException(404, 'Tarefa nao encontrada.')
        return snapshot(jobs[job_id])


@app.post('/api/jobs', status_code=202)
def create_job(data: ClipRequest):
    global active
    if not data.authorized:
        raise HTTPException(400, 'Confirme a autorizacao para baixar e gerar os cortes automaticamente.')
    if not validate_url(data.url):
        raise HTTPException(400, 'Use uma URL HTTPS de video do YouTube, Twitch ou Kick.')
    if not (ROOT / 'longmode.py').is_file() or not (ROOT / 'cliphunter.py').is_file():
        raise HTTPException(503, 'Motor ausente: instale a v0.5 sobre a pasta existente do Cripper.')
    if not all(shutil.which(name) for name in ('ffmpeg', 'ffprobe')):
        raise HTTPException(503, 'FFmpeg ou FFprobe nao encontrado no PATH.')
    with lock:
        if active is not None:
            raise HTTPException(409, 'Ja existe uma tarefa em andamento.')
        while len(jobs) >= 30:
            jobs.pop(next(iter(jobs)))
        job_id = uuid.uuid4().hex
        active = job_id
        job = {'id': job_id, 'status': 'running', 'created_at': now(), 'finished_at': None,
               'request': data.model_dump(), 'transcript_progress': None, 'rendered': False,
               'exit_code': None, 'logs': deque(maxlen=250)}
        jobs[job_id] = job
        try:
            threading.Thread(target=run_job, args=(job_id, data), daemon=False).start()
        except Exception:
            jobs.pop(job_id)
            active = None
            raise
        return snapshot(job)


@app.get('/api/clips')
def list_clips():
    from library import listing
    return listing(ROOT / 'output')


@app.get('/api/clips/editor')
def clip_editor(path: str):
    from library import available, read_json

    with lock:
        files = available(ROOT / 'output')
        if path not in files:
            raise HTTPException(404, 'Clipe nao encontrado.')

        video = files[path]
        manifest = video.parent / 'clips.json'

        if manifest.is_symlink():
            raise HTTPException(409, 'Metadados invalidos.')

        records = read_json(manifest, [])
        if isinstance(records, list):
            for record in records:
                if isinstance(record, dict) and record.get('file') == video.name:
                    editor = record.get('editor')

                    if isinstance(editor, dict) and editor.get('version') == 1:
                        return editor

        raise HTTPException(409, 'Clipe antigo sem dados de edicao.')


class EditorDraft(BaseModel):
    path: str = Field(min_length=1, max_length=2048)
    edits: dict[str, str] = Field(max_length=1000)


@app.post('/api/clips/editor')
def save_editor(data: EditorDraft):
    from library import available, read_json, atomic_json

    with lock:
        if active is not None:
            raise HTTPException(409, 'Aguarde o processamento terminar.')

        files = available(ROOT / 'output')

        if data.path not in files:
            raise HTTPException(404, 'Clipe nao encontrado.')

        video = files[data.path]
        manifest = video.parent / 'clips.json'

        if manifest.is_symlink():
            raise HTTPException(409, 'Metadados invalidos.')

        records = read_json(manifest, [])

        if not isinstance(records, list):
            raise HTTPException(409, 'Metadados invalidos.')

        for record in records:
            if not isinstance(record, dict) or record.get('file') != video.name:
                continue

            editor = record.get('editor')

            if not isinstance(editor, dict) or editor.get('version') != 1:
                break

            allowed = set()

            for i, segment in enumerate(editor.get('segments', [])):
                for j, word in enumerate(segment.get('words', [])):
                    if isinstance(word.get('word'), str) and word['word'].strip():
                        if word.get('start') is not None and word.get('end') is not None:
                            allowed.add(f'{i}:{j}')

            edits = {}

            for key, value in data.edits.items():
                value = value.strip()

                if key not in allowed:
                    raise HTTPException(400, 'Palavra invalida.')

                if not value or len(value) > 80:
                    raise HTTPException(400, 'Texto invalido.')

                if any(c.isspace() or ord(c) < 32 or c in '{}\\\\' for c in value):
                    raise HTTPException(400, 'Edite uma palavra por vez.')

                edits[key] = value

            editor['draft'] = edits
            atomic_json(manifest, records)

            return {'saved': True, 'count': len(edits)}

        raise HTTPException(409, 'Clipe antigo sem dados de edicao.')


class DeleteClips(BaseModel):
    paths: list[str] = Field(min_length=1, max_length=500)


@app.post('/api/clips/delete')
def delete_clips(data: DeleteClips):
    from library import available
    with lock:
        if active is not None:
            raise HTTPException(409, 'Aguarde a tarefa terminar para excluir clipes.')
        files = available(ROOT / 'output')
        paths = list(dict.fromkeys(data.paths))
        if any(p not in files for p in paths):
            raise HTTPException(404, 'Um ou mais clipes não existem. Atualize a biblioteca.')
        removed, failed = [], []
        for rel in paths:
            try:
                files[rel].unlink()
                removed.append(rel)
            except OSError:
                failed.append(rel)
        return {'removed': removed, 'failed': failed}


class SourceTitle(BaseModel):
    source_id: str = Field(min_length=1, max_length=300)
    title: str = Field(min_length=1, max_length=300)


@app.post('/api/clips/source-title')
def source_title(data: SourceTitle):
    from library import listing, read_json, atomic_json
    root = ROOT / 'output'
    with lock:
        if root.is_symlink() or not any(r['source_id']==data.source_id for r in listing(root)):
            raise HTTPException(404, 'Vídeo não encontrado.')
        title = data.title.strip()
        if not title:
            raise HTTPException(400, 'Informe um título.')
        path = root/'source_titles.json'
        titles = read_json(path,{})
        if not isinstance(titles,dict): titles={}
        titles[data.source_id] = title
        atomic_json(path,titles)
        return {'title': title}


@app.get('/api/sources')
def list_sources():
    from projects import processed_sources
    with lock:
        if active is not None:
            raise HTTPException(409, 'Aguarde o processamento terminar.')
        return processed_sources(ROOT / 'output', validate_url)


@app.get('/api/projects')
def list_projects():
    from projects import inventory
    with lock:
        if active is not None:
            raise HTTPException(409, 'Aguarde o processamento terminar.')
        return inventory(ROOT / 'output')


class DeleteProject(BaseModel):
    project_id: str = Field(min_length=1, max_length=255)
    confirmed: Literal[True]


@app.post('/api/projects/delete')
def remove_project(data: DeleteProject):
    from projects import delete_project
    with lock:
        if active is not None:
            raise HTTPException(409, 'Aguarde a tarefa terminar para excluir projetos.')
        try:
            delete_project(ROOT / 'output', data.project_id)
        except FileNotFoundError:
            raise HTTPException(404, 'Projeto não encontrado ou alterado. Atualize a lista.')
        except ValueError as exc:
            raise HTTPException(409, str(exc))
        except OSError:
            raise HTTPException(409, 'Não foi possível excluir todos os arquivos. Feche os players e atualize a lista antes de tentar novamente.')
        return {'removed': data.project_id}
