# Exemplos predefinidos — experimento funcional v3

Exemplos escolhidos antes das respostas, sem seleção por acerto. Conferência documental de pesquisa; não é avaliação especializada. Publicação significa validade mecânica. Abstenção do modelo não prova ambiguidade intrínseca.

O fator de 1000034 que preserva `but we missed...` conserva a atribuição ao relator. O fator que pede revisão do IPC é ação corretiva indevidamente selecionada; não é demonstração de circunstância contribuinte correta.

## Desenvolvimento

### 1000034

Estado: `completed`.

Classificação: **Documentation**.

> The IPC should be revised to show that only P/N (767-XXX-51G1) is effective for that aircraft; at the #2 slat position.

> Our Illustrated Parts Catalog (IPC) showed that Part Number (P/N) XXX-51G was 'Effective'; but we missed the part about being modified for winglet aircraft.

Fator selecionado: The IPC should be revised to show that only P/N (767-XXX-51G1) is effective for that aircraft; at the #2 slat position.

> The IPC should be revised to show that only P/N (767-XXX-51G1) is effective for that aircraft; at the #2 slat position.

Fator selecionado: Our Illustrated Parts Catalog (IPC) showed that Part Number (P/N) XXX-51G was 'Effective'; but we missed the part about being modified for winglet aircraft.

> Our Illustrated Parts Catalog (IPC) showed that Part Number (P/N) XXX-51G was 'Effective'; but we missed the part about being modified for winglet aircraft.

### 1000414

Estado: `review_required`.

Motivos registrados pelo motor (sem validação semântica): ambiguous; The narrative describes a potential issue with the Maintenance Manual reference but does not explicitly state a primary problem category (e.g., Aircraft, Procedure, Documentation, etc.) that matches the taxonomy v0 classes.

### 1000891

Estado: `review_required`.

Motivos registrados pelo motor (sem validação semântica): ambiguous; The narrative describes a specific equipment failure (DFDAU part not matching effectivity) but does not explicitly state the primary problem category. The problem involves part effectivity, which could relate to Documentation (manuals, IPC) or Parts and Tools (incorrect part installed). However, the narrative does not clearly specify whether the issue is a documentation problem, a parts problem, or a human factors issue. The reporter mentions relying on the Open Maintenance Item list instead of checking the IPC, which suggests a documentation or procedure issue, but the primary problem category is not explicitly labeled.

### 1001912

Estado: `review_required`.

Motivos registrados pelo motor (sem validação semântica): ambiguous; The narrative describes a caution message that appears and disappears but does not explicitly state the primary problem category (e.g., Aircraft, Human Factors, etc.)

### 1001937

Estado: `review_required`.

Motivos registrados pelo motor (sem validação semântica): ambiguous; The narrative describes a takeoff rejection due to missing airspeed tape, but does not explicitly state the primary problem category (e.g., Aircraft, Human Factors, etc.). The reporter mentions that pitot covers were installed and should have been notified during walk-around, but the core issue is the missing airspeed tape during takeoff. The similar narratives focus on pitot cover policy violations and airworthiness releases, but the current narrative does not specify the problem category. Without explicit labeling of the primary problem (e.g., 'Aircraft' for equipment failure), the classification remains ambiguous.

### 1003163

Estado: `review_required`.

Motivos registrados pelo motor (sem validação semântica): ambiguous; Multiple primary problems are described: hydraulic system over-service, fluid leak, system pressure issues, and maintenance oversight. The narrative describes both a maintenance action (removing fluid from over-serviced systems) and a subsequent leak that caused system pressure issues. The primary problem could be related to Aircraft (hydraulic system failure), Parts and Tools (leaking fluid), or Documentation (failure to notice leaks). However, the narrative does not explicitly state which of these is the primary problem. The leak is described as a result of maintenance action, but the root cause of the leak (e.g., improper maintenance procedure, faulty part) is not specified. The narrative also mentions that Contract Maintenance failed to notice the leak, which could point to Human Factors or Documentation issues. Without explicit classification of the problem as one of the taxonomy categories, the classification is ambiguous.

### 1711925

Estado: `review_required`.

Motivos registrados pelo motor (sem validação semântica): quote_not_found; corrections_exhausted

## Calibração

### 1000806

Estado: `review_required`.

Motivos registrados pelo motor (sem validação semântica): offset_mismatch; corrections_exhausted

### 1001400

Estado: `review_required`.

Motivos registrados pelo motor (sem validação semântica): ambiguous; The narrative describes a potential manufacturing issue with bushings but does not explicitly state the primary problem category (e.g., Aircraft, Parts and Tools, etc.)

### 1003311

Estado: `review_required`.

Motivos registrados pelo motor (sem validação semântica): ambiguous; The narrative describes multiple failures in procedures but does not explicitly state which category they fall under (e.g., Procedure, Documentation, Parts and Tools). The narrative mentions policy and procedure violations but does not specify the exact primary problem category.

A narrativa de desenvolvimento 1711925 tem 11.941 caracteres e foi enviada integralmente. A revisão por `quote_not_found` após correção preserva o bloqueio de citações inexatas. Não há métrica especializada de fatores ou Recall@K. Os agregados dos 418 casos estão no [benchmark funcional](benchmark-functional-v3.md).
