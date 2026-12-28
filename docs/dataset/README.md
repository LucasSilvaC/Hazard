# Conjunto de dados ASRS

Este documento registra a origem, a preparação e as limitações dos relatos usados na fase 1 do [roadmap](../roadmap.md). Os números completos estão no [perfil gerado](perfil.md).

**Versão limpa disponível.** O ASRS limpo v1 contém **37.426 relatos** com narrativa original, identificador de grupo e registro das lacunas de anotação. O processo preserva os 47.723 relatos originais e registra cada exclusão por ACN. [Resultado, regras e comando de reprodução](limpeza.md).

## Origem

Em 22/12/2026, a busca oficial [ASRS Database Online](https://asrs.arc.nasa.gov/search/database.html) estava indisponível para manutenção. O projeto adotou uma cópia pública de terceiros para iniciar o trabalho.

| Item | Valor |
| --- | --- |
| Fonte original | Aviation Safety Reporting System (ASRS), da NASA |
| Cópia usada | [elihoole/asrs-aviation-reports](https://huggingface.co/datasets/elihoole/asrs-aviation-reports), no Hugging Face |
| Revisão | `f1e681e92cddae20d01fc498d685f1cf6a052d34` |
| Período dos relatos | Janeiro de 2012 a março de 2022 |
| Volume | 47.723 relatos e 111 colunas |
| Licença declarada pela cópia | Apache 2.0. A compatibilidade com os termos da fonte ainda não foi verificada |

O [manifesto](../../evaluation/datasets/asrs-hf-2012-2022.json) registra revisão, tamanho, SHA-256 e número de registros de cada arquivo. Os hashes comprovam que os arquivos são os publicados na cópia. A fidelidade da cópia à base oficial ainda precisa ser verificada por amostragem.

Os documentos oficiais de apoio são a [taxonomia de codificação](../asrs/ASRS_CodingTaxonomy.pdf), de abril de 2024, e a [lista de abreviações](../asrs/ASRS_Abbreviations.pdf).

## Como reproduzir

Requer Python 3.12 ou superior. O leitor e o perfil usam apenas a biblioteca padrão. Os arquivos somam cerca de 333 MB e ficam em `evaluation/datasets/raw/`, fora do Git.

Na raiz do projeto, crie a pasta e baixe os arquivos.

```powershell
New-Item -ItemType Directory -Force evaluation/datasets/raw
```

```powershell
foreach ($split in 'train', 'validation', 'test') { curl.exe -fL -o "evaluation/datasets/raw/asrs-aviation-reports-$split.jsonl" "https://huggingface.co/datasets/elihoole/asrs-aviation-reports/resolve/f1e681e92cddae20d01fc498d685f1cf6a052d34/asrs-aviation-reports-$split.jsonl" }
```

Em `evaluation/`, gere o perfil. O comando para com erro se um hash ou uma contagem divergir do manifesto.

```powershell
python -m hazard_eval.profile datasets/asrs-hf-2012-2022.json ../docs/dataset/perfil.md
```

Os testes usam registros sintéticos e requerem `pytest`.

```powershell
python -m pytest
```

## Campos usados

| Campo no Hazard | Coluna de origem | Uso permitido |
| --- | --- | --- |
| Identificador do relato | `acn_num_ACN` | Rastreabilidade |
| Relatos relacionados | `Person 1.10` e `Person 2.10`, número ACN | Agrupamento antes da divisão |
| Mês do evento | `Time_Date` | Análise temporal |
| Narrativa | `Report 1_Narrative` | Entrada do modelo |
| Segunda narrativa | `Report 2_Narrative` | A definir |
| Sinopse | `Report 1.2_Synopsis` | Somente referência |
| Problema principal | `Assessments.1_Primary Problem` | Somente referência |
| Fatores contribuintes | `Assessments_Contributing Factors / Situations` | Somente referência |
| Anomalias | `Events_Anomaly` | Referência e definição do recorte |
| Função do relator | `Person 1.3_Function` | Definição do recorte |
| Fatores humanos | `Person 1.7_Human Factors` | Referência e definição do recorte |

Campos marcados como referência não podem entrar no modelo nem no material recuperado para ele, conforme o [ADR-0004](../adr/adr-0004-corpus-asrs-e-avaliacao.md).

## Tratamentos aplicados pelo leitor

- Separa campos com vários rótulos por ponto e vírgula e remove repetições.
- Recompõe `Conflict Ground Conflict, Critical` e `Conflict Ground Conflict, Less Severe`, que a cópia divide em dois rótulos.
- Remove o sufixo `.0` de números ACN.
- Identifica narrativas vazias ou compostas só pelo marcador `[Report narrative contained no additional information.]`.

O leitor do corpus bruto mantém todos os registros e preserva o texto das narrativas. O gerador da versão limpa aplica os critérios descritos no [relatório de limpeza](limpeza.md).

## Recortes candidatos

| Recorte | Regra | Relatos |
| --- | --- | ---: |
| Manutenção | Função do primeiro relator contém `Technician` ou alguma anomalia contém `Maintenance` | 2.498 |
| Comunicação | Fatores humanos do primeiro relator incluem `Communication Breakdown` | 14.173 |
| Ambos | Atende às duas regras | 1.198 |

Manutenção é o recorte inicial de trabalho. A tabela descreve a fonte bruta; após a limpeza, o recorte contém **2.089 relatos**. A primeira avaliação usa essa cobertura disponível, ajustando a meta aproximada de 5.000 do ADR-0004, sem ampliar o domínio apenas para atingir uma contagem. Outros 58 relatos da fonte bruta têm como relator um inspetor, um profissional de peças ou um auditor de qualidade e ficam fora da regra atual.

## Limitações encontradas

- **Pontuação alterada.** Nenhuma narrativa contém vírgula. A cópia usa ponto e vírgula no lugar, como em `6;000 ft`. A validação de evidências deve comparar trechos com esta versão do texto. Ainda não se sabe se a troca vem da exportação oficial.
- **Classes desbalanceadas.** Em manutenção, `Human Factors`, `Procedure` e `Aircraft` somam 74,2% dos problemas principais. Onze das 16 categorias presentes têm menos de 75 relatos.
- **Rótulos com ambiguidade.** Cinco dos 11 grupos de narrativas idênticas têm problemas principais diferentes entre si. O conjunto completo tem ainda 4.261 relatos classificados como `Ambiguous`.
- **Vazamento entre partições.** Cinco grupos de narrativas idênticas cruzam as partições da cópia, e 19 relatos citam o ACN de outro relato do conjunto. A divisão original não deve ser usada.
- **Duplicatas aproximadas não medidas.** O perfil detecta apenas narrativas iguais, ignorando maiúsculas e espaços.
- **Viés do recorte.** A anomalia de manutenção faz parte da regra de seleção e não serve como alvo de classificação nesse recorte.
- **Representatividade.** Os relatos são voluntários. As frequências descrevem a base e não medem a ocorrência real dos eventos. O período termina em março de 2022.

## Decisões do primeiro baseline

1. **Alvo da classificação.** O experimento inicial usa `Primary Problem`, com um rótulo por relato. Ele representa o problema principal atribuído pelo ASRS. O [vocabulário do projeto](../../AGENT.md) define categoria como tipo de incidente; o baseline não resolve essa classificação, mais próxima de `Events_Anomaly` multilabel.
2. **Taxonomia v0.** Sete classes: `Human Factors`, `Aircraft`, `Procedure`, `Company Policy`, `Documentation`, `Parts and Tools` e `Other Operations`. Documentação reúne `Manuals`, `MEL`, `Chart Or Publication` e `Logbook Entry`; peças e ferramentas reúne `Incorrect / Not Installed / Unavailable Part` e `Equipment / Tooling`. As demais classes determinadas formam `Other Operations`, classe heterogênea cuja métrica deve ser lida separadamente. O mapeamento preserva os rótulos de origem.
3. **Tratamento de `Ambiguous`.** A limpeza v1 já excluiu esses relatos. Eles permanecem rastreáveis na fonte e na auditoria, fora do treino. Avaliar o encaminhamento para revisão humana exige uma amostra adicional com casos ambíguos; desempenho nesse comportamento não é medido pelo baseline.

## Protocolo de avaliação

O [plano da fase 1](../phase-1/plan.md) fixa recorte, agrupamento, partições, features e métricas antes do treino. A divisão por grupos mede desempenho dentro do corpus histórico, sem afirmar capacidade de generalização para eventos futuros.

- [Taxonomia v0, agrupamento e partições reproduzíveis](particoes.md)
- [Benchmark de TF-IDF e regressão logística](benchmark.md)
- [Revisão científica independente](../phase-1/review.md)

A comparação de uma amostra com a base oficial, a compatibilidade dos termos da cópia e a validação especializada seguem pendentes. Essas limitações acompanham o uso interno de pesquisa e precisam ser resolvidas antes de apresentação externa ou uso operacional.
