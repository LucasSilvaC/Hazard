# Fase 4 — API e fila

**Aprovada para implementação local.**

O operador local importa um relato ASRS, agenda a análise da versão importada e
consulta o progresso até obter uma versão estável do resultado. API e worker
continuam executáveis separadamente. A demonstração usa uma base local isolada.

| Requisito | Evidência de aceite |
| --- | --- |
| Importar com rastreabilidade | A origem identifica o relato. Uma versão narrativa preserva o texto exato e seu hash. Repetir a mesma importação retorna a mesma identidade. Reutilizar a identidade de uma versão com conteúdo diferente dá conflito. Uma nova versão mantém as anteriores consultáveis. |
| Agendar de forma idempotente | Pedidos para a mesma versão da narrativa e mesma configuração retornam o mesmo job, inclusive quando chegam ao mesmo tempo ou quando o job já terminou. Uma nova narrativa ou configuração pode gerar outro job. |
| Processar de forma concorrente | Dois workers podem processar jobs diferentes ao mesmo tempo. Cada job tem no máximo uma reserva vigente. Cada reserva abre uma tentativa auditável. |
| Retomar com limite | Após falha ou expiração da reserva, outro worker pode assumir o job enquanto houver tentativas. Após o limite, o job fica consultável como falha terminal. Uma finalização com reserva expirada é recusada mesmo antes de outro worker assumir. |
| Publicar por versão | Uma execução válida, conclusiva ou encaminhada para revisão, produz uma versão imutável e consultável. Um resultado que requer revisão preserva os motivos e segue com `published: null` no contrato do motor. Falhas técnicas ficam nas tentativas do job. |
| Compartilhar cache e custos | Workers compartilham reservas de orçamento e respostas reutilizáveis de entradas e configurações equivalentes. O saldo é verificado antes de uma nova chamada. Uso indeterminado após falha permanece identificado e coberto pelo valor reservado. |
| Validar de ponta a ponta | API Go, PostgreSQL e worker Python rodam localmente com um provedor determinístico. A validação mostra as transições da fila, as respostas REST, o isolamento entre versões e a trilha de custo em caso de falha após uma chamada. |

O contrato REST e o envelope versionado de job reutilizam os contratos atuais
de [entrada e resultado](../../contracts/schemas/README.md). A API define a
política do ciclo de vida. O worker executa a análise e finaliza conforme essa
política. Esquema, identidade e evidências passam pelos validadores existentes.

As métricas da Fase 3 permanecem evidência de piloto. A publicação segue as
regras determinísticas do motor, com o juiz fora desse fluxo. Os experimentos e
o teste reservado permanecem preservados. A interface da Fase 5, o deploy da
Fase 6 e a medição de capacidade de produção seguem no roadmap.

[Roadmap](../roadmap.md) · [ADR 0002](../adr/adr-0002-fila-e-busca-no-postgresql.md) · [ADR 0005](../adr/adr-0005-orcamento-e-custo-da-inferencia.md)
