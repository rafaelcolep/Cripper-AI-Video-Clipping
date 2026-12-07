"""Local library: read existing manifests, group sources and delete only generated MP4s."""
import json
import math
import re
from datetime import datetime
from urllib.parse import urlsplit, parse_qs
from pathlib import Path
from functools import lru_cache
from storage import clips


def read_json(path, default):
    try:
        if path.is_symlink():
            return default
        return json.loads(path.read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return default


def atomic_json(path, data):
    # Exclusive temporary filename prevents following a preexisting symlink.
    import tempfile
    with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', dir=path.parent, delete=False) as f:
        temp = Path(f.name)
        try:
            json.dump(data, f, ensure_ascii=False, indent=2)
        except Exception:
            f.close(); temp.unlink(missing_ok=True); raise
    try:
        temp.replace(path)
    finally:
        temp.unlink(missing_ok=True)


def text(value):
    return value.strip() if isinstance(value, str) else ''


@lru_cache(maxsize=256)
def cached_url(path, stamp, size):
    doc = read_json(path,{})
    sig = doc.get('signature',{}) if isinstance(doc,dict) else {}
    return text(sig.get('url')) if isinstance(sig,dict) else ''


def source_key(url, fallback):
    try:
        u = urlsplit(url)
        if u.scheme != 'https':
            return fallback
        host = u.hostname or ''
        parts = u.path.strip('/').split('/')
        if host in {'youtube.com','www.youtube.com','m.youtube.com','youtu.be'}:
            ident = parts[0] if host == 'youtu.be' else parse_qs(u.query).get('v',[''])[0] if u.path == '/watch' else parts[1] if len(parts)>1 and parts[0] in {'shorts','live','embed'} else ''
            if re.fullmatch(r'[A-Za-z0-9_-]{11}', ident):
                return 'youtube:' + ident
        if host in {'twitch.tv','www.twitch.tv','clips.twitch.tv'}:
            if len(parts)==2 and parts[0]=='videos' and parts[1].isdigit():
                return 'twitch:video:' + parts[1]
            ident = parts[0] if host=='clips.twitch.tv' else parts[2] if len(parts)==3 and parts[1]=='clip' else ''
            if ident: return 'twitch:clip:' + ident
        if host in {'kick.com','www.kick.com'} and len(parts)==2 and parts[0]=='video':
            return 'kick:video:' + parts[1]
    except ValueError:
        pass
    return fallback


def available(root):
    if root.is_symlink(): return {}
    return {p.relative_to(root).as_posix(): p for p in clips(root) if p.resolve().is_relative_to(root.resolve())}


def listing(root):
    sources, manifests, rows = {}, {}, []
    for rel, p in available(root).items():
        dest, run = p.parent.parent, p.parent
        if dest not in sources:
            source = read_json(dest/'source.json', {})
            source = source if isinstance(source, dict) else {}
            if not source.get('url'):
                for cache in sorted(dest.glob('transcript_audio_*.json')):
                    try:
                        stat=cache.stat()
                        url=cached_url(cache,stat.st_mtime_ns,stat.st_size)
                    except OSError:
                        continue
                    if url:
                        source = {**source, 'url': url}; break
            sources[dest] = source
        if run not in manifests:
            doc = read_json(run/'clips.json', [])
            manifests[run] = {x['file']: x for x in doc if isinstance(x,dict) and isinstance(x.get('file'),str)} if isinstance(doc,list) else {}
        m = manifests[run].get(p.name,{})
        src = sources[dest]
        url = text(m.get('source_url')) or text(src.get('url'))
        key = source_key(url, dest.name)
        score = m.get('ai_score')
        score = score if type(score) is int and 0 <= score <= 100 else None
        transcript = ' '.join(text(m.get('text')).split())
        theme = text(m.get('ai_title')) or (' '.join(transcript.split()[:12]) + ('…' if len(transcript.split())>12 else '')) or 'Trecho sem descrição'
        try:
            st = p.stat()
        except OSError:
            continue
        def seconds(v): return v if type(v) in (int,float) and math.isfinite(v) and v>=0 else None
        start,end = seconds(m.get('start')),seconds(m.get('end'))
        rows.append(dict(path=rel, size_bytes=st.st_size, source_id=key, source_url=url,
            source_title=text(m.get('source_title')) or text(src.get('title')), theme=theme,
            ai_score=score, ai_reason=text(m.get('ai_reason')), category=text(m.get('category')) or None,
            start=start, duration=round(end-start,2) if start is not None and end is not None and end>=start else None,
            created_at=datetime.fromtimestamp(st.st_mtime).astimezone().isoformat(), transcript=transcript[:500]))
    titles = {r['source_id']: r['source_title'] for r in rows if r['source_title']}
    overrides = read_json(root/'source_titles.json', {}) if not root.is_symlink() else {}
    if not isinstance(overrides,dict): overrides={}
    for r in rows:
        key = r['source_id']
        r['source_title'] = text(overrides.get(key)) or titles.get(key) or ('Vídeo original · '+key.split(':')[-1] if ':' in key else 'Vídeo original · '+key[-12:])
    return rows
