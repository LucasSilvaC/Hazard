# Escopo de execução dos 60 pontos restantes

Pedido autorizado: implementar os três blocos restantes até onde houver acesso e
decisões suficientes, preservando CI/gate, trabalho local anterior, contratos e
fontes congelados. Esta janela tem risco DEEP por envolver operação e avaliação;
as decisões de implantação externa, acesso, orçamento e aceite especializado
permanecem com o usuário.

## Solução e verificações

1. Empacotar o que já existe para apresentação **local**: Angular de produção,
   binário Go, worker instalado dos locks e PostgreSQL do Compose existente.
   Preservar o limite loopback da API e evitar serviços de infraestrutura novos.
   Configuração externa, migrações, saúde, logs, persistência, backup e rollback
   devem ser reproduzíveis. Validar instalação limpa e processo novo.
2. Usar duas narrativas originais explicitamente sintéticas, com identidades
   estáveis: conclusão determinística e encaminhamento por ambiguidade.
   Importar e agendar pela API de modo idempotente; nenhuma revisão é criada
   implicitamente pela preparação. Demonstrar na interface a revisão identificada
   como teste de apresentação, preservando a saída original e os agregados.
3. Auditar primeiro protocolos e artefatos anteriores. Pré-registrar uma
   **reanálise descritiva de resultados históricos já observados**, sem novas
   inferências, sem retreino e sem avaliar o teste reservado. Comparar a mesma
   calibração e taxonomia, manter ausências no denominador, verificar identidades,
   grupos, evidência literal e hashes. Publicar as dimensões que os artefatos
   permitem; explicitar as demais como não avaliadas. Revisão científica em
   contexto independente antes da decisão final.

Não há autorização para publicar, gastar, mudar recursos externos ou avaliar os
417 relatos finais. Não há mudança de arquitetura pública, contrato ou migração.
O destino real foi solicitado em paralelo; sua ausência não bloqueia a preparação.

## Propriedade dos arquivos e dependências

As instruções AGENTS autorizam delegação quando há trabalho independente. Três
subagentes nativos, com configuração herdada, trabalham em conjuntos distintos:
operação em `infra/presentation/`, seu teste e `operations.md`; demonstração no
novo módulo `hazard_ops.presentation`, fixtures/testes e `demo.md`; benchmark no
novo módulo `hazard_ops.final_benchmark`, seu teste e documentos de benchmark.
O coordenador mantém integração, navegador, índices, progresso e regressão final.
Nenhum worker altera fontes congelados ou arquivos de outra frente.

## Base e critérios de conclusão

Antes das alterações: 379 testes Python/CI, 62 Angular, suíte Go, Go vet, build
Angular, Ruff e pip check passaram. A integração roda em PostgreSQL descartável
separado. Números finais, comandos, limitações e limpeza serão registrados em
`execution.md`; a base histórica não substitui a verificação integrada.

Cada bloco continua valendo 20 pontos. Preparação local, execução local e
implantação externa devem ter estados distintos. Nenhum bloco recebe seus 20
pontos integrais enquanto houver critério obrigatório sem evidência; avanços
parciais serão discriminados por entregas verificáveis sem representar prontidão
operacional. O gate sintético não decide aceite do modelo.
