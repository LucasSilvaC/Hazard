# Benchmark da fase 6 — decisão negativa com evidência histórica

A evidência disponível **não sustenta selecionar o motor para uso operacional
nem afirmar vantagem de qualidade/custo**. A reanálise reproduziu a comparação
na calibração histórica já observada; não houve novo treino, inferência,
avaliação do teste reservado, orçamento pago ou aceitação especializada.
O benchmark final independente permanece pendente, sem converter essa lacuna em
aprovação ou criar limiar de aceite após os resultados.

O [protocolo phase6-historical-audit.v1](benchmark-protocol.md) foi registrado
antes do novo cálculo, após auditoria e conhecimento dos resultados históricos.
Os [agregados reproduzíveis](benchmark-results.json) preservam métricas por classe,
matrizes, configuração, hashes, custos e limites. Não contêm narrativas ou IDs
de relatos. Esta é uma comparação descritiva de quatro alternativas preservadas.

## Auditoria e comparabilidade

O inventário encontrou 418 resultados v3, 418 de chamada única e **376** do grafo
controlado, conforme o fechamento da fase 3. O relatório de progresso antigo
continha 340; ele foi preservado. A reanálise usa os 376 disponíveis, com **42
ausências mantidas no denominador integral de 418**. Não foi retomado o lote,
preenchida ausência ou escolhida a interseção dos casos completos.

Foram conferidos os hashes das entradas registradas no protocolo fase 3, a cópia
exata do baseline versionado, os 418 IDs/grupos/versões/hashes das consultas e
referências de classe do baseline, taxonomia, configuração única por braço e
identidades de cada resultado. Os metadados de partição confirmaram grupos
disjuntos: 1.252 desenvolvimento, 418 calibração e 417 teste reservado. Apenas
IDs/grupos das atribuições foram consultados para essa verificação; nenhum
rótulo do teste foi usado em cálculo, seleção, calibração ou predição. Nenhum
arquivo do corpus bruto/limpo foi aberto.

Os 21 fontes congelados de worker/avaliação e quatro fontes do gerador histórico
coincidiram com seus hashes. O script executável antigo `phase3_local.py` não
está presente: sua cópia arquivada em
[local-experiment-source.v1.py.txt](../phase-3/local-experiment-source.v1.py.txt)
tem o SHA esperado `406ecf16ba698cb8268414120244eea0152f75e988a4d4fdf6c5eb34c388aa2e`.
Não foi reconstruído nem executado. O novo comando agrega os artefatos existentes.

O índice histórico continua exclusivamente desenvolvimento. As 1.254 analogias
do v3 e 1.128 do braço controlado foram conferidas por metadados de resultados:
somente desenvolvimento, sem próprio relato, grupo ou SHA de narrativa igual à
consulta. Chamada única não recuperou analogias. Isso verifica isolamento, sem
estimar relevância semântica.

## Classificação, cobertura e estados

Sete classes fixas, 418 referências em todos os braços; revisão, falha técnica e
ausência contam como abstenção/erro. A cobertura do baseline significa predição
de classe; nos modelos significa publicação estrutural, sem aceite humano.

| Alternativa | Recebidos | Macro F1 | Accuracy | Cobertura | Publicações / revisões / falhas / ausências |
| --- | ---: | ---: | ---: | ---: | --- |
| TF-IDF/regressão logística | 418 | 0,309070 | 44,9761% | 100% | 418 predições; não produz evidência |
| Grafo fixo v3 | 418 | 0,017194 | 1,6746% | 4,3062% | 18 / 400 / 0 / 0 |
| Chamada única | 418 | 0,016712 | 1,4354% | 5,7416% | 24 / 394 / 0 / 0 |
| Grafo controlado, parcial | 376 | 0,016945 | 1,6746% | 5,5024% | 23 / 353 / 0 / 42 |

O grafo fixo acertou 7 das 18 publicações (erro condicional 61,11%); chamada
única, 6/24 (75% de erro); controlado, 7/23 (69,57% de erro). O erro é contra o
rótulo histórico de problema principal, não julgamento de risco ou semântica.
As taxas condicionais não justificam a abstenção como mecanismo de segurança.
Todas as alternativas de modelo ficam abaixo do baseline em macro F1 nesta
coorte. A observação apoia H2 no escopo descritivo, sem teste de superioridade,
significância, incerteza entre execuções ou generalização.

Todas as **65 publicações** disponíveis passaram pela revalidação existente de
identidade, SHA, citação literal e offsets. Não se estima validade semântica a
partir disso. Classificação não equivale à taxonomia operacional definitiva, e
os rótulos históricos/raros têm limites já registrados nas fases anteriores.

## Latência e custo

| Alternativa | Chamadas inferência | Tokens entrada / saída | p50 / p95 operações (s) | Soma operações (s) | API local estimada USD |
| --- | ---: | ---: | ---: | ---: | ---: |
| Grafo fixo v3 | 522 | 1.114.257 / 165.781 | 14,804 / 44,926 | 14.596,165 | 0 |
| Chamada única | 418 | 476.229 / 146.432 | 46,884 / 78,882 | 21.187,020 | 0 |
| Grafo controlado, parcial | 481 | 1.032.522 / 152.380 | 29,254 / 71,076 | 23.369,931 | 0 |

São tempos históricos de fronteiras de nós: 940, 418 e 857 observações,
respectivamente, misturando tipos de operação. Não representam latência E2E por
relato, execução contemporânea ou SLA; não sustentam escolha de braço mais rápido.
As correções (104/0/105) e todas as tentativas disponíveis estão incluídas.
Nenhuma chamada registrada apresentou uso de tokens desconhecido; nenhuma teve
cache hit ou bloqueio por orçamento. O braço controlado parcial não demonstra
economia ou benefício causal do controle. A cobrança de tokens usa a tabela
histórica `ollama-loopback-api-20261227.v1`, com preço zero, e não fatura reconciliada.

Não se atribui preço zero ao custo econômico total: hardware, energia, embeddings,
juiz, preparação e revisão não foram monetizados. O baseline não tem medição
comparável dessas dimensões. Custo por análise aceita permanece **indisponível**;
65 publicações estruturais não são 65 aceites humanos. A execução desta reanálise
usou CPU local, zero chamadas de modelo e teto de API USD 0.

## Dimensões não avaliadas e decisão

Sem referências especializadas suficientes, ficam **não avaliados**: sustentação
semântica da evidência, fatores contribuintes, relevância da recuperação, aceitação
humana, calibração confirmada do juiz e segurança operacional. Os critérios do
piloto da fase 3 continuam preservados; a concordância IA–IA não os confirmou e
não passa a ser revisão humana. Também não são avaliados custo econômico e
latência E2E. Não foram criados novos limiares.

A decisão desta janela é conservar o motor como pesquisa e a apresentação com
provedor determinístico explícito. O gate técnico sintético permanece restrito
à engenharia. Para decisão funcional final faltam referências/revisão humana,
comparação completa previamente protocolada e, se houver nova inferência, limites
de recursos autorizados. O uso dos 417 relatos reservados exigirá protocolo e
autorização explícitos; eles seguem fora de seleção/calibração e desta execução.

## Reprodução e validação

Na raiz do repositório, com os artefatos privados locais já disponíveis:

```powershell
$python = (Resolve-Path apps/ai-worker/.venv/Scripts/python.exe).Path
& $python -m hazard_ops.final_benchmark --history apps/ai-worker/.runtime/phase3-local-v1 --output apps/ai-worker/.runtime/phase6-benchmark-new.json
& $python -m pytest -c apps/ai-worker/pyproject.toml apps/ai-worker/tests/test_ops_final_benchmark.py -q
```

A saída deve ser nova; o comando recusa sobrescrever evidência. Uma instalação
limpa sem os resultados privados não reproduz o benchmark histórico completo;
ela executa os testes sintéticos e consulta os agregados versionados. Não há
download automático ou cópia do corpus para contornar essa limitação.

Validação executada: onze testes passaram; Ruff passou. Os testes exercitam
ausências no denominador, identidade, hashes, duplicação, evidência inventada,
grupos sobrepostos, recuperação fora de desenvolvimento, operação sem sockets,
proveniência e recusa de sobrescrita. O primeiro teste falhou antes de existir o
comando; a exclusão de recuperação reservada falhou antes de seu guard. Depois,
ambos passaram. A reanálise real concluiu com hashes preservados e resultados
acima. Fontes históricas, protocolos, partições e dados não foram alterados.
