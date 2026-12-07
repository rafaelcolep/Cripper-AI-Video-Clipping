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


PROFILES = {
    '1': ('Economico',720,720,2,'tiny',30),
    '2': ('Equilibrado',1080,1080,4,'base',30),
    '3': ('Alta qualidade',1080,1080,6,'small',60),
}
profile = '2'


def settings():
    global profile
    for k, v in PROFILES.items():
        print(k+'. '+v[0]+f' | {v[1]}p | {v[3]} threads | {v[4]} | {v[5]} fps')
    choice = input('Perfil [Enter mantem atual]: ').strip()
    if choice in PROFILES: profile = choice


def run_item(item):
    print('Selecionado:', item.get('title',item['url']))
    print('1. Analisar audio e baixar somente cortes (podcasts/VODs)')
    print('2. Baixar video completo e gerar cortes (gameplay/clipes curtos)')
    print('3. Apenas baixar video completo\n0. Cancelar')
    action = number('Acao: ',3)
    if action not in (1,2,3): return
    if input('Confirma que o download e o uso pretendido sao autorizados? [s/N]: ').strip().lower()!='s': return
    name, quality, resolution, threads, model, fps = PROFILES[profile]
    count, seconds = 2, 35
    if action != 3:
        value = input('Quantidade de cortes (1-10, Enter=2): ').strip()
        if value:
            if not value.isdigit() or not 1<=int(value)<=10: print('Quantidade invalida.'); return
            count=int(value)
        value = input('Duracao alvo: 1=25s, 2=35s, 3=65s [Enter=2]: ').strip()
        if value not in ('','1','2','3'): print('Opcao invalida.'); return
        seconds={'1':25,'2':35,'3':65,'':35}[value]
    args = [sys.executable,'-X','faulthandler','-u',str(ROOT/'longmode.py'),item['url'],'--mode',{1:'audio',2:'full',3:'download'}[action], '--quality',str(quality),'--resolution',str(resolution),'--threads',str(threads),'--model',model,'--fps',str(fps),'--clips',str(count),'--seconds',str(seconds)]
    if action != 3:
        framing=input('Enquadramento: 1=vertical central, 2=seguir rosto (OpenCV), 3=fit [Enter=1]: ').strip()
        captions=input('Legenda: 1=amarela dinamica, 2=branca [Enter=1]: ').strip()
        encoder=input('Codificador: 1=auto GPU/CPU, 2=CPU [Enter=1]: ').strip()
        if framing not in ('','1','2','3') or captions not in ('','1','2') or encoder not in ('','1','2'):
            print('Opcao invalida.'); return
        args+=['--framing',{'':'crop','1':'crop','2':'track','3':'fit'}[framing],'--captions','clean' if captions=='2' else 'viral','--encoder','cpu' if encoder=='2' else 'auto']
        rank=input('Modelo Ollama local (Enter = heuristica, ex. qwen2.5:3b): ').strip()
        if rank: args+=['--rank-model',rank]
    status=subprocess.run(args,cwd=ROOT).returncode
    print('Operacao encerrada. Confira a pasta output e mensagens.' if not status else f'Falha. Codigo de saida: {status} (0x{status & 0xffffffff:08X}). Veja mensagens acima.')


def creator(data,record):
    while True:
        print('\n'+record['name']+' | INATIVO | '+PROFILES[profile][0])
        for url in record['urls']: print(' -',url)
        print('1. Consultar uma fonte cadastrada (videos/clipes/VODs)\n2. Processar link especifico\n3. Editar cadastro\n4. Configurar qualidade\n0. Voltar')
        choice=number('Opcao: ',4)
        if choice==0: return
        if choice==3: edit(data,record); continue
        if choice==4: settings(); continue
        if choice==2:
            url=input('URL de um video/clipe gravado: ').strip()
            if valid_url(url): run_item({'url':url})
            else: print('URL invalida.')
            continue
        if choice!=1: continue
        if not record['urls']: print('Cadastre URLs na opcao 3.'); continue
        for i,url in enumerate(record['urls'],1): print(f'{i}. {url}')
        n=number('Fonte (0=voltar): ',len(record['urls']))
        if not n: continue
        items=discover([record['urls'][n-1]])
        if not items: print('Nenhum video encontrado.'); continue
        while True:
            print('\nVIDEOS ENCONTRADOS (nenhum download iniciado)')
            for i,item in enumerate(items,1):
                d=item.get('duration'); duration=f'{int(d)//60}m {int(d)%60}s' if isinstance(d,(int,float)) and d>=0 else 'duracao desconhecida'
                print(f'{i}. {item.get("title",item["url"])} | {duration}')
            n=number('Video (0=voltar): ',len(items))
            if n==0: break
            if n is not None: run_item(items[n-1])


def main():
    data = load()
    while True:
        print('\n=== CRIPPER | CENTRAL SOB DEMANDA ===')
        for i, record in enumerate(data, 1):
            status = 'INATIVO' if record['urls'] else 'SEM URL'
            print(f'{i}. {record["name"]} [{status}]')
        print('A. Adicionar criador\nL. Gerenciar armazenamento\n0. Encerrar')
        choice = input('Opcao: ').strip().lower()
        if choice == '0':
            return
        if choice == 'a':
            edit(data)
        elif choice == 'l':
            from storage import menu as storage_menu
            storage_menu()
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
