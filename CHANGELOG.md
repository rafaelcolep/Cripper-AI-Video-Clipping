# Histórico de versões

## 0.9
- Biblioteca agrupada por vídeo original, busca textual, filtros por nota, fonte e categoria solicitada, ordenação e seleção múltipla.
- Metadados persistidos em JSON; notas e temas existentes recuperados de clips.json. Títulos ausentes podem ser editados localmente.
- Exclusão permanente restrita aos MP4 reconhecidos, com confirmação e bloqueio durante tarefa ativa; cache preservado.
- Notas editoriais não representam probabilidades reais de viralização.

## 0.8
- Seleção inteligente experimental no fluxo web/audio via Qwen3 4B Instruct, lotes pequenos, notas e justificativas estruturadas, categorias, cache e limiar mínimo.
- Falhas da IA são explícitas; não há fallback silencioso neste modo. Seleção rápida preservada.
- 14 testes Python passaram, incluindo respostas simuladas do Ollama; posteriormente a interface e a análise com o modelo real foram observadas no Windows. A qualidade dos cortes continua em avaliação.

## 0.7
- Interface React/TypeScript local, formulário de geração, acompanhamento de transcrição e biblioteca de clipes.
- Compilação e geração via navegador validadas no Windows.

## 0.6
- API REST local com FastAPI, uma tarefa por vez, histórico em memória e logs.

## 0.5
- Preset viral amarelo por palavra e branco opcional, recorte central padrão, margem de legenda maior.
- Rastreamento experimental de rosto dominante opcional, com fallback.
- Teste de encoder NVENC e fallback CPU. Preferência H.264/FPS menor e argumentos de threads na extração parcial (validação remota pendente).
- Penalidades heurísticas de publicidade e fragmentação; ranking Ollama opcional.
- Menu de armazenamento para excluir somente MP4 de cortes reconhecidos.
- Cache 0.4.1 preservado; dependências corrigidas; documentação e testes.

## 0.4.1
- Progresso da transcrição e salvamento em blocos de 10 min, retomada parcial e áudio preservado durante transcrição.
- Diagnóstico de erros. No Windows, incompatibilidade PyAV 19 (metadata_errors); 18.1.0 funcionou mas foi retirada por corrupção de memória, substituída por 18.1.1. Teste de transcrição e fluxo longo concluídos.

## 0.4
- Perfis de desempenho, processamento de VODs longos por áudio, download parcial dos trechos e cache.

## 0.3
- Menu de criadores sob demanda; nenhuma consulta sem seleção.

## 0.2 e anteriores
- Motor de clipes locais, Whisper, legendas ASS, FFmpeg, scripts Windows; ClipHunter com consultas e importação autorizada.
