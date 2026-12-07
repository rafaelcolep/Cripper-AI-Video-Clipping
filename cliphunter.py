import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent
INPUT = ROOT / 'input'
STATE = ROOT / 'hunter_state'
SOURCES = ROOT / 'canais.txt'
VIDEO_EXT = {'.mp4', '.mkv', '.webm', '.mov', '.avi'}


def ytdlp(*args, capture=False):
    return subprocess.run([sys.executable, '-m', 'yt_dlp', '--ignore-config', *args],
                          cwd=ROOT, check=True, text=True, encoding='utf-8',
                          errors='replace', stdout=subprocess.PIPE if capture else None)


def web_url(value):
    return isinstance(value, str) and urlparse(value).scheme in ('https', 'http') and bool(urlparse(value).netloc)


def discover(source, limit):
    raw = ytdlp('--flat-playlist', '--playlist-end', str(limit), '--dump-single-json',
                '--skip-download', '--', source, capture=True)
    data = json.loads(raw.stdout)
    entries = data.get('entries')
    if entries is None:
        entries = [data]
    for entry in entries[:limit]:
        if not entry or entry.get('is_live') or entry.get('live_status') in ('is_live', 'is_upcoming', 'post_live'):
            continue
        url = entry.get('webpage_url') or entry.get('url') or entry.get('original_url')
        if not web_url(url) and entry.get('id') and 'youtube' in str(entry.get('ie_key', entry.get('extractor', ''))).lower():
            url = 'https://www.youtube.com/watch?v=' + entry['id']
        if not web_url(url):
            continue
        yield {'url': url, 'title': entry.get('title') or url, 'duration': entry.get('duration'), 'source': source}


def local_video(key):
    return next((p for p in INPUT.glob(key + '.*') if p.is_file() and p.suffix.lower() in VIDEO_EXT), None)


def fetch(item, key, quality):
    existing = local_video(key)
    if existing:
        print('Arquivo ja baixado:', existing.name, flush=True)
        return existing
    ytdlp('--no-playlist', '--no-overwrites', '--windows-filenames', '--no-live-from-start',
          '--match-filter', '!is_live & live_status !=? is_upcoming',
          '-f', f'bv*[height<={quality}]+ba/b[height<={quality}]', '--merge-output-format', 'mp4',
          '-o', str(INPUT / (key + '.%(ext)s')), '--', item['url'])
    video = local_video(key)
    if not video:
        raise RuntimeError('Nenhum arquivo de video final encontrado.')
    return video


def process(video, key, args):
    marker = STATE / (key + '.done')
    if marker.exists():
        print('Ja processado:', video.name, flush=True)
        return True
    dest = ROOT / 'output' / video.stem
    before = set(dest.glob('*/clips.json'))
    subprocess.run([sys.executable, str(ROOT / 'cripper.py'), str(video), '--clips', str(args.clips),
                    '--seconds', str(args.seconds), '--minimum', str(args.minimum), '--reuse-transcript',
                    '--resolution', str(args.resolution), '--cpu-threads', str(args.cpu_threads),
                    '--beam-size', str(args.beam_size), '--model', args.model],
                   cwd=ROOT, check=True)
    new = set(dest.glob('*/clips.json')) - before
    if not any(json.loads(p.read_text(encoding='utf-8')) for p in new):
        print('Nenhum clipe produzido; nao marcado como concluido.', flush=True)
        return False
    marker.write_text(video.name, encoding='utf-8')
    return True


def main():
    parser = argparse.ArgumentParser(description='Lista canais e importa videos autorizados para Cripper.')
    parser.add_argument('--source', action='append', help='Consulta somente esta URL; pode repetir. Ignora canais.txt.')
    parser.add_argument('--per-channel', type=int, default=2)
    parser.add_argument('--download', action='store_true', help='Baixa os videos somente se o download for permitido pela fonte.')
    parser.add_argument('--process', action='store_true', help='Gera clipes depois de baixar os videos.')
    parser.add_argument('--clips', type=int, default=2)
    parser.add_argument('--max-videos', type=int, default=2, help='Maximo de tentativas de importacao por rodada')
    parser.add_argument('--max-minutes', type=float, default=30, help='Limite de duracao da fonte; verifica metadados antes do download')
    parser.add_argument('--quality', type=int, choices=[480,720,1080], default=720)
    parser.add_argument('--resolution', type=int, choices=[720,1080], default=720)
    parser.add_argument('--cpu-threads', type=int, choices=range(1,13), default=3)
    parser.add_argument('--beam-size', type=int, choices=range(1,6), default=2)
    parser.add_argument('--model', choices=['tiny','base','small'], default='base')
    parser.add_argument('--delete-source', action='store_true', help='Remove somente o arquivo importado pelo Hunter apos sucesso')
    parser.add_argument('--seconds', type=int, default=35)
    parser.add_argument('--minimum', type=int, default=12)
    args = parser.parse_args()
    if not 1 <= args.per_channel <= 20 or not 1 <= args.clips <= 30 or not 15 <= args.seconds <= 120 or not 1 <= args.minimum <= args.seconds:
        parser.error('Limites invalidos de canais, clipes ou duracao.')
    if args.max_videos < 1 or not 0 < args.max_minutes <= 1440:
        parser.error('Limites de importacao invalidos.')
    if args.delete_source and not args.process:
        parser.error('--delete-source requer --process.')
    if args.process and not args.download:
        parser.error('--process requer --download.')
    if args.source:
        sources = args.source
    else:
        if not SOURCES.exists():
            parser.error('Arquivo canais.txt nao encontrado.')
        sources = [s.strip() for s in SOURCES.read_text(encoding='utf-8-sig').splitlines() if s.strip() and not s.lstrip().startswith('#')]
    if not sources or not all(web_url(s) for s in sources):
        parser.error('Insira URLs http/https validas em canais.txt, uma por linha.')
    INPUT.mkdir(exist_ok=True)
    STATE.mkdir(exist_ok=True)
    items = {}
    failures = 0
    for source in sources:
        print('\nConsultando:', source, flush=True)
        try:
            for item in discover(source, args.per_channel):
                items.setdefault(item['url'], item)
        except (subprocess.CalledProcessError, ValueError, OSError) as exc:
            print('Falha na consulta:', exc, flush=True)
            failures += 1
    (STATE / 'catalogo.json').write_text(json.dumps(list(items.values()), ensure_ascii=False, indent=2), encoding='utf-8')
    print(f'\n{len(items)} video(s) no catalogo.', flush=True)
    attempted = 0
    for item in items.values():
        print(item['title'], '|', item['url'], flush=True)
        if not args.download:
            continue
        key = 'hunter_' + hashlib.sha256(item['url'].encode()).hexdigest()[:20]
        try:
            if args.process and (STATE / (key + '.done')).exists():
                print('Ja processado; pulando.', flush=True)
                continue
            if attempted >= args.max_videos:
                continue
            duration = item.get('duration')
            if isinstance(duration, (int,float)) and duration > args.max_minutes * 60:
                print('Ignorado: fonte acima do limite de duracao.', flush=True)
                continue
            attempted += 1
            raw = ytdlp('--no-playlist', '--dump-single-json', '--skip-download', '--', item['url'], capture=True)
            info = json.loads(raw.stdout)
            duration = info.get('duration')
            if info.get('is_live') or info.get('live_status') in ('is_live', 'is_upcoming', 'post_live') or not isinstance(duration, (int,float)) or not 0 < duration <= args.max_minutes * 60:
                print('Ignorado: live, duracao desconhecida ou acima do limite.', flush=True)
                continue
            video = fetch(item, key, args.quality)
            if args.process and process(video, key, args) and args.delete_source:
                video.unlink()
                print('Fonte importada removida apos sucesso.', flush=True)
        except (subprocess.CalledProcessError, RuntimeError, ValueError, OSError) as exc:
            print('Falha no video:', exc, flush=True)
            failures += 1
    print('Catalogo: hunter_state/catalogo.json', flush=True)
    if failures:
        print(f'{failures} falha(s). Consulte as mensagens acima.', flush=True)
        return 1
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
