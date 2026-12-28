# Continuação real da fase 3 — 27/12/2026

Atualização posterior: o usuário autorizou um subagente científico para o
objetivo de aprendizado. Entregues [parecer](ai-specialist-review-v1.md),
54 casos/216 notas e [concordância IA–IA](ai-agreement-v1.md), reproduzida e
auditada. 354 testes passaram. A chamada única concluiu 418/418;
macro F1 0,016712, 24 publicações, 394 revisões e zero falhas técnicas.
O grafo controlado continua em execução; seu resultado é parcial até 418.

**Fase aberta.** O experimento [phase3-local.v1](experiment-local-v1.md) usa
418 consultas de calibração; os 417 casos finais permanecem reservados.
Não há julgamentos humanos nem juiz calibrado.

## Execução

- Baseline de validação antes das alterações: 262 testes em 16,87 s.
- Adaptador de chamada única, sem recuperação/retry/correção, identidade própria:
  TDD, oito testes. Nenhuma alteração de `hazard_worker` congelado.
- Juiz local: tarefa v2 vincula análise completa, vizinhos e exclusões; payload
  sem identidades externas. TDD, 15 testes.
- Pacote humano cego: 54 análises reais v3, 18 para ajuste/36 confirmação sem
  grupos compartilhados; fatores e 1.080 pares de relevância aguardam anotação.
- Protocolo JSON registrado antes das chamadas: 418 referências, sete classes,
  hashes, cópias exatas de baseline/v3/configuração, preços locais e cache vazio.
- Iniciados os dois braços novos completos e o juiz local. JSONLs retêm todos
  os resultados negativos, correções e falhas. Início não significa conclusão.
- `.env` protegido pelo `.gitignore`, sem ler ou alterar seu conteúdo.

## Evidência verificada

Baseline reproduzido: macro F1 0,3090702813343307, accuracy 188/418.
V3: macro F1 0,017193991690635985, accuracy 7/418, 18 completed/400 revisões.
Não houve ganho contra o baseline. Resultados novos parciais não sustentam
comparação conclusiva. API local USD 0 não é custo econômico total zero;
hardware/energia/depreciação/embeddings não monetizados. Custo por aceite humano
indisponível, pois não há julgamentos especializados observados.

Preservação: 27 hashes congelados v3 coincidem; verificador histórico confirmou
16 arquivos protegidos, dez fontes do baseline, JSONLs v1/v2, cinco ADRs Proposed,
índice íntegro 1.254 × 384, sem embedding. Protocolo novo acompanha 48 arquivos
protegidos e quatro fontes. Evidências em `.runtime/phase3-local-v1/`.

Validação após os adaptadores: **285 testes passaram em 23,81 s**; Ruff,
compileall e pip check passaram. Testes de orçamento cobrem bloqueio sem saldo,
threads concorrentes, consumo desconhecido e invalidação de cache. Não houve
deploy, migração, chamadas pagas ou exportação de narrativas.

Após corrigir o vínculo de proveniência do relatório com TDD (24 regressões
novas), validação final desta janela: **309 testes passaram em 27,75 s**;
Ruff, compileall e pip check passaram novamente. O relatório recusa configurações
homogêneas divergentes do protocolo, inclusive segmentos de retomada.
Os links locais da fase3/roadmap também foram conferidos sem referências quebradas.

Com as verificações do relatório do juiz e do pacote adicional concluídas, a
última regressão integrada passou: **350 testes em 19,53 s**, Ruff, compileall
e pip check. Foram conferidos 80 links locais em 16 documentos, sem quebra.
O relatório do juiz recusa partições/identidades não registradas e só declara
54 tentativas completas quando o conjunto exato corresponde ao pacote congelado.
O gerador adicional recusou os braços reais parciais sem criar pacote incompleto.

## Limitações e revisão

Inventário detalhado de hardware foi registrado após as primeiras chamadas:
HP ZBook Fury G8, i7-11850H (8/16), aproximadamente 32 GiB RAM, RTX A3000 Laptop.
Ollama informou parte do modelo fora da VRAM. O registro prévio tinha somente
Python/plataforma. Não houve escolha de configuração por resultado.
Os dois braços novos e o juiz compartilham servidor: latência inclui contenção;
v3 histórico não é medição contemporânea. Não alegar aceleração causal ou SLA.

A [revisão independente](review-local-v1.md) identificou vínculo fraco dos
formulários v1 e ausência de narrativas vizinhas. Pacote v2 acrescenta manifesto
integral e tarefa v2 vincula análise/suplemento, preservando histórico. O relatório
deve conferir também proveniência dos braços contra os registros anteriores.

## Reprodução

Da raiz, usar a venv existente e destino novo:

```powershell
$env:PYTHONPATH = 'apps/ai-worker;evaluation'
& apps/ai-worker/.venv/Scripts/python.exe apps/ai-worker/scripts/run_local_experiment.py verify
& apps/ai-worker/.venv/Scripts/python.exe apps/ai-worker/scripts/report_experiment.py --directory apps/ai-worker/.runtime/phase3-local-v1 --output apps/ai-worker/.runtime/phase3-reproduced-NEW
```

Script `run_local_experiment.py prepare` já foi executado uma vez; `run --arm budget`
e `run --arm single` iniciaram os lotes. Não iniciar cópias concorrentes do mesmo
braço. `prepare_blinded_reviews.py` gerou o pacote, e `run_local_judge.py` iniciou o juiz.
Fotografias durante escrita usam hash/tamanho do prefixo JSONL completo;
reprodução final exige fontes estáveis e dois relatórios iguais.

## Dependências de fechamento

As [instruções especializadas](human-review-local-v1.md) detalham arquivos,
notas identificadas/justificadas, fatores e relevância necessários. Faltam essas
entradas. Os critérios do piloto foram [aprovados explicitamente](decisions-local-v1.md),
e o usuário informou que ainda não há especialista disponível. Não usar o
juiz para selecionar versões antes de confirmação humana independente.
LiteLLM/Langfuse adiados nesta janela local; ADRs não aceitos. Durabilidade
financeira/API/fila e release permanecem nas fases 4 e 6.

O observador específico do lote foi removido após o fechamento didático. Seus
logs e o último estado registrado permanecem no diretório local do experimento.
Para reproduzir relatórios ou gerar formulários, execute diretamente
`report_experiment.py`, `report_judge_results.py` e
`prepare_comparative_reviews.py`. Confira os parâmetros com `--help`.

O [snapshot da fonte do executor original](local-experiment-source.v1.py.txt)
preserva os bytes verificados pelo hash do protocolo congelado. As verificações
resolvem o caminho antigo para esse snapshot.
