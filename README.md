# Cripper — MVP 0.2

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
- Vídeos sem fala podem não gerar clipes. As renderizações são armazenadas em subpastas distintas.
- Sem download automático, agendamento, API de redes sociais ou painel de aprovação.
- Revise legendas, enquadramento, contexto, direitos e qualidade antes de publicar.

## Versao 0.2

- `configurar.bat`: cria o ambiente Python e instala dependencias (Python 3.12 e FFmpeg ja devem estar instalados).
- `gerar_clipes.bat`: gera ate 3 cortes de cerca de 35 segundos, detecta portugues ou ingles automaticamente.
- `gerar_clipes_longos.bat`: busca cortes de pelo menos 61 segundos, alvo de 70 segundos; a elegibilidade para monetizacao nao e garantida.
- Os dois modos reutilizam a transcricao se o arquivo, modelo e idioma configurado forem iguais. Cada renderizacao vai para uma nova subpasta com data e hora.
- `clips.json` inclui idioma detectado, duracao e estado de revisao. Nao traduz, nao dubla e nao publica automaticamente.
- Os BATs devem ser executados localmente, sem permissao de administrador. Revise o codigo e use apenas videos autorizados. O primeiro download do modelo e a instalacao de dependencias exigem internet.
- Para o modo longo, use material com pelo menos 2 minutos de fala continua; o sistema pode retornar zero cortes se nao houver intervalos adequados.
