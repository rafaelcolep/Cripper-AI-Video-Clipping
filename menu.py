"""Seletor local. Nenhuma consulta ou processamento ocorre sem escolha explicita."""
import json
import subprocess
import sys
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent
REGISTRY = ROOT / 'criadores.json'
CATALOG = ROOT / 'hunter_state' / 'catalogo.json'
DEFAULTS = ['Kosky', 'FontinneleRJ', 'Inteligencia Ltda.', 'Flow']


def valid_url(url):
    try:
        p = urlsplit(url)
        return p.scheme in ('https', 'http') and bool(p.hostname) and not p.username and not p.password
    except ValueError:
        return False


def save(data):
    tmp = REGISTRY.with_suffix('.tmp')
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding='utf-8')
    tmp.replace(REGISTRY)


def load():
    if not REGISTRY.exists():
        data = [{'name': name, 'urls': []} for name in DEFAULTS]
        save(data)
        return data
    data = json.loads(REGISTRY.read_text(encoding='utf-8-sig'))
    if not isinstance(data, list) or not all(isinstance(x, dict) and isinstance(x.get('name'), str) and isinstance(x.get('urls'), list) and all(isinstance(u,str) and valid_url(u) for u in x['urls']) for x in data):
        raise ValueError('criadores.json invalido. Corrija o arquivo; ele nao sera sobrescrito.')
    return data


def number(prompt, maximum):
    value = input(prompt).strip()
    if value.isascii() and value.isdigit() and 0 <= int(value) <= maximum:
        return int(value)
    print('Opcao invalida.')
    return None


def edit(data, record=None):
    name = input('Nome do criador' + (f' [{record["name"]}]' if record else '') + ': ').strip()
    if not name and not record:
        return
    name = name or record['name']
    print('Cole as URLs exatas das fontes, uma por vez. Enter vazio termina.')
    if record:
        print('As fontes atuais serao substituidas se voce informar novas URLs.')
        for url in record['urls']:
            print(' -', url)
    urls = []
    while True:
        url = input('URL: ').strip()
        if not url:
            break
        if not valid_url(url):
            print('Use uma URL http/https valida.')
        elif url not in urls:
            urls.append(url)
    if record is None:
        data.append({'name': name, 'urls': urls})
    else:
        record['name'] = name
        if urls:
            record['urls'] = urls
    save(data)
    print('Cadastro salvo. Nenhuma consulta foi feita.')


def hunter(args):
    return subprocess.run([sys.executable, str(ROOT / 'cliphunter.py'), *args], cwd=ROOT).returncode


def discover(urls):
    # Remove old catalog to avoid accidental selection of results from a previous source.
    CATALOG.unlink(missing_ok=True)
    args = ['--per-channel', '5']
    for url in urls:
        args.extend(['--source', url])
    status = hunter(args)
    if not CATALOG.is_file():
        print('Nao foi possivel obter um catalogo.')
        return []
    if status:
        print('Consulta parcial: algumas fontes falharam.')
    items = json.loads(CATALOG.read_text(encoding='utf-8'))
    return [x for x in items if x.get('source') in urls and isinstance(x.get('url'), str) and valid_url(x['url'])]


def run_item(item, process):
    print('\nSelecionado:', item.get('title', item['url']))
    print('Somente prossiga se o download e o uso pretendido forem autorizados.')
    if input('Confirmar? [s/N]: ').strip().lower() != 's':
        return
    args = ['--source', item['url'], '--per-channel', '1', '--max-videos', '1', '--max-minutes', '10', '--quality', '480', '--download']
    if process:
        args += ['--process', '--clips', '1', '--cpu-threads', '2', '--beam-size', '1', '--model', 'base', '--resolution', '720', '--seconds', '25', '--minimum', '10']
    status = hunter(args)
    print('Operacao encerrada.' if not status else 'Operacao terminou com falhas; veja o terminal.')
    print('Confira as mensagens: videos acima do limite ou ja processados podem ter sido ignorados.')


def creator(data, record):
    while True:
        print('\n' + record['name'] + ' | INATIVO')
        for url in record['urls']:
            print(' -', url)
        print('1. Consultar videos e escolher um\n2. Editar cadastro\n0. Voltar')
        choice = number('Opcao: ', 2)
        if choice == 0:
            return
        if choice == 2:
            edit(data, record)
        if choice != 1:
            continue
        if not record['urls']:
            print('Cadastre pelo menos uma URL na opcao 2.')
            continue
        items = discover(record['urls'])
        if not items:
            print('Nenhum video encontrado.')
            continue
        while True:
            print('\nVIDEOS ENCONTRADOS (nenhum download iniciado)')
            for i, item in enumerate(items, 1):
                d = item.get('duration')
                duration = f'{int(d)//60}m {int(d)%60}s' if isinstance(d, (int,float)) and d >= 0 else 'duracao desconhecida'
                title = str(item.get('title', item['url'])).replace('\n',' ').replace('\r',' ')
                print(f'{i}. {title} | {duration}')
            print('0. Voltar')
            n = number('Video: ', len(items))
            if n is None:
                continue
            if not n:
                break
            print('1. Apenas baixar\n2. Baixar e gerar 1 clipe\n0. Cancelar')
            action = number('Acao: ', 2)
            if action in (1, 2):
                run_item(items[n-1], action == 2)


def main():
    data = load()
    while True:
        print('\n=== CRIPPER | CENTRAL SOB DEMANDA ===')
        for i, record in enumerate(data, 1):
            status = 'INATIVO' if record['urls'] else 'SEM URL'
            print(f'{i}. {record["name"]} [{status}]')
        print('A. Adicionar criador\n0. Encerrar')
        choice = input('Opcao: ').strip().lower()
        if choice == '0':
            return
        if choice == 'a':
            edit(data)
        elif choice.isascii() and choice.isdigit() and 1 <= int(choice) <= len(data):
            creator(data, data[int(choice)-1])
        else:
            print('Opcao invalida.')


if __name__ == '__main__':
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        print('\nEncerrado pelo usuario.')
    except (OSError, ValueError) as exc:
        print('Erro:', exc)
        sys.exit(1)
