"""Interface local; reutiliza o app e as protecoes da API v0.6."""
from pathlib import Path
from fastapi import HTTPException
from fastapi.responses import FileResponse, PlainTextResponse
from fastapi.staticfiles import StaticFiles
from api import app, ROOT
from storage import clips

DIST = Path(__file__).resolve().parent / 'frontend' / 'dist'
if (DIST / 'assets').is_dir():
    app.mount('/assets', StaticFiles(directory=DIST / 'assets'), name='web-assets')

@app.get('/', include_in_schema=False)
def dashboard():
    if not (DIST / 'index.html').is_file():
        return PlainTextResponse('Compile o frontend: cd frontend; npm.cmd install; npm.cmd run build. Reinicie o servidor.', status_code=503)
    return FileResponse(DIST / 'index.html')

@app.get('/api/media/{clip_path:path}')
def media(clip_path: str):
    root = ROOT / 'output'
    if root.is_symlink():
        raise HTTPException(404, 'Clipe nao encontrado.')
    for p in clips(root):
        if p.relative_to(root).as_posix() == clip_path and p.resolve().is_relative_to(root.resolve()):
            return FileResponse(p, media_type='video/mp4')
    raise HTTPException(404, 'Clipe nao encontrado.')
