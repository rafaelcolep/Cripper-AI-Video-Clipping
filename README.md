<div align="center">

# Cripper — AI Video Clipping

**Garimpe os melhores momentos de vídeos longos com inteligência artificial local.**

Plataforma full stack de automação audiovisual que transforma vídeos, podcasts e transmissões em cortes verticais com legendas dinâmicas, análise semântica e uma biblioteca de clipes organizada.

![Versão](https://img.shields.io/badge/vers%C3%A3o-0.9.0-16a34a)
![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-API_REST-009688?logo=fastapi&logoColor=white)
![React](https://img.shields.io/badge/React-19-61DAFB?logo=react&logoColor=black)
![TypeScript](https://img.shields.io/badge/TypeScript-3178C6?logo=typescript&logoColor=white)
![Ollama](https://img.shields.io/badge/Ollama-IA_local-222222?logo=ollama&logoColor=white)
![FFmpeg](https://img.shields.io/badge/FFmpeg-v%C3%ADdeo-007808?logo=ffmpeg&logoColor=white)

[Funcionalidades](#funcionalidades) · [Inteligência artificial](#inteligência-artificial-local) · [Arquitetura](#arquitetura) · [Instalação](#instalação-no-windows) · [Evolução](#evolução-do-projeto)

</div>

## Sobre o projeto

Encontrar momentos interessantes em horas de conteúdo audiovisual exige tempo de revisão, edição e legendagem. O Cripper automatiza parte desse fluxo: transcreve a fala, seleciona candidatos a cortes, avalia seu potencial editorial e renderiza vídeos prontos para revisão em formato vertical.

O diferencial é a arquitetura **local-first**: a transcrição, a inferência dos modelos de IA e a renderização acontecem no computador do usuário. Não há cobrança por tokens de IA nem necessidade de contratar um servidor para utilizar o programa. A importação de fontes remotas e a instalação inicial de dependências e modelos requerem conexão à internet.

O projeto nasceu como um script Python executado no terminal e evoluiu para uma aplicação full stack, explorando integração de modelos de linguagem, processamento multimídia, API REST, desenvolvimento frontend e otimização de recursos computacionais.

## Funcionalidades

| Recurso | Implementação |
| --- | --- |
| Interface web | Dashboard responsivo em React e TypeScript, com acompanhamento de tarefas e logs |
| Importação de fontes | yt-dlp e FFmpeg para fontes autorizadas; fluxo validado com vídeos do YouTube |
| Transcrição automática | Faster-Whisper com processamento em blocos, cache e retomada |
| Seleção rápida | Heurísticas para identificar janelas candidatas a cortes |
| Seleção inteligente | Ollama e Qwen3 4B Instruct para avaliar contexto, relevância e potencial editorial |
| Classificação de cortes | Notas de 0 a 100, títulos e justificativas gerados pela IA |
| Edição audiovisual | Exportação vertical 9:16, legendas Clean ou Viral Yellow e opções de enquadramento |
| Otimização | Download parcial, reaproveitamento de transcrições e cache de avaliações |
| Biblioteca inteligente | Agrupamento por vídeo, pesquisa, filtros, ordenação, reprodução e download |
| Armazenamento | Exclusão individual ou múltipla com confirmação, preservando caches de processamento |

A codificação NVIDIA NVENC com fallback para CPU e o rastreamento facial experimental estão disponíveis como opções, mas ainda exigem validação mais ampla.

## Inteligência artificial local

O Cripper combina dois modelos com responsabilidades distintas:

| Componente | Responsabilidade |
| --- | --- |
| **Faster-Whisper** | Converter áudio em texto e obter marcações temporais para os cortes e as legendas |
| **Ollama + Qwen3 4B Instruct** | Interpretar os trechos candidatos, atribuir notas, sugerir títulos e justificar a avaliação |

A estratégia híbrida reduz o volume de texto enviado ao modelo de linguagem e o custo computacional da inferência. Em vez de enviar um podcast inteiro em uma única requisição, o motor utiliza heurísticas para pré-selecionar até 24 candidatos, processa pequenos lotes e valida as respostas estruturadas em JSON.

```mermaid
flowchart LR
    A[Transcrição com timestamps] --> B[Pré-seleção por heurísticas]
    B --> C[Ollama: Qwen3 4B Instruct]
    C --> D[Validação das respostas JSON]
    D --> E{Nota >= 65?}
    E -->|Sim| F[Classificar e renderizar até o limite solicitado]
    E -->|Não| G[Descartar candidato]
```

A análise utiliza critérios como gancho inicial, coerência, conclusão, relevância e categoria solicitada. Trechos abaixo da nota mínima são descartados, mesmo quando isso resulta em menos clipes do que o usuário solicitou. As avaliações são armazenadas em cache para evitar inferências repetidas.

> A pontuação é uma estimativa editorial experimental, não uma probabilidade estatística nem uma garantia de viralização. O modelo avalia texto de candidatos pré-selecionados, não o conteúdo visual integral do vídeo.

## Arquitetura

```mermaid
flowchart TD
    U[Usuário] --> W[Frontend React + TypeScript]
    W <-->|HTTP / JSON| A[Backend FastAPI]
    A --> P[Motor Python]
    P --> Y[yt-dlp: importação de áudio e trechos]
    Y --> T[Faster-Whisper: transcrição]
    T <--> K[(Cache local)]
    T --> S[Seleção por heurísticas]
    S --> M{Modo de seleção}
    M -->|Rápido| R[Renderização]
    M -->|Inteligente| O[Ollama + Qwen3]
    O --> R
    O <--> K
    R --> F[FFmpeg: vídeo vertical e legendas]
    F --> L[(MP4 e metadados JSON)]
    L --> A
```

O frontend comunica-se com a API REST local, que coordena as tarefas e aciona o motor Python. Os resultados, transcrições e metadados permanecem no disco local. O backend permite uma tarefa de processamento por vez. Na versão atual, a persistência dos metadados utiliza arquivos JSON; o estado das tarefas da API ainda permanece em memória.

## Tecnologias utilizadas

| Camada | Tecnologias |
| --- | --- |
| Frontend | React, TypeScript, Vite e CSS |
| Backend | Python, FastAPI, Uvicorn e API REST |
| Inteligência artificial | Ollama, Qwen3 4B Instruct e Faster-Whisper |
| Processamento audiovisual | FFmpeg, FFprobe, PyAV e yt-dlp |
| Visão computacional | OpenCV (opcional, experimental) |
| Persistência | Sistema de arquivos e JSON |
| Testes | unittest, HTTPX e simulação de respostas do Ollama |
| Versionamento | Git, GitHub e Conventional Commits |

## Instalação no Windows

### Pré-requisitos

- Python 3.12 (64 bits), Node.js e npm.
- FFmpeg e FFprobe disponíveis no PATH.
- Ollama para o modo de seleção inteligente; o modo rápido funciona sem ele.
- Deno, quando necessário para extração de fontes que exigem execução de JavaScript pelo yt-dlp.
- OpenCV, opcional, para o enquadramento por detecção facial.

### 1. Clonar o repositório e configurar o backend

```powershell
git clone https://github.com/rafaelcolep/Cripper-AI-Video-Clipping.git
cd Cripper-AI-Video-Clipping
python --version
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Confirme que `python --version` aponta para Python 3.12 antes de criar o ambiente virtual. Caso existam outras versões no PATH, utilize o caminho do executável Python 3.12.

### 2. Preparar a IA local (opcional)

Instale o [Ollama](https://ollama.com/download), mantenha-o em execução e baixe o modelo:

```powershell
ollama pull qwen3:4b-instruct
ollama list
```

A inferência acontece na API local do Ollama. O modelo exige espaço em disco e memória RAM/VRAM; o desempenho depende do hardware.

### 3. Compilar o frontend

```powershell
cd frontend
npm.cmd ci
npm.cmd run build
cd ..
```

No PowerShell, `npm.cmd` evita o bloqueio de scripts `.ps1` sem alterar a política de execução do Windows.

### 4. Iniciar a aplicação

```powershell
.\.venv\Scripts\python.exe -m uvicorn webapp:app --host 127.0.0.1 --port 8000 --no-access-log
```

- **Cripper Studio:** [http://127.0.0.1:8000](http://127.0.0.1:8000)
- **Documentação interativa da API:** [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)

O modo de terminal continua disponível:

```powershell
.\.venv\Scripts\python.exe menu.py
```

## Como utilizar

1. Abra a interface web e acesse **Criar clipes**.
2. Informe a URL de uma fonte cujo download e reutilização sejam autorizados.
3. Configure a quantidade, duração, resolução, enquadramento e estilo das legendas.
4. Escolha a seleção rápida ou inteligente e, quando disponível, a categoria desejada.
5. Acompanhe o processamento e revise os resultados na biblioteca.
6. Filtre, reproduza, baixe ou exclua os clipes gerados.

Não execute o motor pelo terminal simultaneamente com uma tarefa da interface web.

## Desempenho e validação

Medições registradas durante o desenvolvimento em um computador com **Ryzen 5 5500, GTX 1050 Ti (4 GB) e 16 GB de RAM**:

| Cenário | Resultado observado |
| --- | --- |
| Transcrição de podcast longo, Whisper base INT8 na CPU | 135,1 minutos de áudio processados em 16,1 minutos de sessão (medição intermediária, aproximadamente 8,4× o tempo real) |
| Reutilização de transcrição | Cache reutilizado em novo teste de enquadramento, sem repetir a transcrição |
| Extração parcial de um trecho de 35 segundos | Aproximadamente 26 segundos no log de download/extração em uma execução |
| Seleção com Qwen3 4B Instruct | Títulos, notas e justificativas retornados pela integração local, inclusive em teste com vídeo real |

Os números são observações de desenvolvimento, não ensaios controlados ou garantias de desempenho. A velocidade do modelo Instruct e a qualidade objetiva dos cortes ainda precisam de avaliação comparativa sistemática.

Mais detalhes e configurações: [BENCHMARKS.md](BENCHMARKS.md).

## Testes automatizados

```powershell
.\.venv\Scripts\python.exe -m pip install httpx
.\.venv\Scripts\python.exe -m unittest discover -v
```

A suíte contempla seleção de trechos, legendas, API, avaliação semântica com respostas simuladas e operações da biblioteca. Os testes unitários e de integração não substituem a validação completa da renderização, da inferência real ou do hardware em outras máquinas.

## Evolução do projeto

| Versão | Marco técnico |
| --- | --- |
| v0.1 | Protótipo de geração de cortes em Python pelo terminal |
| v0.2 | Integração e aprimoramento das fontes e do processamento audiovisual |
| v0.3 | Menu interativo, gerenciamento de criadores e perfis de execução |
| v0.4 | Cache de áudio, extração parcial e transcrição de conteúdo longo |
| v0.4.1 | Retomada e progresso incremental da transcrição |
| v0.5 | Legendas dinâmicas, exportação vertical e opções de edição |
| v0.6 | Backend REST com FastAPI |
| v0.7 | Interface web responsiva em React e TypeScript |
| v0.8 | Integração com Ollama e Qwen3 para seleção semântica |
| v0.9 | Biblioteca inteligente, filtros e gerenciamento de armazenamento |

O histórico de commits foi reconstruído a partir dos arquivos reais das versões desenvolvidas anteriormente. As datas dos commits correspondem à importação, não às datas originais de desenvolvimento.

## Próximas etapas

- [ ] Biblioteca organizada em projetos, miniaturas e recuperação de títulos antigos.
- [ ] Aprovação de candidatos antes da renderização e ajuste inteligente dos limites dos cortes.
- [ ] Avaliação comparativa da seleção rápida e semântica.
- [ ] Persistência do histórico em SQLite e cancelamento de tarefas.
- [ ] Validação de NVENC, rastreamento facial e monitoramento de recursos.
- [ ] Integração contínua com GitHub Actions e expansão dos testes.
- [ ] Revisão de segurança, dependências e licenciamento.

## Documentação complementar

| Documento | Conteúdo |
| --- | --- |
| [CHANGELOG.md](CHANGELOG.md) | Histórico de alterações |
| [ROADMAP.md](ROADMAP.md) | Planejamento de desenvolvimento |
| [BENCHMARKS.md](BENCHMARKS.md) | Medições e limitações dos testes de desempenho |
| [API_README.md](API_README.md) | API REST e execução local |
| [WEB_README.md](WEB_README.md) | Interface web |
| [AI_README.md](AI_README.md) | Seleção semântica, parâmetros e cache |
| [LIBRARY_README.md](LIBRARY_README.md) | Biblioteca, metadados e exclusão de arquivos |

## Limitações, segurança e uso responsável

- A seleção inteligente não analisa todos os instantes do vídeo e pode aprovar trechos incompletos ou descartar bons momentos. O ajuste semântico de início e fim ainda não foi implementado.
- O rastreamento facial é experimental e não garante identificação de quem está falando. NVENC depende da GPU, dos drivers e do FFmpeg instalado.
- Fontes como Twitch e Kick ainda precisam de validação mais ampla. A exclusão de clipes é permanente e não remove os caches de áudio e transcrição.
- O serviço é destinado ao uso local, em `127.0.0.1`. Não exponha a API à internet: ainda não foi realizada uma auditoria de segurança para uso público.
- Utilize apenas conteúdos com as permissões necessárias de download, edição e reutilização. Respeite os direitos autorais e os termos das plataformas. Nenhum vídeo de terceiros é distribuído com o código.

A licença do projeto ainda será definida antes da publicação ampla. As dependências e os modelos mantêm suas respectivas licenças.

---

<div align="center">

**Cripper — AI Video Clipping**  
Projeto em desenvolvimento, voltado à engenharia de software, inteligência artificial local e automação audiovisual.

</div>
