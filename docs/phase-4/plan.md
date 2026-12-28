# Fase 4 — plano técnico

**Status:** proposta para aprovação junto da [especificação](spec.md).

## Contratos e identidade

OpenAPI 3.1 em `contracts/openapi/` e `analysis-job.v1` em
`contracts/schemas/` referenciam os schemas v1 existentes. O JSON do job
reservado vincula `job_id`, a referência do perfil de execução e o
`analysis-input.v1` completo. A reserva também devolve seu número de tentativa
e expiração ao worker.

| Operação | Comportamento proposto |
| --- | --- |
| `POST /v1/imports/asrs` | Importa um registro projetado de uma exportação ASRS, com ACN, referência da exportação e entrada v1. A API valida os bytes UTF-8 decodificados e o hash antes de gravar. Retorna 201 quando cria a versão, 200 na repetição e 409 se a mesma identidade for reutilizada com dados incompatíveis. |
| `POST /v1/reports/{report_id}/analysis-jobs` | Agenda a versão da narrativa e o perfil solicitados. Retorna 202 para um job novo e 200 com o mesmo job para uma repetição, inclusive após o término. Relato, versão ou perfil desconhecido retorna 404. |
| `GET /v1/analysis-jobs/{job_id}` | Retorna estado, contagem e limite de tentativas, datas, código operacional de falha e versão publicada quando existir. |
| `GET /v1/reports/{report_id}/analyses/{analysis_version}` | Retorna a versão pedida em um envelope com a referência do job e o `analysis-result.v1`. A versão é o `execution_id` do worker e o resultado só é acessível no seu relato. |

O corpo da importação contém um relato por chamada. O ACN identifica a origem.
`report_id` tem vínculo estável e exclusivo com o ACN importado, e
`(report_id, narrative_version)` identifica o texto, o grupo recebido e a
proveniência daquela versão. Uma nova versão explícita preserva a anterior.
O exemplo local mostra a projeção do identificador, da narrativa e do grupo.
Rótulos históricos e sinopses ficam no corpus de avaliação.

A chave natural do job é `(report_id, narrative_version, profile_id)`.
O perfil é imutável e versionado, com configuração da execução, da fila e de
custos verificada pelo worker. O agendamento repetido funciona sem uma chave
escolhida pelo cliente. Cada perfil novo exige identificador novo.

## Persistência e processamento

- Go com `net/http` e `pgx` em `apps/api/`. API de demonstração em loopback
  e migrações explícitas em `infra/database/`. O ambiente de validação usa
  PostgreSQL descartável via Compose com porta ligada ao loopback.
- Migrações aditivas e transacionais criam origem, versões da narrativa,
  perfis, jobs, tentativas, análises, orçamento, chamadas e cache. FKs e índices
  únicos protegem origens, versões e agendamentos sob concorrência. A fila tem
  índices parciais para jobs disponíveis e reservas expiradas.
- A API agenda em `queued`. O worker aplica a política persistida pelo backend.
  Em uma transação curta, adquire o job com `FOR UPDATE SKIP LOCKED`, incrementa
  a tentativa e grava a expiração usando o relógio do PostgreSQL. A combinação
  do job e número da tentativa é a identidade da reserva. Ao reservar, o banco
  monta o envelope a partir da versão da narrativa já persistida.
- `running` termina em `succeeded` quando o motor retorna `completed` ou
  `review_required`. Uma falha transitória com tentativas disponíveis volta a
  `queued` com atraso curto. Falha permanente ou esgotamento levam a `failed`.
  A expiração fecha a tentativa anterior e permite nova reserva ou marca a
  falha terminal. O perfil local propõe três tentativas e uma reserva fixa
  dimensionada para o timeout e o número máximo de chamadas do grafo.
- Finalização confere estado, tentativa e expiração no banco, inclusive se a
  reserva ainda não foi retomada. Gravação da análise imutável, conclusão da
  tentativa e atualização do job são atômicas. Uma versão publicada por job.
  A trilha técnica fica na tentativa, com códigos operacionais para consulta.
- Python usa `psycopg` em um adaptador de fila separado de `hazard_worker` e
  preserva a execução via `AnalysisEngine`. O perfil determinístico usa
  recuperação vazia com metadados explícitos. O perfil de inferência local usa
  o adaptador Ollama existente com configuração fixada e pode usar o índice de
  desenvolvimento já verificado. As chamadas ficam fora das transações.

## Orçamento compartilhado e cache

- Um orçamento explícito por perfil e ambiente local é compartilhado por todos
  os workers daquele perfil. A reserva transacional de cada chamada registra
  tentativa, cap, modelo, versão de preços e chave antes de chamar o provedor.
  A gravação do uso conhecido e de uma resposta mecanicamente válida no cache
  ocorre em transação própria, vinculada à reserva vigente do job.
  Operações que precisam bloquear job e orçamento seguem essa ordem, e a
  linha do orçamento serializa a verificação de saldo entre workers.
- A chave do cache inclui a entrada exata, contexto recuperado, dados da
  correção quando aplicável, prompt, grafo, modelo, parâmetros e versões da
  configuração. Uma chamada pendente impede um segundo envio da mesma chave.
  Um acerto de cache reutiliza a resposta validada sem novo consumo. A correção
  e a revisão continuam a cargo do motor.
- Falha após preparar o envio e antes da confirmação deixa consumo
  indeterminado. A recuperação marca a chamada como `unknown`, mantém o cap
  comprometido e impede reenvio automático da mesma chave. A reconciliação
  depende de evidência do provedor. O perfil determinístico não precisa de
  chamada externa. Orçamento esgotado encaminha a análise à revisão.
- Conteúdo derivado da narrativa pode existir no resultado e no cache local.
  Logs e registros de custo carregam identificadores, códigos e medidas.
  Os dados locais ficam na base descartável da demonstração. Retenção de
  produção e política de reconciliação seguem como decisões futuras.

## Ordem de entrega e validação

1. Fechar contratos e invariantes SQL. Aplicar as migrações a PostgreSQL vazio.
2. Em paralelo, implementar API Go e adaptador de execução Python a partir do
   contrato acordado, em diretórios separados.
3. Exercitar a API e dois processos do worker contra a mesma base descartável.
   Verificar replay de importação e agendamento, conflitos, reservas disjuntas,
   retomada por expiração, limite de tentativas, finalização vencida antes e
   depois da retomada e isolamento de versões.
4. Simular queda após a resposta do provedor e antes da gravação. Conferir
   reserva financeira retida e ausência de reenvio. Simular também queda após
   cache confirmado para verificar retomada sem segunda cobrança.
5. Verificar os contratos e reexecutar os testes do worker. Registrar comandos,
   resultados e cobertura do critério de saída no roadmap.

O plano aplica o [ADR 0002](../adr/adr-0002-fila-e-busca-no-postgresql.md)
ao fluxo local. O aceite dos ADRs existentes é uma decisão separada.
