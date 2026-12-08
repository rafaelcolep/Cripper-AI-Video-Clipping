# Cripper v0.8 — seleção inteligente experimental

Atualização incremental para a instalação v0.7.1. Pare o servidor somente após terminar tarefas. Extraia na raiz existente, preserve .venv, output, input e cadastros. Não é necessário instalar dependências Python novas.

```powershell
cd frontend
npm.cmd run build
cd ..
.\.venv\Scripts\python.exe -m uvicorn webapp:app --host 127.0.0.1 --port 8000
```

Abra http://127.0.0.1:8000 e selecione Inteligente — Qwen3 local. O Ollama deve estar em execução local com `qwen3:4b-instruct` instalado. Para comparar, use a mesma URL, perfil e duração do teste anterior (somente conteúdo autorizado). A quantidade solicitada é um máximo.

A heurística gera até 24 janelas não sobrepostas. O ranking analisa até max(12, quantidade*3), limitado a 24, descartando textos muito longos (>2200 caracteres). Cada lote possui até 3 candidatos e até 3000 caracteres de texto. O modelo retorna JSON com IDs, notas, títulos e razões; os dados são validados e o limite padrão é 65. O rigor pode ser configurado em 80, 65, 50 ou 0 (sem filtro), sem invalidar o cache de notas. No terminal use `--min-score` com um desses valores. Pontuação editorial experimental, não probabilidade de viralização. O modelo não inventa timestamps: os limites vêm da pré-seleção. As notas são exibidas nos logs e salvas em clips.json. Cache por lote em output/<fonte>/semantic_cache, usando modelo (tag), prompt, parâmetros e versão do algoritmo; limpe esse cache se trocar os pesos mantendo a tag. As transcrições anteriores continuam compatíveis.

Erros de conexão ou resposta inválida interrompem o modo inteligente preservando o cache. O modo rápido continua disponível. A IA não analisa todo o vídeo nem áudio/expressões, e as notas entre lotes podem variar. Ajuste inteligente dos limites e aprovação individual na interface ainda não implementados. O modo inteligente está disponível no fluxo áudio/web; a opção antiga de ranking no terminal não mudou.

Testes: `python -m unittest test_semantic test_api test_cripper -q` no ambiente Python com dependências. 14 testes passaram no ambiente de desenvolvimento, com Ollama simulado. Compilação frontend e teste real do modelo pendentes no Windows.
