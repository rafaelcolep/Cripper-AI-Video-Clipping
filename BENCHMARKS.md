# Benchmarks — 7 de dezembro de 2026

Dados relatados pelo usuário a partir do terminal do Windows, não ensaios controlados independentes.

| Ambiente | Valor |
|---|---|
| CPU | AMD Ryzen 5 5500 |
| GPU | GTX 1050 Ti (não usada na transcrição) |
| RAM instalada | 16 GB |
| Python | 3.12.10 |
| FFmpeg | 9.1 full build |
| Faster Whisper | 1.2.1 |
| PyAV | 18.1.1 |
| yt-dlp | 2026.12.06 |
| Modelo | base INT8, 4 threads CPU, VAD, beam size 1 |
| Versão | 0.4.1 |

Fonte de teste: podcast de 02:18:23.82 (aprox. 138,4 min), obtido em modo áudio separado.

| Medição | Resultado |
|---|---|
| Download áudio | 119,63 MiB em 6 s na execução relatada |
| Progresso intermediário | 92,4 min / 9,7 min de sessão |
| Velocidade intermediária | 9,5x |
| Última medição antes do fim | 135,1 min / 16,1 min (~8,4x) |
| Conclusão | 100%, último bloco salvo; tempo final exato não registrado |
| Cortes solicitados | 5, aproximadamente 35 s cada |
| Extração do quinto trecho | 35,38 s de mídia; 26,43 s de FFmpeg, 9,25 MiB em 28 s no log yt-dlp |
| Teste adicional de crop | 35 s de mídia; 24,71 s de FFmpeg, 9,11 MiB em 26 s no log yt-dlp |
| Cache | Reutilização observada no teste adicional, sem repetir transcrição |
| Validação visual | Crop 9:16 em screenshot; usuário confirmou áudio e legendas sincronizados |
| API de IA paga | Nenhuma nesta execução |

Não medimos pico de CPU, RAM, energia, tempo final total, qualidade objetiva de legendas nem transferência de rede completa. Não extrapolar como garantia para outros computadores. O FFmpeg intermediário usava 18 threads no log, motivando tentativa de limitação na v0.5.

## v0.5

Testes locais: renderização curta H.264/AAC 1080x1920; destaques ASS com tempos por palavra; fallback CPU sem GPU; detecção facial e recorte em amostra curta. NVENC real, Ollama e extração remota da nova versão ainda não validados.

## v0.8 — IA local
No Windows, Qwen3 4B Thinking gerou 150 tokens em 11,68 s (13,3 tokens/s), sem concluir a resposta. Qwen3 4B Instruct retornou classificação coerente em teste curto, sem medição de tempo. A integração real posterior exibiu notas, títulos e justificativas na interface. Isso não comprova qualidade objetiva nem velocidade em todas as fontes.
