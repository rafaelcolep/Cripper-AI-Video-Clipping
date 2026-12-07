import re
from pathlib import Path

ROOT=Path(__file__).resolve().parent
RUN=re.compile(r'^\d{8}_\d{6}_\d{6}$')

def clips(root):
    if not root.exists(): return []
    return sorted(p for p in root.glob('*/*/clip_*.mp4') if p.is_file() and not p.is_symlink() and RUN.fullmatch(p.parent.name) and re.fullmatch(r'clip_\d+\.mp4',p.name) and not p.parent.is_symlink() and not p.parent.parent.is_symlink())

def size(paths):
    return sum(p.stat().st_size for p in paths if p.is_file())/1024**2

def menu():
    root=ROOT/'output'
    while True:
        files=clips(root)
        all_files=[p for p in root.rglob('*') if p.is_file() and not p.is_symlink()] if root.exists() else []
        print(f'\nARMAZENAMENTO | output: {size(all_files):.1f} MiB | {len(files)} clipes: {size(files):.1f} MiB')
        print('1. Listar clipes\n2. Apagar somente clipes gerados\n0. Voltar')
        action=input('Opcao: ').strip()
        if action=='0': return
        if action=='1':
            for p in files: print(p.relative_to(root))
        elif action=='2':
            if not files: print('Nenhum clipe.'); continue
            if input('Excluir permanentemente os MP4 listados? Cache e JSON preservados. [s/N]: ').strip().lower()!='s': continue
            deleted=0
            for p in files:
                try: p.unlink(); deleted+=1
                except OSError as exc: print('Nao foi possivel remover:',p.name,exc)
            print(f'{deleted} clipes removidos. Metadados historicos preservados.')
