# Cripper — AI Video Clipping

Plataforma full stack de processamento audiovisual local que identifica trechos de vídeos, gera cortes verticais com legendas dinâmicas e classifica seu potencial editorial com IA. Sem dependência de APIs de IA pagas.

## Funcionalidades
- Interface web responsiva em React e TypeScript; API REST em FastAPI.
- Download autorizado de fontes, transcrição Faster-Whisper, cache e extração parcial com yt-dlp/FFmpeg.
- Seleção rápida por heurísticas ou seleção inteligente de candidatos com Ollama/Qwen3 4B Instruct, títulos, notas e justificativas.
- Exportação vertical, legendas brancas ou amarelas dinâmicas; NVENC opcional com fallback CPU; tracking facial experimental.
- Biblioteca agrupada por fonte, filtros, busca, reprodução, download e exclusão com confirmação.

## Arquitetura
```mermaid
flowchart TD
 A[React + TypeScript] --> B[FastAPI]
 B --> C[Motor Python]
 C --> D[Whisper e cache]
 D --> E[Heurísticas / Ollama local]
 E --> F[FFmpeg e legendas]
 F --> G[MP4 e metadados JSON]
 G --> B
```

## Instalação (Windows)
Requisitos: Python 3.12 x64, Node.js/npm, FFmpeg e FFprobe no PATH. Para fontes que exigem JavaScript, o yt-dlp pode precisar de Deno. Para seleção inteligente, instale o Ollama e execute `ollama pull qwen3:4b-instruct`. OpenCV é opcional para rastreamento.

Na raiz do repositório, com Python 3.12 disponível:
```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
cd frontend
npm.cmd install
npm.cmd run build
cd ..
.\.venv\Scripts\python.exe -m uvicorn webapp:app --host 127.0.0.1 --port 8000 --no-access-log
```
Abra http://127.0.0.1:8000. API interativa: http://127.0.0.1:8000/docs. Modo terminal: `.\.venv\Scripts\python.exe menu.py`.

## Testes
```powershell
.\.venv\Scripts\python.exe -m pip install httpx
.\.venv\Scripts\python.exe -m unittest discover -q
```

## Evolução técnica
O projeto começou como um protótipo de terminal e evoluiu para um sistema web com processamento local e seleção semântica. O histórico de commits foi reconstruído a partir dos arquivos das versões reais, com padronização da nomenclatura e da documentação; as datas dos commits representam a importação, não as datas originais de desenvolvimento.

- [Histórico de versões](CHANGELOG.md)
- [Benchmarks](BENCHMARKS.md)
- [Roadmap](ROADMAP.md)
- [API](API_README.md), [Web](WEB_README.md), [IA](AI_README.md), [Biblioteca](LIBRARY_README.md)

## Limitações
A nota da IA não é uma probabilidade de viralização; a seleção analisa candidatos pré-selecionados e pode descartar bons momentos ou aprovar trechos incompletos. Não há rastreamento confiável do falante nem garantia de aceleração por GPU. A API é destinada apenas ao uso local, sem auditoria de segurança para exposição à internet. Twitch/Kick e outros ambientes ainda precisam de validação. Use somente mídia e fontes com permissões adequadas. Nenhum conteúdo de terceiros é distribuído neste repositório.
