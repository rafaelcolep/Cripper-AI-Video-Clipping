# Cripper — MVP 0.1

Geração local de clipes verticais com legendas. Use somente vídeos próprios ou com autorização. Não publica nem baixa vídeos da internet.

## Windows (PowerShell)

Recomendado Python 3.11 ou 3.12, 64 bits. Se necessário:

```powershell
winget install --id Python.Python.3.12 -e
winget install --id Gyan.FFmpeg -e
```

Feche e reabra o terminal após instalar. Abra a pasta extraída no VS Code ou no PowerShell:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
ffmpeg -version
```

Coloque um único vídeo MP4, MKV, MOV, WEBM ou AVI na pasta `input`. Para um primeiro teste, use 2–5 minutos de vídeo com fala clara.

```powershell
.\.venv\Scripts\python.exe cripper.py --language pt
```

Na primeira execução, o modelo Whisper base será baixado. A transcrição e renderização rodam na CPU, sem API paga. Para inglês, use `--language en`; omita para detectar automaticamente.

Os clipes MP4 de 1080x1920 e os arquivos JSON ficam em `output/<nome do video>`. O número de clipes é um máximo, não uma garantia. O enquadramento padrão preserva a imagem toda com barras; `--framing crop` preenche a tela cortando as laterais. Ainda não há rastreamento de rosto.

Exemplo:

```powershell
.\.venv\Scripts\python.exe cripper.py --clips 5 --seconds 40 --framing crop
```

## Limites desta versão

- Whisper usa IA para transcrição. Seleção de momentos por heurísticas simples de densidade de fala e palavras-chave; não é seleção semântica nem previsão de viralização.
- Legendas em pequenos grupos de palavras, sem animação individual.
- Vídeos sem fala podem não gerar clipes. Os arquivos de saída com os mesmos nomes podem ser sobrescritos em novas execuções.
- Sem download automático, agendamento, API de redes sociais ou painel de aprovação.
- Revise legendas, enquadramento, contexto, direitos e qualidade antes de publicar.
