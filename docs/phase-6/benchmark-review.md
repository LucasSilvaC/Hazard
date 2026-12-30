# Revisão científica independente — reanálise histórica da fase 6

**Parecer: Sound with caveats — sólido com ressalvas para a decisão negativa
descritiva; não constitui benchmark final independente ou aprovação operacional.**

Revisão por agente de IA independente do produtor dos artefatos, em 30/12/2026,
com a skill `scientific-review`. Não é revisão humana especializada em segurança
operacional. O revisor trabalhou somente em leitura dos fontes e dados; este
parecer é o único arquivo novo sob sua responsabilidade nesta etapa.

Artefatos revisados: [protocolo](benchmark-protocol.md),
[relatório](benchmark.md), [agregados](benchmark-results.json),
[comando de reanálise](../../apps/ai-worker/hazard_ops/final_benchmark.py),
[testes](../../apps/ai-worker/tests/test_ops_final_benchmark.py), avaliadores
reutilizados e [fechamento histórico](../phase-3/completion.md).

Foram aplicados os gates de dados, estatística, ML e avaliação em profundidade
completa, limitados à alegação efetivamente feita: reanálise descritiva de
resultados de calibração já observados para decidir **não promover o motor**.
Itens necessários à validação de uma aplicação operacional que não podem ser
verificados permanecem lacunas, sem aprovação presumida.

## Recomputação independente

Um script executado em memória leu apenas as consultas históricas de calibração,
seus rótulos, predições e resultados preservados. Recalculou matrizes e F1 por
contagem direta de verdadeiros positivos, suportes e predições, sem chamar o
avaliador do produtor para obter esses números. A accuracy foi calculada com o
denominador integral de 418. As matrizes completas coincidiram com os agregados.

| Alternativa | Resultados recebidos | Publicações/predições | Acertos | Macro F1 recalculado | Accuracy recalculada |
| --- | ---: | ---: | ---: | ---: | ---: |
| TF-IDF/regressão logística | 418 | 418 predições | 188 | 0,3090702813343307 | 188/418 |
| Grafo fixo v3 | 418 | 18 publicações | 7 | 0,017193991690635985 | 7/418 |
| Chamada única | 418 | 24 publicações | 6 | 0,01671166748486336 | 6/418 |
| Grafo controlado parcial | 376 | 23 publicações | 7 | 0,01694495980210266 | 7/418 |

As contagens de revisões foram 400, 394 e 353; falhas técnicas registradas, zero
nos três braços. As 42 ausências do braço parcial foram mantidas na matriz como
abstenções, sem serem transformadas em resultados observados. Coberturas
18/418, 24/418 e 23/418 e erros condicionais 11/18, 18/24 e 16/23 coincidem com o
relatório. A cobertura do baseline é predição de classe, não publicação com
evidência. Essa diferença está explícita nos documentos revisados.

O revisor conferiu 443 ocorrências de citações nas 65 publicações: 137 no v3,
134 na chamada única e 172 no braço controlado. Todas ocorreram literalmente na
narrativa de calibração correspondente; os offsets fornecidos delimitaram os
trechos. Hashes UTF-8 e identidades foram conferidos. Isto não avalia sustentação
semântica, atribuição, fatores ou pertinência do problema principal.

Tokens foram somados diretamente das tentativas de inferência, com verificação
de aliases, contagens inteiras e ausência de valores desconhecidos: entrada/saída
1.114.257/165.781, 476.229/146.432 e 1.032.522/152.380. Foram confirmadas 522,
418 e 481 tentativas. Os percentis foram recalculados por `statistics.quantiles`
com interpolação inclusiva, sobre 940, 418 e 857 tempos de operação; p50, p95 e
somas coincidiram, admitida a representação numérica de ponto flutuante.
A tabela local de API tem preço de token zero; não foi inferido custo econômico
total ou custo por aceite humano.

Uma segunda execução chamou `audit_bundle` em memória com `socket.socket`
substituído por bloqueio de rede. Todos os campos retornados coincidiram com
`benchmark-results.json`. O próprio avaliador confirmou 1.254 e 1.128 analogias
apenas de desenvolvimento, sem próprio relato/grupo/SHA; chamada única não
recuperou analogias. Nenhuma nova inferência, treino ou chamada paga foi feita.

Foram conferidos os hashes dos sete arquivos históricos de entrada, do protocolo
da fase 6, do novo comando, dos quatro avaliadores, dos 21 fontes congelados,
dos quatro fontes/arquivos do gerador histórico e do manifesto de partições.
Todos coincidiram. O manifesto confirmou grupos disjuntos: 1.252 desenvolvimento,
418 calibração e 417 teste. IDs/grupos/split foram usados na conferência; nenhuma
narrativa do teste reservado, arquivo de corpus bruto/limpo ou predição reservada
foi carregada. As 418 consultas coincidiram com a calibração inteira.

Validação adicional executada:

```powershell
apps/ai-worker/.venv/Scripts/python.exe -m pytest -p no:cacheprovider -c apps/ai-worker/pyproject.toml apps/ai-worker/tests/test_ops_final_benchmark.py -q
```

**Resultado: 11 testes passaram em 1,59 s.** A revisão não alterou resultados,
protocolos ou fontes do produtor.

## Achados e limites da decisão

| Severidade | Gate | Achado e evidência | Consequência |
| --- | --- | --- | --- |
| Ressalva essencial | Estatística/ML | `scope: observed-historical-calibration-only` e protocolo declaram resultados previamente conhecidos, uma execução histórica e ausência de estimativa independente. | H2 é uma descrição posterior dos resultados disponíveis; não é confirmação cega, teste de superioridade ou generalização. O benchmark final permanece pendente. |
| Ressalva essencial | Dados/comparabilidade | `budget_local.evaluation` registra 376 recebidos e 42 ausências em 418. O fechamento histórico já registrava 376, embora o relatório de progresso anterior tivesse 340. | O denominador preserva a penalidade por ausência, mas não identifica o desempenho contrafactual dos 42 casos não processados. Não sustenta vantagem de controle de custo. |
| Ressalva essencial | Avaliação | `not_assessed` inclui evidência semântica, fatores, relevância, aceitação e calibração do juiz. As 65 publicações passam em controles literais, não em julgamento especializado. | Proíbe interpretar publicação ou concordância IA–IA como aceite humano ou segurança. |
| Ressalva essencial | Medição | Telemetria mistura operações históricas e o baseline não possui medição comparável de latência/custo. API local zero exclui hardware, energia e revisão. | Não selecionar alternativa mais rápida ou economicamente superior com estes dados. Custo por análise aceita continua indisponível. |
| Limite de verificabilidade | Reprodutibilidade | Os hashes conferem com o estado atual e com as âncoras históricas disponíveis. Os resultados locais de chamada única e braço parcial são snapshots preservados; não houve acesso a um atestado externo de sua geração. | Hash identifica os bytes analisados, sem comprovar de forma independente a data/autenticidade de toda geração histórica. A reanálise não substitui reprodução de um experimento completo. |
| Limite de verificabilidade | Pré-registro | O protocolo da fase 6 está vinculado por hash ao resultado, mas a ordem temporal de sua criação não foi autenticada externamente nesta revisão. O próprio protocolo admite conhecimento dos resultados. | Não chamar essa vinculação de pré-registro cego ou independente. A ressalva não altera a decisão conservadora de não promoção. |
| Limite de reprodutibilidade | Dados | O relatório documenta que a instalação limpa não contém os artefatos privados necessários para reproduzir integralmente esta reanálise histórica. | CI sintético e instalação limpa não devem ser apresentados como reprodução do benchmark real completo. |

Não foram encontrados blockers de aritmética, integridade da coorte ou relato
para a conclusão negativa restrita. A ausência de intervalo novo é coerente com
essa conclusão descritiva fixa; sem repetição de execuções, ela não estima
variabilidade estocástica nem sustenta um teste estatístico de superioridade.
Os limites acima tornam inviável aprovar qualidade/custo ou fechar um benchmark
final independente com os mesmos resultados.

## Fontes e alegações

O artigo primário de [El-Yaniv e Wiener, JMLR 2010](https://www.jmlr.org/papers/v11/el-yaniv10a.html)
foi conferido: distingue cobertura e erro na classificação com rejeição. O
protocolo usa essa distinção e explicita que a hipótese teórica de ausência de
ruído não se aplica aos rótulos históricos do Hazard. Não reivindica reproduzir
os algoritmos ou garantias do artigo.

A documentação primária de [GroupKFold](https://scikit-learn.org/stable/modules/generated/sklearn.model_selection.GroupKFold.html)
confirma a finalidade de grupos sem sobreposição; nenhuma dobra foi criada
nesta reanálise. O [AI RMF Core do NIST, MEASURE 1.1 e 2.1](https://airc.nist.gov/airmf-resources/airmf/5-sec-core/)
fundamenta documentar medidas, detalhes e dimensões que não podem ser medidas.
Essas referências não definem um limiar de F1 ou aceite do Hazard. Consulta das
fontes primárias realizada em 30/12/2026, sem citações extensas.

Alegações descritivas de contagens, classificação, evidência literal e tokens:
**sustentadas e recalculadas**. Alegação de que os dados disponíveis não sustentam
promover o motor ou afirmar vantagem qualidade/custo: **sustentada como decisão
conservadora limitada à evidência disponível**. Aceite operacional, benefício
causal da abstenção, superioridade populacional, semântica especializada e custo
econômico: **não demonstrados**, conforme o próprio relatório.
