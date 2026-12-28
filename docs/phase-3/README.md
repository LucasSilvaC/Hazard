# Fase 3 — avaliações e operações locais

**Entregue e encerrada para aprendizado em 28/12/2026**, por decisão do usuário.
O [registro de fechamento](completion.md) detalha as entregas e as evidências de
pesquisa pendentes. As seções abaixo descrevem o histórico do piloto.

O usuário autorizou uma [revisão técnica por subagente de IA para aprendizado](ai-validation-learning-v1.md).
Ela usa fundamentação científica, notas próprias e comparação IA–IA separada;
a identidade dos avaliadores e as limitações permanecem explícitas.
Entregues o [parecer do subagente](ai-specialist-review-v1.md) e a
[comparação IA–IA](ai-agreement-v1.md): 54 análises, 216 notas, processo didático
favorável com ressalvas; critérios de concordância do juiz não demonstrados.

## Continuação real — phase3-local.v1

O [registro de continuação](continuation-local-v1.md) documenta protocolo registrado,
dois braços reais em execução, juiz local e pacote humano cego pronto.
As [instruções humanas](human-review-local-v1.md) especificam a entrada pendente.
Critérios do piloto [aprovados](decisions-local-v1.md); especialista indisponível.
O [relatório comparativo](benchmark-local-v1.md) identifica quantos resultados
foram recebidos; durante a execução, é uma fotografia parcial dos novos braços.
O restante desta página conserva o histórico da infraestrutura independente.

## Atualização de situação — 27/12/2026

A fase 2 foi **encerrada para pesquisa**, com revisão independente favorável com
ressalvas. O v3 processou 418/418 relatos: 18 publicações (4,31%), 400 revisões e
zero falhas técnicas. Macro F1 0,017194, inferior ao baseline 0,309070; accuracy
7/418. Isso demonstra funcionamento limitado, sem aprovação operacional.
A [auditoria final](../phase-2/review-functional-v3-final.md) conferiu resultados,
métricas e preservação. Os 417 relatos do teste final continuam reservados e os
cinco ADRs continuam Proposed.

O fechamento/auditoria do v3 deixou de ser dependência pendente. A fase 3 permanece
aberta: falta executar o protocolo comparativo, obter avaliações especializadas e
confirmar a calibração do juiz. O [checklist de fechamento](completion.md) separa
essas entregas das responsabilidades da fase 4. Esta atualização documental não
registra nova execução, autorização de gasto ou aceite de ADR.

Implementação independente do fechamento da fase 2, autorizada em 26/12/2026.
O [plano](plan.md) delimita a entrega. O pacote
[`hazard_ops`](../../apps/ai-worker/hazard_ops/) acrescenta ferramentas locais sem
alterar os fontes, contratos ou a configuração congelados do experimento v3.

[Escopo](spec.md), [entregas](tasks.md) e [validação executada](execution.md):
262 testes passaram, dez comandos de CLI foram exercitados e os hashes
congelados foram preservados.

## O que está disponível

| Superfície | Comportamento |
| --- | --- |
| `evaluate` | Revalida identidade e evidência; macro F1, métricas por classe, matriz e cobertura nas sete classes, incluindo ausências como erro |
| `telemetry` | Exporta eventos sem conteúdo livre, tokens conhecidos, lacunas, latências e configurações por hash |
| `cost` | Aplica tabela de preços explícita; distingue subtotal conhecido de total indisponível; identifica moeda, versão e escopo |
| `compare` | Compara relatórios da mesma coorte; confere execuções, estados e configuração dos anexos de telemetria e custo |
| `review-template` | Prepara formulários locais vinculados à narrativa, execução, configuração e rubrica |
| `judge-template` | Prepara tarefas do juiz sem credenciais, respostas brutas ou rótulos de referência; não chama modelos |
| `agreement` | Mede cobertura pareada, matriz, concordância exata e kappa por dimensão; não declara o juiz calibrado |
| `factor-score` | Precisão, revocação e F1 por correspondência exata de fatores anotados externamente |
| `retrieval-score` | Recall@K com julgamentos explícitos, exclusões e consultas ausentes no denominador |
| `demo` | Exercita o grafo com cliente sintético, revisão, falha técnica, reserva de orçamento e bloqueio sem saldo |

As ferramentas não abrem o corpus ASRS nem o teste reservado. Avaliam somente os
arquivos explicitamente fornecidos. Formulários e tarefas do juiz contêm narrativas
e devem permanecer no diretório local de trabalho; são diferentes da telemetria
sem conteúdo livre. Não envie formulários a um serviço externo implicitamente.

## Executar

Use o ambiente já instalado do worker. Execute a partir de `apps/ai-worker/`, ou
inclua esse diretório no `PYTHONPATH`. O pacote é executado diretamente da árvore;
o `pyproject.toml` congelado da fase 2 não foi alterado para instalá-lo.

```powershell
Set-Location apps/ai-worker
& .venv/Scripts/python.exe -m hazard_ops --help
& .venv/Scripts/python.exe -m hazard_ops demo --output .runtime/phase3-demo
```

O destino deve ser novo. A demonstração usa três narrativas sintéticas e preços
fictícios. A execução com saldo produz um `completed`, um `review_required` e uma
falha técnica com consumo desconhecido. A execução sem saldo encaminha os três
casos para revisão sem chamar o provedor. O total de custo da primeira execução
fica indisponível; a segunda registra estimativa de inferência zero. Isso verifica
os controles, sem medir qualidade ou custo real do motor.

Para reproduzir os relatórios da demonstração em novos arquivos:

```powershell
& .venv/Scripts/python.exe -m hazard_ops evaluate --requests .runtime/phase3-demo/requests.json --results .runtime/phase3-demo/results.jsonl --labels .runtime/phase3-demo/labels.json --output .runtime/phase3-demo/evaluation-reproduced.json
& .venv/Scripts/python.exe -m hazard_ops telemetry --results .runtime/phase3-demo/results.jsonl --output .runtime/phase3-demo/telemetry-reproduced.json
& .venv/Scripts/python.exe -m hazard_ops cost --telemetry .runtime/phase3-demo/telemetry.json --prices .runtime/phase3-demo/prices.json --output .runtime/phase3-demo/cost-reproduced.json
& .venv/Scripts/python.exe -m hazard_ops compare --runs .runtime/phase3-demo/runs.json --output .runtime/phase3-demo/comparison-reproduced.json
& .venv/Scripts/python.exe -m hazard_ops review-template --requests .runtime/phase3-demo/requests.json --results .runtime/phase3-demo/results.jsonl --output .runtime/phase3-demo/reviews-reproduced.json
& .venv/Scripts/python.exe -m hazard_ops judge-template --forms .runtime/phase3-demo/reviews.json --output .runtime/phase3-demo/judge-tasks-reproduced.json
& .venv/Scripts/python.exe -m hazard_ops agreement --forms .runtime/phase3-demo/reviews.json --human .runtime/phase3-demo/human-ratings.json --judge .runtime/phase3-demo/judge-ratings.json --output .runtime/phase3-demo/agreement-reproduced.json
```

As listas de julgamentos da demonstração ficam vazias: não são avaliações humanas
simuladas apresentadas como reais. O resultado mostra cobertura zero e
`calibration_status=not_established`. A [rubrica](rubric.md) define os formatos.

Relatórios da CLI registram hashes dos arquivos de entrada e dos fontes dos dois
pacotes. O manifesto da demonstração registra os fontes usados. Formulários usam
vínculos próprios de identidade/configuração e permanecem como listas locais.

Entradas de registros usam array JSON ou JSONL. `labels` é um objeto
`report_id -> classe`. Os relatórios recusam identidades divergentes, duplicatas,
evidências inválidas e configurações misturadas. `runs` é um array de objetos com
`name`, `evaluation` e, opcionalmente, `telemetry` e `cost` incorporados. Os anexos
devem pertencer às mesmas execuções e configuração. Não se escolhe vencedor nem
se aplica um limiar de release automaticamente.

## Integrar orçamento em novas execuções

`BudgetedInference` implementa a mesma interface de inferência do worker. Recebe
um cliente, `Budget`, `RateCard`, teto por chamada, namespace e cache opcional.
O namespace identifica grafo, prompt e índice; a chave também inclui narrativa,
identidade, contexto recuperado, feedback e configuração completa do cliente.

```python
from hazard_ops.finops import Budget, BudgetedInference, InferenceCache, OperationsEngine, RateCard
from hazard_worker.graph import AnalysisEngine, GRAPH_VERSION
from hazard_worker.inference import PROMPT_SHA256

prices = RateCard("USD", "fictional-example.v1", "1", "2")
budget = Budget("0.10", "USD")
guarded = BudgetedInference(client, budget, prices, "0.01", {
    "graph_version": GRAPH_VERSION,
    "prompt_sha256": PROMPT_SHA256,
    "index_version": index.metadata["index_sha256"],
}, cache=InferenceCache())
engine = OperationsEngine(AnalysisEngine(guarded, index))
result = engine.run(request)
balance = budget.summary()
```

`client`, `index` e `request` são as dependências fornecidas pelo chamador. Os preços
do exemplo são fictícios. Nenhum adaptador pago foi configurado. O chamador deve
validar as entradas contra as partições autorizadas antes de uma execução real,
como faz a CLI existente do worker. Este exemplo não autoriza executar o lote
congelado com configuração nova.

Cada tentativa, inclusive correção ou retry, precisa reservar saldo antes de
chamar o cliente. Consumo conhecido libera a diferença; desconhecido retém o teto
até conciliação explícita. Ultrapassar o teto informado bloqueia chamadas futuras,
sem desfazer uma cobrança já ocorrida. O teto deve ser um limite conservador
compatível com os limites do provedor; não é um cancelamento remoto garantido.
Valor zero é permitido somente para uma tabela inteiramente gratuita.

O ledger e o cache são locais ao processo. Threads compartilham reserva atômica;
não há coordenação entre processos ou recuperação financeira após queda. O cache
é limitado e serializa operações, incluindo chamadas em andamento. Só armazena
propostas estrutural e literalmente válidas; isso não certifica semântica. Uma
resposta reutilizada continua passando pelos validadores do grafo e registra
tokens faturáveis zero e `cache_hit=true`.

`OperationsEngine` distingue a proveniência com `+budget-local.v1`, preserva o
histórico e transforma interrupção por orçamento em revisão. O motor congelado
continua identificável separadamente. `Budget.cost_per_accepted(count, criterion)`
exige um critério declarado e retorna razão indisponível quando não há aceites ou
há consumo pendente/desconhecido. Não infira aceite humano de `completed`.

## Escopos de medição

Latência é medida nas fronteiras dos nós existentes, sem estimar tempo de
orquestração não instrumentado. Percentis usam interpolação linear sobre essas
observações, não duração de ponta a ponta por relato. Tokens de embeddings não
informados e consumo de falhas não observado não são inventados. O custo é uma
estimativa por tokens e preços informados, não conciliação de fatura; hardware,
energia e embeddings ficam fora desse total.

A telemetria usa hashes de referência e configuração, contagens e campos
enumerados. Não exporta narrativas, respostas, nomes livres de erros, motivos de
revisão ou metadados arbitrários do cliente. Identificadores de execução continuam
presentes para correlação. Relatórios locais detalhados conservam seu escopo de dados.

## O que depende das próximas decisões

- Protocolo e orçamento explícitos para novos experimentos; preços e tolerância
  a regressão aprovados antes de usá-los para release.
- Anotações especializadas de fatores e relevância; julgamentos humanos e
  calibração independente antes de usar um juiz para decidir entre versões.
- Escolha e integração de LiteLLM/Langfuse, credenciais, tratamento de dados e
  implantação. Os ADRs continuam Proposed.
- Ledger/cache persistentes e coordenação entre workers na integração com a fila.

O [protocolo comparativo](protocol.md) prepara a futura comparação. A fase 3
permanece aberta; esta entrega conclui sua parte local independente.
