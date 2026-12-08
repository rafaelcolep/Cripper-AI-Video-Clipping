# Cripper Studio v0.7.1 — beta local

Requer v0.5 e v0.6 já extraídas, Node.js/npm e FastAPI/Uvicorn no ambiente virtual existente. 

No PowerShell, na raiz do Cripper (encerre o servidor anterior com Ctrl+C antes de iniciar o novo):

```powershell
cd frontend
npm.cmd install
npm.cmd run build
cd ..
.\.venv\Scripts\python.exe -m uvicorn webapp:app --host 127.0.0.1 --port 8000
```

Abra http://127.0.0.1:8000/ . A documentação permanece em /docs. Não exponha a porta à rede. Use um único worker. A instalação das dependências npm requer conexão com a internet.

A tela oferece criação de clipes, logs e progresso de transcrição, e biblioteca MP4 com reprodução/download. Só uma tarefa por vez; não feche o servidor durante uma operação. O histórico é em memória. Os arquivos e caches continuam no disco. A porcentagem corresponde à transcrição, não à renderização. O enquadramento manual oferece foco fixo na esquerda ou direita e tela dividida (metade esquerda acima, direita abaixo). Não identifica quem está falando. O rastreamento é experimental; GPU depende do ambiente. Confirme autorização de uso antes de gerar clipes.

Interface em React/TypeScript e CSS responsivo próprio (Tailwind ficou para uma etapa posterior). A interface v0.7 foi compilada e executada no Windows. O servidor reaproveita as restrições da API existente. O endpoint de mídia serve apenas clipes reconhecidos pelo módulo storage, sem permitir caminhos arbitrários.
