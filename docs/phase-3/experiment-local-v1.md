# Experimento local phase3-local.v1

Registrado antes de novas chamadas. Pergunta descritiva: como classificação,
cobertura, uso e latência diferem entre baseline preservado, chamada única sem
recuperação, grafo fixo v3 preservado e novo grafo com controle local de custo?
Não há teste de superioridade nem decisão de release. A calibração histórica já
foi observada; os 417 casos finais continuam reservados.

## Configuração fixada

- Coorte integral de 418 consultas de calibração do manifesto manutenção v1,
  sete classes originais, mesma ordem textual e denominador em todos os braços.
  Manifesto executável registra referências, grupos e hashes, sem narrativas.
- Baseline: predições TF-IDF/regressão logística preservadas, sem retreino;
  comprovar manifesto, classes, IDs, grupos e referências antes de reutilizar.
- Grafo fixo: reutilizar as 418 execuções v3 e conferir identidade, configuração,
  evidências, exclusões e hashes do congelamento. Não reconstruir tempos ausentes.
- Chamada única: Qwen3 4B, mesmo prompt extrativo v3.1, sem recuperação,
  correção ou retry. Nova identidade `hazard-single-call.v1`.
- Grafo controlado: mesmo modelo, prompt, índice e limites do v3, envolvido por
  `BudgetedInference` e `OperationsEngine`, cache vazio no início, máximo 1.024
  entradas. Nenhuma resposta histórica será carregada no cache.
- Configuração de modelos/parâmetros: cópia exata de
  `apps/ai-worker/examples/ollama-functional-v3.observed.json`; pins verificados
  no servidor local antes da execução. Contexto 32.768, saída 1.800, seed 42,
  temperatura 0, thinking desabilitado, timeout 600 s, grafo com uma correção e
  um retry técnico, recuperação k=3. Chamada única permite só uma tentativa.
- Índice exclusivamente desenvolvimento, 1.254 × 384, all-minilm:22m, hash
  `afd7ebe3a2eff6d0cfe8b5ecfd3e82a18839b7a063a8e7b837a3f81f2a59cce5`.
  Exclusões de próprio relato, grupo e narrativa duplicada permanecem vigentes.
- Uma passagem completa de cada novo braço; retomada só de IDs ainda ausentes,
  nunca repetição seletiva de resultados negativos. Retomada reinicia cache e
  ledger locais e deve registrar segmento novo; nenhuma durabilidade é alegada.

## Medição e orçamento

Preço `ollama-loopback-api-20261227.v1`, USD, input/output por milhão = 0.
Teto financeiro por chamada/lote = USD 0; isso se aplica somente à cobrança
da API local, não ao custo econômico. Hardware, energia e depreciação não medidos.
Embeddings e juiz são separados. Não há autorização de chamada paga ou externa.
Grafo controlado tem máximo teórico de 1.672 chamadas de inferência e chamada
única 418. Limites de passos, tentativas e timeout existentes continuam ativos.
Reserva com preço zero não demonstra economia ou bloqueio monetário; bloqueio,
concorrência, uso desconhecido e invalidação são verificados em testes com preços
positivos explícitos, separados dos resultados reais.

Publicar sete classes fixas, precisão/recall/F1/suporte, matriz com abstenções,
macro F1 e accuracy. Revisão, falha e ausência contam como erro. Tempos de
fronteiras de nós são separados do tempo de execução do braço; latências
históricas não são contemporâneas. Tokens só quando retornados; consumo ausente
fica desconhecido. Uma execução/seed, sem estimativa de variação entre execuções.
Nenhuma diferença pontual demonstra ganho causal ou significância estatística.

## Revisão, aceite e juiz

Preparar todos os 18 completed v3 e 36 review_required escolhidos por hash de
grupo/ID (sal `phase3-review.v1`), sem seleção por acerto. Dividir por grupo:
6 completed + 12 revisões para ajuste, 12 completed + 24 revisões para confirmação.
A amostra é enriquecida por estado: não estima taxa populacional de aceite.
Novos braços recebem formulários adicionais dos mesmos IDs após concluir.
O manifesto vincula análise completa, rubrica e narrativas dos vizinhos por hash.
Material humano cego omite labels históricos, modelo e nome do braço; conservar
mapeamento privado. Revisores não recebem notas do juiz antes de anotar.

Critério proposto de aceite humano: análise publicada, fidelidade/sustentação/
incerteza = 2, e relevância = 2 quando há recuperação; sem recuperação, relevância
é não aplicável. Exigir identificação e justificativa especializada/adjudicação.
Abstenção bem julgada não conta como análise publicada aceita. Sem julgamentos,
contagem de aceites observados é zero e razão de custo por aceite indisponível.

Proposta de piloto para calibração, sem aprovação operacional: em confirmação,
por dimensão, pelo menos dez pares numéricos, cobertura numérica >= 80% dos
itens avaliáveis previstos, concordância exata >= 80% e kappa não ponderado >= 0,60.
São mínimos conservadores propostos para triagem de um juiz auxiliar, não valores
validados para segurança operacional. Requerem decisão explícita antes de usar
o juiz para escolher versões. Falta de variabilidade, pares insuficientes ou
critério reprovado mantém calibração aberta; não baixar os limiares após notas.
Relatar também cobertura sobre todas as quatro dimensões, inclusive ausências.

Juiz local proposto: mesmo Qwen3 4B instalado, configuração acima, tarefa com
rubrica hazard-review.v1, dados não confiáveis separados das instruções, sem
identidades/labels. O compartilhamento de família com o gerador introduz possível
autopreferência. Prompt/schema/hash próprios; ajuste e confirmação separados.
Qualquer alteração após ajuste exige nova versão e confirmação ainda não usada.
Sem humanos, executar piloto e publicar lacuna; nunca declarar calibração.

Anotadores devem fornecer fatores com IDs de conceito e spans, depois mapear
predições aos mesmos IDs sem inventar equivalência; julgar relevância em universo
de candidatos explicitamente definido independente do ranking. Recall@K restrito
ao pool julgado não representa recuperação em todo o corpus.

## Serviços e decisões

Adiar implementação de LiteLLM/Langfuse nesta janela local: o controle e a
telemetria existentes cobrem o critério local do roadmap; serviço externo não
acrescenta evidência de semântica ou calibração e exigiria autorização de dados
e credenciais. Isto registra a decisão de execução local autorizada, não aceita
ou altera qualquer ADR. Durabilidade financeira entre processos é fase 4.

## Artefatos

Diretório local novo `apps/ai-worker/.runtime/phase3-local-v1/`. Protocolo JSON,
requests/labels privados, resultados JSONL, avaliações, telemetria, custos,
formulários e hashes. Relatórios públicos contêm agregados e lacunas. O script
`apps/ai-worker/scripts/phase3_local.py` prepara, executa e reproduz relatórios.
Nenhuma narrativa, formulário ou resposta bruta deve sair do diretório ignorado.
