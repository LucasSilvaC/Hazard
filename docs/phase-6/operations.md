# Apresentação local — empacotamento e operação

O destino definido para esta janela é **apenas local**. O pacote executa frontend
Angular compilado, API Go compilada, worker Python e PostgreSQL no mesmo computador.
Não houve publicação, alteração de acesso ou implantação em provedor externo.
A execução usa exclusivamente `deterministic.v1`, com classificação por regras e
valores financeiros fictícios. Não demonstra inferência ou qualidade de um modelo.

## Recursos existentes e decisão

A auditoria encontrou Docker Compose para PostgreSQL 18 com volume persistente,
migrações transacionais idempotentes 001–004, locks Python, package-lock Angular,
Go modules e API que deliberadamente aceita somente IP de loopback. Não encontrou
um destino remoto configurado ou necessidade de Kubernetes, Terraform, gateway
externo ou outro banco. Nenhum desses componentes foi introduzido.

O [operador local](../../infra/presentation/presentation.py) reutiliza o Compose
da fase 4. Um supervisor Python inicia binário Go e worker diretamente no host;
serve o build de produção Angular e encaminha `/v1/` e `/healthz` para a API local.
Isso preserva o limite de rede da API e elimina dependência do dev server Angular
durante a apresentação. O servidor é restrito à apresentação local, sem TLS,
autenticação, autorização entre usuários ou garantia de operação de produção.

O empacotamento adiciona ao HTML da release, fora do Angular e sem alterar os
fontes da interface, o aviso visível: “Apresentação sintética · provedor
determinístico · valores fictícios · sem aprovação operacional”. O aviso fica
no fluxo normal do documento e não cobre os controles. Os valores registrados
nos painéis de AI Operations continuam sendo telemetria fictícia desse perfil.

Os serviços vinculam somente `127.0.0.1`. O proxy valida `Host`, bloqueia `Origin`
estrangeira, não encaminha cookies ou cabeçalhos de autenticação, limita os corpos
e nega diretórios e acesso fora da raiz estática. Não exponha suas portas por túnel
ou redirecionamento. Qualquer destino externo exige outra decisão de acesso.

## Preparação e instalação limpa

Pré-requisitos: Docker com Compose, Go compatível com `apps/api/go.mod`, Node 24
com npm, Python 3.14 e acesso aos registros de dependências para a instalação.
Não são necessárias credenciais de modelos ou serviços pagos. Os locks existentes
são reutilizados; não há instalação editável ou leitura do corpus ASRS no pacote.

Na raiz do repositório, PowerShell:

```powershell
$python = (Resolve-Path apps/ai-worker/.venv/Scripts/python.exe).Path
$operator = 'infra/presentation/presentation.py'
$config = 'infra/presentation/presentation.example.json'
& $python $operator --config $config build --release local-001
& $python $operator --config $config verify --release local-001
& $python $operator --config $config prepare --release local-001
& $python $operator --config $config start --release local-001
```

Para bootstrap sem o venv do worker, use o Python 3.14 instalado em `$python`.
O operador em si usa apenas a biblioteca padrão. `prepare` cria um venv separado
por release, instala os dois locks completos e o lock de plataforma com
`--no-deps` e executa `pip check`. O lock adicional fixa `tzdata==2026.6` somente
em Windows, dependência condicional declarada pelo Psycopg. A instalação limpa
identificou sua ausência nos locks históricos; eles permanecem preservados.
O worker importa a cópia empacotada por `PYTHONPATH`, sem depender do checkout.
`build` executa `npm ci`, build Angular e build Go antes de produzir o pacote.
Não apaga o venv nem `node_modules` do projeto como parte da instalação limpa.

O comando recusa sobrescrever uma release. O diretório padrão é
`apps/ai-worker/.runtime/presentation/`, ignorado pelo Git, com:

| Caminho | Conteúdo |
| --- | --- |
| `releases/<id>/` | Binário Go, frontend compilado, fontes Python congelados na release, locks, migrações, Compose e operador |
| `releases/<id>/release.json` | Revisão Git, estado sujo registrado, versões das ferramentas, plataforma e SHA-256 de cada arquivo empacotado |
| `environments/<id>/` | Venv independente da release |
| `logs/<project>-<timestamp>/` | `api.log` e `worker.log`, preservados entre execuções |
| `run/<project>/` | Lock da instância e solicitação local de parada |
| `backups/` | Dumps PostgreSQL e arquivos `.partial` se o backup falhar |

O manifesto captura o conteúdo efetivamente empacotado, inclusive alterações locais
preexistentes. Hashes verificam integridade local, não assinatura ou origem confiável.
O pacote Go e o venv pertencem à plataforma em que foram construídos; não são uma
imagem portável entre Windows e Linux. Refaça a construção no host de destino.

## Configuração por ambiente

O [exemplo de configuração](../../infra/presentation/presentation.example.json)
contém somente `project`, `web_port`, `api_port` e `postgres_port`. Copie-o para
um arquivo local para cada ambiente. Nomes de projeto precisam começar por
`hazard-presentation`; três portas devem ser distintas, entre 1024 e 65535.
O exemplo usa web **8180**, API **8181**, PostgreSQL **55460**. Acesse
`http://127.0.0.1:8180`.

O banco usa as credenciais públicas `hazard:hazard` já existentes no Compose,
adequadas exclusivamente para dados sintéticos locais. A URL de banco é formada
com loopback e a porta configurada. Não há interpolação de uma URL remota.
O supervisor fixa o perfil determinístico, independentemente do perfil presente
no shell. Variáveis de inferência Ollama herdadas não ativam inferência nesse perfil.

`--runtime <diretório>` permite separar os artefatos de outro ensaio. Use a mesma
opção em todos os comandos de uma instância. Projetos Compose distintos criam
volumes e redes próprios; trocar só a porta mantendo o projeto reutiliza o banco.

## Inicialização, migrações e saúde

`start` verifica todos os hashes, exige o ambiente preparado e portas web/API
livres, inicia PostgreSQL com `up -d --wait`, aplica as migrações empacotadas em
ordem com `psql -X -v ON_ERROR_STOP=1`, aguarda saúde da API e inicia o worker.
As migrações existentes são transacionais e podem ser executadas novamente;
uma falha impede inicializar a apresentação. O operador não modifica os SQLs.

```powershell
Invoke-RestMethod http://127.0.0.1:8180/presentation/health
Invoke-RestMethod http://127.0.0.1:8180/healthz
Invoke-RestMethod http://127.0.0.1:8180/v1/analysis-profiles
```

`/presentation/health` responde 200 somente com API/banco disponíveis e processo
worker vivo. Retorna explicitamente `worker_progress: not_assessed`: liveness não
prova processamento. O roteiro de demonstração comprova o trabalho da fila com
jobs reais. O monitor encerra os demais processos se API ou worker sair.
Um processo vivo, porém bloqueado, exige investigar fila e logs; não há reinício
automático que possa mascarar a falha.

Os logs dos filhos capturam stdout/stderr e o servidor registra os acessos no
terminal do supervisor. Nenhum corpo de relato ou resposta é impresso pelo proxy.
Os resultados e a telemetria persistem no PostgreSQL e são consultáveis por API.
Não há rotação automática dos arquivos: retenha os logs da sessão como evidência
e remova somente arquivos descartáveis identificados, quando não necessários.

## Parada, persistência e retomada

Em outro terminal, com as mesmas variáveis:

```powershell
& $python $operator --config $config stop
& $python $operator --config $config db-down
& $python $operator --config $config start --release local-001
```

Também é possível parar o supervisor com Ctrl+C. Ele termina e aguarda os filhos;
o banco permanece disponível até `db-down`. O `down` padrão preserva o volume.
Novo `start` recupera relatos, jobs, análises, revisões, ledger e cache existentes.
Não há comando do operador que apague o volume.

Evite parar durante uma chamada: a política da fila recupera leases expiradas,
e uma chamada com consumo indeterminado mantém a reserva de orçamento, como na
fase 4. Não limpe reservas manualmente para forçar reenvio. Se o supervisor for
morto sem executar `finally`, confira que seus filhos e portas foram encerrados
antes de remover manualmente `run/<project>/instance.lock`. O lock impede uma
segunda instância e o operador nunca mata um PID recuperado desse arquivo.

## Backup, recuperação e rollback

Com o PostgreSQL em execução:

```powershell
& $python $operator --config $config backup --release local-001
```

O dump binário usa `pg_dump -Fc`; somente uma execução bem-sucedida recebe extensão
`.dump`. Inspecione-o com `pg_restore --list`. Prove a recuperação em outro banco
descartável antes de confiar no backup. Para restaurar um arquivo no banco vazio
`hazard_restore` criado exclusivamente para o ensaio:

```powershell
$env:HAZARD_PG_PORT = '55460'
$compose = @('compose', '-p', 'hazard-presentation', '-f', 'infra/docker/compose.phase4.yaml')
docker @compose exec -T postgres createdb -U hazard hazard_restore
$dump = (Resolve-Path 'apps/ai-worker/.runtime/presentation/backups/<arquivo>.dump').Path
docker @compose cp $dump postgres:/tmp/presentation-restore.dump
docker @compose exec -T postgres pg_restore --exit-on-error --no-owner -U hazard -d hazard_restore /tmp/presentation-restore.dump
docker @compose exec -T postgres psql -X -v ON_ERROR_STOP=1 -U hazard -d hazard_restore -c 'SELECT count(*) FROM reports; SELECT count(*) FROM analyses; SELECT count(*) FROM human_reviews;'
docker @compose exec -T postgres dropdb -U hazard hazard_restore
docker @compose exec -T postgres rm /tmp/presentation-restore.dump
```

Confirme na base recuperada as contagens e conteúdos esperados do ensaio.
O banco `hazard_restore` deve ser novo e descartável; não substitua um banco
existente com esses comandos. `--clean` não é necessário em uma base vazia.

Para atualizar, preserve a release anterior, faça backup, construa e prepare
`local-002`, execute `stop` e então `start --release local-002`. Para rollback,
pare novamente e inicie `local-001`; hashes e código da release anterior são
reutilizados. As releases desta entrega usam as mesmas migrações 001–004 e não
exigem downgrade de schema. Antes de um rollback entre futuras versões, compare
os hashes de migrações e a compatibilidade do código: não aplique SQL de downgrade
inventado nem restaure um backup por cima dos dados posteriores à atualização.

Na limpeza de um ensaio exclusivamente descartável, primeiro encerre os processos,
feche o navegador e use `docker compose -p <projeto-exato> -f
infra/docker/compose.phase4.yaml down --volumes --remove-orphans` somente após
confirmar que o projeto e o volume são os criados para aquele ensaio. Esse comando
é intencionalmente ausente do operador para preservar uma apresentação reutilizável.

## Evidência e limites

Os testes [test_presentation_ops.py](../../tests/ci/test_presentation_ops.py)
exercitam configuração restrita, hashes e inventário adulterados, travessia de
caminho, fallback SPA, proxy de importação, saúde e restrição de Host/Origin
usando servidores HTTP reais descartáveis. O registro consolidado de construção,
instalação limpa, persistência, backup/restore, rollback, navegador e limpeza fica
em [execution.md](execution.md). O resultado não representa prontidão operacional.
