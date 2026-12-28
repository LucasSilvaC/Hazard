# Contratos de análise v1

Os contratos executáveis ficam em `apps/ai-worker/hazard_worker/contracts.py`; os validadores determinísticos ficam em `validation.py`. Os três arquivos JSON usam JSON Schema Draft 2020-12 e são gerados a partir dos modelos Pydantic. Campos desconhecidos e coerções de tipos são rejeitados pelo worker.

| Arquivo | Uso |
| --- | --- |
| [analysis-input.v1.json](analysis-input.v1.json) | Relato, grupo, versão e narrativa exata recebida pelo motor |
| [analysis-proposal.v1.json](analysis-proposal.v1.json) | Saída candidata, ainda não publicada, produzida pelo cliente de inferência |
| [analysis-result.v1.json](analysis-result.v1.json) | Resultado do motor, com execução, proveniência, tentativas e encaminhamento |
| [analysis-job.v1.json](analysis-job.v1.json) | Envelope da fila com identidade do job, perfil e entrada v1 |

`narrative_sha256` é o SHA-256 dos bytes UTF-8 exatos de `narrative`. Não há normalização Unicode, alteração de caixa, trim ou conversão de quebras de linha. O chamador fornece a versão da narrativa; o worker confere o hash recebido, mas não consulta um cadastro externo de versões. O resultado preserva `report_id`, `group_id`, `narrative_version` e hash sem duplicar a narrativa de origem.

Desde prompt/grafo v2, o adaptador Ollama envia um contrato interno `ModelOutput` contendo somente disposition, classificação, fatores e incertezas. Identidade, grupo, hash e versões de entrada não entram em messages ou no schema enviado ao modelo. A resposta interna é validada com rejeição de campos extras antes de o worker anexar a identidade e a versão do contrato externo `analysis-proposal.v1`. A correção usa instrução fixa sem reenviar saída bruta ou mensagens de erro arbitrárias. A resposta bruta e seu hash ficam nas tentativas, enquanto a proposta completa passa pelos validadores externos. O contrato externo permanece v1; o ensaio legado com identidade no prompt é documentado separadamente.

Cada evidência contém `quote`, um trecho literal não vazio da narrativa consultada. Os offsets são opcionais: ambos podem estar ausentes ou `null`; se usados, `start` e `end` precisam ser inteiros, em pontos de código Unicode, base zero, intervalo semiaberto `[start, end)`, com `0 <= start < end <= len(narrative)`. A fatia deve ser exatamente igual a `quote`. Não são offsets em bytes UTF-8, unidades UTF-16, grafemas ou tokens. Sem offsets, a existência de pelo menos uma ocorrência literal é suficiente; não se afirma qual ocorrência repetida foi usada.

Toda classificação determinada e todo fator precisam de pelo menos uma evidência. `validate_proposal(request, raw)` aceita objeto ou texto JSON e retorna problemas estruturados para saídas inválidas, classes desconhecidas, evidências ausentes ou incompatíveis e identidade divergente. `report.valid` significa somente conformidade determinística. Uma proposta inválida pode permanecer em `report.proposal` para diagnóstico, mas não pode ser publicada pelo grafo. Propostas ambíguas ou com evidência insuficiente podem passar pelas checagens mecânicas e ainda precisam de revisão.

Correspondência literal comprova existência do trecho, sem demonstrar sustentação semântica da afirmação, causalidade ou correção da classificação histórica. Por isso o relatório de validação e o resultado mantêm `evidence_semantics="not_assessed"`. Os testes sintéticos incluem uma afirmação semanticamente absurda com uma citação existente para demonstrar deliberadamente esse limite.

`completed` exige proposta determinada com classificação, identidade compatível e ausência de incertezas ou motivos pendentes. `review_required` publica `null` e exige motivos. `technical_failure` publica `null` e exige erros técnicos. `execution_id` identifica uma execução específica; `graph_version`, `graph_config`, versão/hash do prompt, `inference_config` e metadados de `retrieval` identificam sua configuração. Tentativas e erros preservam os eventos da execução. Esses estados pertencem ao motor e não equivalem a aprovação por um revisor humano.

O JSON Schema cobre forma, tipos, campos e taxonomia. As relações entre campos, o hash, a presença literal das citações, os limites dos offsets e as invariantes de publicação também exigem os validadores executáveis; validar apenas o JSON Schema não substitui essa etapa.

Nesta versão local, `inference_config`, `retrieval`, `graph_config`, `attempts` e `errors` são objetos de metadados extensíveis. O produtor local e os validadores de lote/benchmark verificam a configuração e a trilha emitidas. Instâncias Pydantic recebidas também são revalidadas, inclusive campos aninhados alterados em memória. A API serve o resultado completo como um documento versionado. [OpenAPI](../openapi/hazard.v1.json) · [Fila da Fase 4](../../docs/phase-4/README.md)

Para regenerar na pasta `apps/ai-worker/`, após instalar o pacote:

```powershell
python -c "from hazard_worker.contracts import export_schemas; export_schemas('../../contracts/schemas')"
python -m pytest tests/test_contracts.py -q
```

O teste de sincronização compara os bytes gerados com os três schemas versionados. A taxonomia é a v0 de problema principal histórico ASRS; não é uma taxonomia validada de tipo de incidente, causa raiz ou severidade. Alterações incompatíveis exigem nova versão de contrato.
