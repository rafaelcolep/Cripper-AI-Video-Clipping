"""Inventory and explicit deletion of generated project folders in output only."""
import re
import shutil
import stat
from library import read_json, text, source_key, cached_url
from storage import RUN


def linked(path):
    info = path.lstat()
    # Name-surrogate reparse tags redirect paths (e.g. junctions). Cloud
    # placeholders such as OneDrive files are not necessarily redirects.
    return stat.S_ISLNK(info.st_mode) or bool(getattr(info, 'st_reparse_tag', 0) & 0x20000000)


def known_project(folder):
    return (re.fullmatch(r'hunter_[a-f0-9]{20}_\d+', folder.name) is not None
            or any(p.name in {'source.json', 'transcript.json', 'transcript_meta.json'}
                   or re.fullmatch(r'(?:transcript_audio|partial)_[\w.-]+\.json', p.name)
                   or RUN.fullmatch(p.name) for p in folder.iterdir()))


def measure(folder):
    total = count = 0
    stack = [folder]
    while stack:
        p = stack.pop()
        if linked(p):
            raise ValueError('Projeto contém link simbólico ou junção.')
        mode = p.lstat().st_mode
        if stat.S_ISDIR(mode):
            stack.extend(p.iterdir())
        elif stat.S_ISREG(mode):
            count += 1
            total += p.stat().st_size
        else:
            raise ValueError('Projeto contém arquivo especial.')
    return total, count


def folders(root):
    if not root.exists() or linked(root):
        return {}
    result = {}
    for p in root.iterdir():
        try:
            if not linked(p) and p.is_dir() and known_project(p):
                result[p.name] = p
        except OSError:
            continue
    return result


def inventory(root):
    rows = []
    candidates = folders(root)
    if not candidates:
        return rows
    # Scan safely before reading clip metadata; never traverse linked project trees.
    for name, p in candidates.items():
        try:
            total, count = measure(p)
        except (OSError, ValueError):
            continue
        src = read_json(p / 'source.json', {})
        title = text(src.get('title')) if isinstance(src, dict) else ''
        # Legacy manifests remain after clip-only deletion.
        manifests = []
        for run in p.iterdir():
            if run.is_dir() and RUN.fullmatch(run.name):
                doc = read_json(run / 'clips.json', [])
                if isinstance(doc, list):
                    manifests.extend(x for x in doc if isinstance(x, dict))
        if not title:
            title = next((text(m.get('source_title')) for m in manifests if text(m.get('source_title'))), '')
        clips = sum(1 for f in p.glob('*/clip_*.mp4')
                    if RUN.fullmatch(f.parent.name) and re.fullmatch(r'clip_\d+\.mp4', f.name) and f.is_file())
        rows.append(dict(id=name, title=title or name, size_bytes=total, file_count=count, clip_count=clips))
    return sorted(rows, key=lambda r: (r['title'].lower(), r['id']))


def processed_sources(root, validate):
    rows = []
    candidates = folders(root)
    if not candidates:
        return rows
    path = root / 'source_titles.json'
    titles = read_json(path, {}) if not path.exists() or not linked(path) else {}
    titles = titles if isinstance(titles, dict) else {}
    for name, folder in candidates.items():
        try:
            measure(folder)
        except (OSError, ValueError):
            continue
        src = read_json(folder / 'source.json', {})
        src = src if isinstance(src, dict) else {}
        url, title = text(src.get('url')), text(src.get('title'))
        for cache in sorted(folder.glob('transcript_audio_*.json')):
            if validate(url):
                break
            try:
                st = cache.stat()
                url = cached_url(cache, st.st_mtime_ns, st.st_size)
            except OSError:
                continue
        for run in sorted(folder.iterdir()):
            if not run.is_dir() or not RUN.fullmatch(run.name):
                continue
            doc = read_json(run / 'clips.json', [])
            if not isinstance(doc, list):
                continue
            for meta in doc:
                if not isinstance(meta, dict):
                    continue
                if not validate(url):
                    url = text(meta.get('source_url'))
                title = title or text(meta.get('source_title'))
        if not validate(url):
            continue
        match = re.fullmatch(r'hunter_[a-f0-9]{20}_(720|1080)', name)
        profile = {'720':'eco', '1080':'balanced'}[match.group(1)] if match else None
        title = text(titles.get(source_key(url, url))) or title or url
        rows.append(dict(id=name, url=url, title=title, profile=profile))
    return sorted(rows, key=lambda r: (r['title'].lower(), r['id']))


def delete_project(root, project_id):
    folder = folders(root).get(project_id)
    if folder is None:
        raise FileNotFoundError('Projeto não encontrado.')
    # Reject links/junctions anywhere before recursive deletion. No input or model paths.
    measure(folder)
    shutil.rmtree(folder)
