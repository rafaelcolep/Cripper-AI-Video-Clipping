# Cripper v0.9 — Smart Library

Atualização incremental para a v0.8. Feche o servidor quando nenhuma tarefa estiver ativa, extraia na raiz existente e substitua os arquivos. Não apague output, .venv ou frontend/node_modules. Nenhuma dependência nova.

```powershell
cd frontend
npm.cmd run build
cd ..
.\.venv\Scripts\python.exe -m uvicorn webapp:app --host 127.0.0.1 --port 8000
```

Abra http://127.0.0.1:8000 e selecione Biblioteca. A lista é agrupada por vídeo original; links comuns do YouTube, Twitch e Kick são normalizados quando possível. Busca inclui título, tema, justificativa e parte da transcrição. A categoria é a solicitada no formulário, não uma classificação automática. Notas 0–100 são avaliações editoriais, não probabilidades. Sem metadados, mostra ausência de nota e tema baseado em trecho da transcrição, se houver. Títulos antigos ausentes podem ser corrigidos com Editar título, ou recuperados quando a mesma fonte for processada novamente. Nenhuma consulta externa é disparada pela biblioteca.

Excluir um clipe, clipes selecionados ou clipes exibidos no grupo exige confirmação e remove permanentemente os MP4 reconhecidos; não remove manifestos, caches ou modelos. Feche players externos se o Windows bloquear a exclusão. Não execute o motor CLI em paralelo com a interface. O servidor bloqueia exclusões enquanto uma tarefa da API está ativa. A seleção múltipla pode incluir clipes fora do filtro corrente; confira a contagem na confirmação.

Metadados: source.json por fonte, clips.json por execução e source_titles.json com títulos editados. Os clipes continuam com nomes internos clip_NN.mp4 para compatibilidade, mas downloads usam o tema. SQLite não foi adicionado.

Testes Python: `python -m unittest test_library test_api test_semantic -v` na instalação completa. Compilação frontend deve ser validada no Windows.

## v0.10 em desenvolvimento — projetos e armazenamento

Na Biblioteca, use **Gerenciar projetos** para consultar o tamanho das pastas de processamento, inclusive quando não restam clipes. Cada pasta corresponde a uma combinação de origem e configuração; um vídeo pode aparecer em mais de uma pasta. A exclusão completa remove somente a pasta selecionada em `output`, incluindo seus clipes, transcrições, metadados internos e caches. Não apaga `input`, modelos de IA nem o arquivo compartilhado de títulos personalizados. A exclusão apenas de clipes continua preservando os caches. As confirmações e a edição de títulos usam diálogos da interface. Projetos com links simbólicos ou junções não são oferecidos para exclusão.
