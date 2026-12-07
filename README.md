# Cripper Studio — v0.8

Aplicação web local em React/TypeScript com API FastAPI e motor Python. Para iniciar a interface atual, consulte [WEB_README.md](WEB_README.md). A v0.8 inclui seleção inteligente experimental via Ollama local; consulte [AI_README.md](AI_README.md).

## Motor v0.5 — documentação de referência

Aplicação Python para gerar cortes verticais legendados sob demanda, com fontes próprias ou autorizadas. Não há monitoramento automático, publicação nem promessa de monetização. Use downloads permitidos pela fonte; autorização autoral não garante elegibilidade nas redes.

## Atualizar uma instalação existente (Windows)

Feche os menus, extraia a atualização sobre a pasta existente e substitua os scripts e documentação. Não apague `.venv`, `input`, `output` ou `criadores.json`. A assinatura do cache de áudio/transcrição da v0.4.1 permanece igual. A atualização inclui as versões de Faster Whisper/PyAV já corrigidas no Windows; não reinstale se estiverem funcionando.

```powershell
# Execute na raiz da instalação existente.
.\.venv\Scripts\python.exe -X faulthandler -u menu.py
```

Para instalação nova: Python 3.12 x64, FFmpeg/FFprobe no PATH. Crie `.venv` com o Python 3.12, instale `requirements.txt` usando `.venv\Scripts\python.exe -m pip install -r requirements.txt`. O yt-dlp depende da compatibilidade das fontes e pode exigir Deno para YouTube. O modelo Whisper é baixado no primeiro uso.

## Uso

Selecione um criador e uma URL de vídeo gravado, confirme permissão, escolha modo de análise de áudio, número/duração dos cortes e opções de edição. O perfil Equilibrado usa Whisper base INT8, 4 threads, exportação 1080x1920 a 30 fps. Pressione Enter nas novas perguntas para recorte central, legendas amarelas dinâmicas, encoder automático e seleção por heurística.

- **Legenda viral:** frases curtas em caixa alta, texto branco, palavra em reprodução amarela, contorno escuro e margem inferior maior. Preset branco também disponível.
- **Enquadramento:** central 9:16 (padrão), fit (barras) ou rastreamento experimental do rosto dominante. Não identifica quem está falando. Rastreamento exige OpenCV opcional; se indisponível ou nenhum rosto detectado, usa recorte central.
- **Encoder automático:** testa H.264 NVENC e usa CPU quando indisponível ou quando a renderização na GPU falha. Somente a codificação final é acelerada; filtros, transcrição e extração continuam na CPU. Downloads parciais preferem H.264/30 fps com fallback para formatos disponíveis, podendo ter resolução inferior à de exportação.
- **Seleção:** heurística com penalidades para termos publicitários, repetições e frases possivelmente incompletas; ainda pode selecionar cortes ruins. Ranking semântico opcional usa um modelo Ollama local instalado e iniciado pelo usuário (não há download nem serviço iniciado pelo Cripper). A IA reclassifica uma lista curta de candidatos, não o podcast inteiro; falhas retornam à heurística. Não prevê viralização.
- **Armazenamento (L):** lista tamanho dos resultados e permite remover exclusivamente os MP4 `clip_NN` de pastas de execução reconhecidas, mediante confirmação. Não remove transcrições, áudio, fontes, modelos ou JSON. A exclusão é permanente; não use enquanto outra execução gera arquivos.

### Teste direto (sem retranscrever a fonte já armazenada)

```powershell
.\.venv\Scripts\python.exe -u longmode.py "https://youtu.be/UrZHvpT37jo" --mode audio --clips 1 --seconds 35 --framing crop --captions viral --encoder auto
```

Use esse link apenas se autorizado. A confirmação final antecede o download/renderização. Mesma URL, modelo e qualidade mantêm o cache v0.4.1. A seleção melhorada pode escolher outro trecho. Não é garantido que o áudio original ainda esteja armazenado: o programa o remove após concluir e salvar a transcrição.

### Módulos opcionais (não necessários para o primeiro teste)

- OpenCV: ` .\.venv\Scripts\python.exe -m pip install opencv-python-headless `; depois selecione rastreamento no menu. Pode alterar dependências NumPy, valide em seu ambiente antes de uso.
- Ollama: instalar separadamente e iniciar localmente um modelo leve de sua preferência. Informar o nome exato no menu. A análise é enviada apenas ao serviço local em `127.0.0.1:11434`; a execução do serviço depende do usuário. Sem teste real de modelo nesta versão.

## Arquitetura

```mermaid
flowchart TD
    A[Menu e cadastro] --> B[Metadados da fonte]
    B --> C{Cache compativel?}
    C -- Nao --> D[Audio separado e Whisper em blocos]
    D --> E[Transcricao JSON incremental]
    C -- Sim --> E
    E --> F[Selecao heuristica / Ollama opcional]
    F --> G[Confirmacao do usuario]
    G --> H[Extracao parcial FFmpeg / yt-dlp]
    H --> I[Crop / tracking opcional + legendas ASS]
    I --> J[H264 CPU ou NVENC + MP4]
```

`menu.py` controla operações; `longmode.py` administra VODs, cache e extração; `cripper.py` seleciona e renderiza; `smartedit.py` integra tracking e ranking opcional e encoder; `storage.py` controla exclusão de clipes; `cliphunter.py` consulta fontes.

Consulte [BENCHMARKS.md](BENCHMARKS.md), [CHANGELOG.md](CHANGELOG.md) e [ROADMAP.md](ROADMAP.md).

## Limites e validação

v0.4.1 executada no Windows do usuário (YouTube, áudio longo, cache, clipes sincronizados e crop). v0.5 testada localmente com FFmpeg em Linux e amostras curtas; não houve execução completa da nova versão em Windows, download remoto real, hardware NVENC real ou modelo Ollama real. Twitch/Kick não foram validados. Não distribua mídia sem autorização. Antes de comercializar, revise licenças de todas as dependências e condições das plataformas.
