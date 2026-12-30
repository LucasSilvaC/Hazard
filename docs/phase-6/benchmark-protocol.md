# Protocolo phase6-historical-audit.v1

Registrado em 30/12/2026 antes da reanálise executável desta janela. Os resultados
históricos já foram vistos nas fases 1–3; isto **não é pré-registro de experimento
cego ou nova estimativa final independente**. Nenhuma inferência nova é autorizada.

## Pergunta e hipótese

H2, descritiva: nos resultados preservados da calibração, a abstenção do grafo
reduz a cobertura e não demonstra uma alternativa de classificação melhor que
TF-IDF/regressão logística no denominador integral. Recalcular macro F1 e accuracy
nas sete classes, cobertura, erro condicional às publicações, estados e lacunas.
Uma diferença observada não prova superioridade, causalidade ou segurança.

A relação entre cobertura e erro condicional é motivada por El-Yaniv e Wiener,
[On the Foundations of Noise-free Selective Classification](https://www.jmlr.org/papers/v11/el-yaniv10a.html),
JMLR 2010. O modelo teórico sem ruído desse artigo não é uma hipótese apropriada
para os rótulos históricos do Hazard; somente a distinção das duas medidas é
aplicada. [GroupKFold](https://scikit-learn.org/stable/modules/generated/sklearn.model_selection.GroupKFold.html)
documenta grupos sem sobreposição; a reanálise conserva a partição já fixada,
sem treinamento ou novas dobras. O [AI RMF Core, MEASURE](https://airc.nist.gov/airmf-resources/airmf/5-sec-core/)
recomenda documentar avaliação e lacunas: não fornece limiar de aceite do Hazard.
Fontes primárias consultadas em 30/12/2026.

## Auditoria anterior e alternativas fixadas

Foram lidos os protocolos da fase 2 v3 e fase 3 local, o fechamento didático e as
decisões de critérios do piloto. Os avaliadores existentes `hazard_ops.evaluation`,
`telemetry`, `costing` e `hazard_worker.benchmark` já verificam identidades,
evidência literal, configuração única, estados e denominadores. Serão reutilizados;
os fontes congelados e relatórios anteriores permanecem intactos.

Reutilizar exclusivamente `.runtime/phase3-local-v1/`: `protocol.json`,
`requests.json`, `labels.json`, `baseline.json`, `preserved-v3.jsonl`,
`single.jsonl`, `budget.jsonl`. Conferir hashes de entradas fixadas no protocolo
histórico, correspondência exata de IDs, grupos, versões, SHA das narrativas,
taxonomia e referências. O `baseline.json` deve coincidir com o baseline versionado.
Registrar os hashes dos resultados atualmente presentes antes de pontuá-los.

Alternativas: TF-IDF/regressão logística preservada; grafo fixo v3; chamada única;
grafo com controle local de custo. Não retreinar, reexecutar, corrigir resultados,
misturar configurações ou selecionar casos pelo acerto. Metadados de inventário
mostram 418/418/418 resultados e 376 no braço controlado, diferente do relatório
antigo de progresso com 340. A ausência de 42 permanece no denominador 418;
o braço parcial não será declarado completo nem comparado só nos seus casos.

## Conjunto, grupos e proteção

Coorte única de 418 consultas de calibração e sete classes históricas originais.
Confirmar identidades contra `protocol.cohort` e metadados da partição congelada;
verificar disjunção por grupos usando somente identificadores de grupos. Não
carregar corpus bruto/limpo, narrativas ou resultados do teste reservado, nem
produzir qualquer predição para seus 417 relatos. Desenvolvimento não é reavaliado.
As narrativas carregadas para validar citações são apenas as 418 de calibração
já copiadas em `requests.json`. Não abrir arquivo de corpus ASRS integral.

## Métricas e orçamento fixados antes do cálculo

- Primária: macro F1 nas sete classes fixas sobre 418. Revisão, falha e ausência
  contam como erro/abstenção. Publicar precisão, recall, F1 e suporte por classe,
  matriz com abstenções e accuracy; conservar todas as tentativas disponíveis.
- Cobertura: classe predita no baseline, publicação mecanicamente válida nos
  grafos. Publicar acertos/publicações e erro condicional, sem chamar isso de
  aceite humano. Estados e casos ausentes separados.
- Evidência: revalidar identidade, SHA, citação e offsets em toda publicação.
  Sustentação semântica, fatores e relevância: **não avaliados**, sem referência
  especializada suficiente. As notas IA–IA da fase 3 não substituem humanos.
- Latência: somente fronteiras de operações e tokens presentes nas tentativas.
  Comparação histórica, não contemporânea; sem reconstruir E2E/SLA ou variar seed.
- Custo: aplicar a tabela histórica `ollama-loopback-api-20261227.v1`, USD zero
  por tokens de API local; uso ausente permanece desconhecido. Hardware, energia,
  embeddings, juiz e custo econômico total não medidos. Custo por análise aceita
  indisponível; nenhuma anotação humana nova ou aceitação presumida.
- Orçamento desta janela: **USD 0, zero chamadas de modelos, zero treino**.
  Somente CPU para revalidação e agregação. Não retomar o braço parcial.
- Sem teste de significância, intervalo novo ou alegação populacional: reanálise
  descritiva já observada, uma execução/seed, classes raras e seleção histórica.

## Critério de comparação e decisão

Não criar limiares de release ou tolerâncias de regressão. Mostrar deltas versus
baseline na coorte integral. Uma publicação estruturalmente válida não resolve
erro de classificação ou qualidade semântica. Se as evidências não demonstrarem
melhora de qualidade/custo, registrar a conclusão negativa e manter a escolha
operacional **não sustentada**. Ausência de dados não será convertida em zero.
O benchmark final independente e o aceite especializado permanecem bloqueados
sem protocolo/autorização específicos e referências humanas compatíveis.

CLI terá somente entradas históricas locais e saída nova com hashes; recusará
sobrescrita. Saída pública contém apenas agregados e proveniência, sem narrativas,
notas livres ou identificadores de relatos. Testes sintéticos confirmarão rejeição
de coorte divergente, evidência inválida, duplicação, hashes divergentes,
preservação de ausências, operação offline e recusa de sobrescrita.
