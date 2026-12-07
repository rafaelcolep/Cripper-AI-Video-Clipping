# Cripper v0.6 — API local (primeira etapa)

Adicione os arquivos deste pacote à pasta existente do Cripper v0.5. Não substitui o motor, cache ou configurações. A v0.5 pressupõe que `cliphunter.py` das versões anteriores permanece na pasta.

```powershell
.\.venv\Scripts\python.exe -m uvicorn api:app --host 127.0.0.1 --port 8000
```

Abra http://127.0.0.1:8000/docs para testar. `GET /api/health` verifica a API; `POST /api/jobs` inicia um trabalho com autorização explícita, `GET /api/jobs/{job_id}` retorna estado e logs; `GET /api/clips` lista MP4 reconhecidos pelo gerenciador de armazenamento v0.5. O progresso retornado é da transcrição, não do trabalho completo.

O POST autoriza tanto o download quanto a renderização dos trechos selecionados; não existe etapa de revisão prévia nesta API. Use somente conteúdos autorizados. Exemplo: `{"url":"https://youtu.be/UrZHvpT37jo","clips":1,"seconds":35,"profile":"balanced","framing":"crop","captions":"viral","encoder":"auto","authorized":true}`.

Uma tarefa por vez dentro da API. Não execute o menu em paralelo; não use múltiplos workers, `--reload`, nem exponha o serviço na rede. Aguarde a conclusão antes de fechar o servidor. Não há cancelamento, autenticação comercial, histórico persistente de tarefas, interface React ou streaming de vídeos nesta etapa. Até 30 tarefas e 250 linhas de log por tarefa são mantidas em memória. Os clipes e caches do motor permanecem no disco. Suporte a plataformas depende do yt-dlp; somente URLs HTTPS dos domínios permitidos são aceitas.

Dependências: FastAPI, Uvicorn, motor v0.5 completo. Para executar os testes adicionais instale httpx no ambiente virtual e execute `python -m unittest test_api -v` com o Python do ambiente. O teste de execução usa um motor simulado, não baixa vídeos.
