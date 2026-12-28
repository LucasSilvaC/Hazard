# Motor de IA — problema principal ASRS

Ensaio somente narrativo com prompt `primary-problem-factors.v2` e grafo `hazard-analysis.v2`. O [artefato completo](../../evaluation/experiments/asrs-maintenance-engine-narrative-only-v2.json) registra configuração e hashes. O [ensaio legado com metadados no prompt](benchmark-identity-context-v1.md) permanece separado; a correção de conformidade foi fixada no [plano](plan.md) antes deste lote.

Comparação descritiva com o problema principal histórico; não mede causa raiz, severidade ou segurança operacional.

Estado da execução: **complete**. Calibração esperada: **418**; resultados recebidos: **418**. O teste final permanece reservado, sem inferência ou métricas.

Cobertura de conclusões mecanicamente válidas: **0/418 (0.00%)**. Revisão, falha técnica e ausência contam como abstenção, sem remoção do denominador.

Sem conclusões publicadas, esta execução não demonstra classificação ou extração útil. A fase 2 permanece aberta, mesmo quando o lote está completo. Integração e controles técnicos não substituem esse critério funcional.

## Classificação na calibração

| Modelo | Macro F1 | Accuracy |
| --- | ---: | ---: |
| Classe majoritária | 0.0728 | 0.3421 |
| TF-IDF + regressão logística | 0.3091 | 0.4498 |
| Motor, incluindo abstenções | 0.0000 | 0.0000 |

Diferença de macro F1 motor − regressão logística: **-0.3091**. Medida descritiva condicional a esta execução; sem seleção de configuração pelo resultado.

| Classe | Precisão motor | Revocação motor | F1 motor | F1 baseline | Suporte |
| --- | ---: | ---: | ---: | ---: | ---: |
| Human Factors | 0.0000 | 0.0000 | 0.0000 | 0.5385 | 143 |
| Aircraft | 0.0000 | 0.0000 | 0.0000 | 0.5933 | 84 |
| Procedure | 0.0000 | 0.0000 | 0.0000 | 0.3034 | 99 |
| Company Policy | 0.0000 | 0.0000 | 0.0000 | 0.3333 | 27 |
| Documentation | 0.0000 | 0.0000 | 0.0000 | 0.3284 | 37 |
| Parts and Tools | 0.0000 | 0.0000 | 0.0000 | 0.0667 | 22 |
| Other Operations | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 6 |

### Matriz de confusão do motor

| Referência / predição | Human Factors | Aircraft | Procedure | Company Policy | Documentation | Parts and Tools | Other Operations | __abstain__ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Human Factors | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 143 |
| Aircraft | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 84 |
| Procedure | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 99 |
| Company Policy | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 27 |
| Documentation | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 37 |
| Parts and Tools | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 22 |
| Other Operations | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 6 |

## Estados e operações

| Estado | Relatos |
| --- | ---: |
| completed | 0 |
| review_required | 402 |
| technical_failure | 16 |
| missing | 0 |

Tentativas de inferência no grafo: **665**; respostas do provedor: **649**; tentativas de recuperação: **418**; ciclos de correção: **247**.

Uso retornado pelo provedor: `{"eval_count": 295364, "eval_duration": 3389740606985, "load_duration": 7282115800, "prompt_eval_count": 1086014, "prompt_eval_duration": 78257906992, "total_duration": 3516867630700}`. Uso não retornado em falhas e número de chamadas HTTP de embeddings não são inferidos a partir dos nós do grafo.

### Motivos de revisão

| Motivo | Ocorrências |
| --- | ---: |
| I am absolutely certain that the work I performed on this aircraft involving the elevators was completed 100% correct; and that when this aircraft was released to flight I volunteered to fly on the initial test flight after a complete brief with the company pilot as to the scope and detail of the work done by myself and others. | 1 |
| I am equally as certain that the hardware in question was in fact installed properly; that it was in an airworthy condition; that our company RII Inspector did in fact look at and inspect every phase of this effort; including the hardware in question; and that the cause of its missing from the aircraft is not due to any error on my part. | 1 |
| I am not certain that I am responsible for this occurrence; but the possibility is there. | 1 |
| I am not sure of the exact state of these airplanes and am worried that if left alone the rubbing and chafing could get worse. | 1 |
| I am not sure what is going on. | 1 |
| I asked the supervisor what the protocol is for an event such as this and he was unaware of one in place. | 1 |
| I believe this puts them at danger; and anyone unloading and loading the aircraft in danger; because they do not have access to our AMM (Aircraft Maintenance Manual) and are not qualified on the aircraft. | 1 |
| I cannot confirm if the corrosion was present at the time of the walk around. | 1 |
| I did not feel this was the right way to go; but I was unable to find any other limits for the clevis rod; so [with] the assurance of both Engineering and the Engine desk knowing what we had. | 1 |
| I do not know how I made this error. | 1 |
| I do not know what the corrective actions that were performed at the time. | 1 |
| I do not recall noticing evidence of corrosion on my walk around. | 1 |
| I have supplied the alert bulletin; as well as the AMM references. | 1 |
| I know that opinions have changed a few times over whether or not we should be closing panels but I've always been of the belief that we should always call Maintenance when panels are open. | 1 |
| I wasn't sure; so I made sure the pilot was informed - because we had to have clearance when we left ZZZ1. | 1 |
| I will definitely take more time to make sure my task is accomplished safely and correctly and I will do a better job of concentrating on what I am doing. | 1 |
| I'm not sure about a chain of events leading to dispatching airplane as airworthy which must be grounded due to ongoing repairs. | 1 |
| I'm unsure of the tail number of the aircraft in question. | 1 |
| Improper torque of terminal block nut TB5038 by Technician and single sign-off for Step-4 of the Service Bulletin (SB) 757-30-0019 Work Card. | 1 |
| In the future better lighting and a positive way to identify borescope plugs that have been removed such as a compartmentalized parts box to hold the individual plugs and their hardware while they are out of the engine. | 1 |
| It is unclear whether the AMT's are aware of this issue. | 1 |
| It is unclear whether the ETOPS awareness class itself qualifies the individual for ETOPS status, as the class may not be a formal certification. | 1 |
| It is unclear whether the HCU lockout pin was painted red due to the wind conditions, and whether this caused the streamer to be visible. | 1 |
| It is unclear whether the LMP program is being lost due to AMT interest. | 1 |
| It is unclear whether the MEL procedures to install a strap around the [cargo] door assembly for security would be implemented. | 1 |
| It is unclear whether the MEL/CDL procedures to reflect the safer method to [install a] strap around the [cargo] door assembly for security would be updated. | 1 |
| It is unclear whether the PM on the vehicle does not include the oil bowser. | 1 |
| It is unclear whether the board installed would be accidentally knocked out of place and the 60 pound door could instantly drop on the Ramp employee's head. | 1 |
| It is unclear whether the brake assembly of wheels #3 and #4 was the primary cause of the fire. | 1 |
| It is unclear whether the damage was caused by the manual instructions or by the aircraft's own failure | 1 |
| It is unclear whether the deferral was due to the aircraft's system failure or a procedural issue. | 1 |
| It is unclear whether the events described are directly related to the current case or if they are analogies to other cases. | 1 |
| It is unclear whether the four other engines were released without the Low Pressure (L/P) Fuel filter installed. | 1 |
| It is unclear whether the issue is related to the aircraft's own shadow and reading as a conflict, or if it is a system-level problem. | 1 |
| It is unclear whether the issue was caused by the MEL application or by the aircraft's condition. | 1 |
| It is unclear whether the issue was caused by the wire harness problem or another factor. | 1 |
| It is unclear whether the issue with the B737 MAX is related to the ILS test performed by the First Officer side. | 1 |
| It is unclear whether the issue with the B737 MAX is related to the autopilot and airspeed/altitude indications. | 1 |
| It is unclear whether the issue with the MEL was due to a failure in the Thrust Reverser System or a different maintenance issue. | 1 |
| It is unclear whether the issue with the fastener was caused by the improper use of the Belt Loader or by other factors. | 1 |
| It is unclear whether the maintenance personnel who found the issue were the ones responsible for the deterioration of the rivet and hydraulic leak. | 1 |
| It is unclear whether the placard is a result of an error in the maintenance process or a misalignment issue. | 1 |
| It is unclear whether the quick-disconnect lock was not fully latched and it popped off in flight. | 1 |
| It is unclear whether the red collars were knocked off and put back in the wrong place, as the evidence is not explicitly stated. | 1 |
| It is unclear whether the replacement was successful or if the damage was due to the replacement itself. | 1 |
| It is unclear whether the seating was installed during heavy maintenance or during a non-maintenance period. | 1 |
| It is unclear whether the unsecured seat row was due to a failure in the forward attachment point or an error in the installation process. | 1 |
| It is unclear why this event occurred. | 1 |
| No clear evidence of a primary problem in the narrative. | 1 |
| No definitive evidence is provided for the classification or contributing factors. | 1 |
| No leaks were noticed after accomplishing a 5 minute idle run. | 1 |
| No oil visible in the sight glass. | 1 |
| No positive lockout mechanism. | 1 |
| No specific contributing factors are reported in the narrative. | 2 |
| No specific evidence is provided about the nature or cause of the problem. | 1 |
| One; with an arrow pointing Counter-Clockwise (CCW); [positions] 2; 3; it is not clear who put the numbers on the hub with felt tipped marker. | 1 |
| Similar narratives are unlabeled analogies, never evidence for the current case. | 11 |
| Similar narratives suggest that the issue may have been previously documented, but the evidence is unclear whether the repair was properly documented or if the damage was already deferred. | 1 |
| Similar narratives suggest that the odor may be due to a new engine or maintenance issue, but no definitive evidence supports this classification. | 1 |
| The 6 o'clock position is only identified in the inspection/check figure. It is unclear whether this is a standard or specific reference. | 1 |
| The A; B; and C flight attendants all agreed that we didn't feel safe in an environment where we and our passengers were potentially breathing toxic fumes. | 1 |
| The AMM is clear on what needs to be done (safety measures; such as writing down the time of opening; and also installing hold open locks.) | 1 |
| The AMT has no way of knowing seat availability; etc. | 1 |
| The CBS included a hardware-based test that was incorporated into the program. | 1 |
| The CBS included a new test feature that was not captured in the program. | 1 |
| The ECAM procedure was not followed, but the exact nature of the issue is unclear. | 1 |
| The FOM does not provide any means of determining the correct year of the database because only the first 3 characters of the database ID are decoded. | 1 |
| The FSS system was not working, but the exact cause is unclear. | 1 |
| The First Officer's actions and the QRH procedure are unclear. | 1 |
| The IPC calls for CPN XXX731 unit is effective only for Aircraft Y; [a different A320 aircraft]. | 1 |
| The IPC calls for CPN XXX732 CIDS units were found installed. | 1 |
| The IPC references that part number C20637000 is effective for the aircraft, but the tire assembly is not a proper fit for the Airbus A319/A320, and the MAX stenciling may cause confusion for flight crews. | 1 |
| The IPC states that part #2607825-2 is effective for the aircraft, but the part number C20637000 is available. However, the C20637000 is not interchangeable for P-8 aircrafts, and its effectiveness is tied to the aircraft type (737-900ER) and the stenciled MAX on the tire. | 1 |
| The MEL 24-11-1a states that the respective IDG is disconnected, but the IDG had not been previously disconnected; I decided to use MEL (24-11-1b). | 1 |
| The MEL 24-11-1b states that the respective Gen 1/2 switch is selected to the 'Off' position, but the IDG had not been disconnected; I used MEL (24-11-1b). | 1 |
| The MEL Engineering was again notified of the MEL problem and they have provided access restrictions to the MEL. | 1 |
| The MEL and AMM references are unclear. | 1 |
| The MEL and documentation provided do not clearly state whether the seat was inoperable or not, leading to ambiguity in classification. | 1 |
| The MEL indicates the #2 fuel tank gauge reading is 530 lbs. low. | 1 |
| The MEL procedure is ambiguous and poorly written. | 1 |
| The MEL procedure requires pulling the circuit breaker for SEC (spoiler elevator computer) 3 which renders required ground spoilers 1 and 2 inoperative. | 1 |
| The MEL procedures were applied, but there is uncertainty about whether they were correctly applied. | 1 |
| The MEL required maintenance to secure the door closed with multiple passes of high strength tape then to placard per placarding procedures. | 1 |
| The MEL's listing of the item as 'not installed' may not have been accurate, leading to uncertainty about its validity. | 1 |
| The MELs referred to are not clearly defined, and there is no clear indication of which MEL is being used for placarding an APU Pneumatic System. | 1 |
| The MPM RII list and the Aircraft Maintenance Manual (AMM) reference contradict each other. | 1 |
| The Oil Monitoring Program did not flag the consumption because it is triggering point of 8 quarts added at any given time was not exceeded. | 1 |
| The STAB TRIM was not operable after takeoff, but there is no evidence that it was previously operational. | 1 |
| The THSA stops at .4 when .3 is the limit. | 1 |
| The Work Card provided no partial sign-off for Step-4; which states [to] change the window heat wiring. | 1 |
| The aircraft configuration was not as per the checklists, but there is no evidence that it was previously set to a different configuration. | 1 |
| The aircraft was being operated by the owner and his instructor on [date]. | 1 |
| The aircraft was returned to service. | 1 |
| The aircraft was then turned over to 3rd shift. | 1 |
| The asymmetry was noted in the logbook, but no further details were provided about its cause or impact. | 1 |
| The bin was located over the emergency exit at Row 11 and Row 10 on the left side of the aircraft. | 1 |
| The cabin altitude issue was not clearly tied to a specific pack or system, making it difficult to classify. | 1 |
| The cause of the issue is unclear, as the narrative does not provide sufficient evidence to determine whether the problem was with the CDL or with the maintenance process. | 1 |
| The classification and factors need to be justified based on the current narrative, but there is insufficient evidence to support the classification or the factors reported. | 1 |
| The classification and factors need to be supported by evidence from the current narrative, but no explicit evidence is provided for the classification or factors. | 1 |
| The classification is ambiguous as the narrative does not clearly identify the primary problem as either human factors, aircraft equipment, or other operations. | 1 |
| The classification is ambiguous as there is no clear evidence of a specific problem type or cause. | 1 |
| The classification is ambiguous as there is no clear primary problem reported in the narrative. | 1 |
| The classification is ambiguous because the narrative does not clearly identify a single primary problem, and multiple factors are reported without sufficient evidence to support a definitive classification. | 1 |
| The classification is ambiguous because the narrative does not clearly identify a single primary problem, but rather describes a series of events and possible issues that could be related to human error or system issues. | 1 |
| The classification is ambiguous because the narrative does not clearly identify a single primary problem. | 1 |
| The classification is ambiguous because the narrative does not clearly identify the primary problem as a human factors issue, but rather as a human performance circumstance. | 1 |
| The classification is ambiguous because the narrative does not clearly identify the primary problem as a specific aircraft equipment issue or a maintenance procedure problem. | 1 |
| The classification is ambiguous because the narrative does not clearly identify the primary problem as a specific aircraft equipment or system issue, but rather describes a broader operational or maintenance-related problem. | 1 |
| The classification is ambiguous because the narrative does not clearly identify the primary problem as either a system failure or a maintenance issue, leaving room for interpretation. | 1 |
| The classification is ambiguous because the narrative does not clearly identify the primary problem as either a system failure, equipment issue, or documentation error. | 1 |
| The classification is ambiguous because the narrative does not clearly identify the primary problem as either an aircraft equipment or system problem, but rather as a maintenance procedure issue. | 1 |
| The classification is ambiguous because the narrative does not clearly identify the primary problem as one of the listed categories. | 1 |
| The classification is ambiguous because the narrative does not clearly specify the nature of the aircraft equipment issue. | 1 |
| The classification is ambiguous because the narrative does not clearly specify the primary problem as a single issue, but rather describes a series of events and potential contributing factors. | 1 |
| The classification is ambiguous because the narrative does not clearly specify the primary problem or contributing factors. | 1 |
| The classification is ambiguous because the narrative does not clearly specify the primary problem, and there are multiple contributing factors that could be attributed to different aspects of the situation. | 1 |
| The classification is ambiguous because the narrative does not clearly specify the primary problem, and there is insufficient evidence to determine the exact nature of the issue. | 1 |
| The classification is ambiguous because the narrative does not clearly specify the primary problem, only the context and some general observations. | 1 |
| The classification is ambiguous because the narrative does not clearly specify whether the issue is related to the logbook's content or the overall maintenance process. | 1 |
| The classification is ambiguous because the narrative does not clearly specify whether the issue was caused by the spoiler lock or another factor. | 1 |
| The classification is ambiguous because the narrative does not clearly specify whether the issue was with the duct boots or the ACM. | 1 |
| The classification is ambiguous because the narrative does not clearly specify whether the primary problem is related to aircraft equipment or system issues, but it is clear that the work was performed on aircraft with MD80 models. | 1 |
| The classification is ambiguous because the narrative does not explicitly identify a specific problem or equipment issue, leaving room for interpretation. | 1 |
| The classification is ambiguous because the narrative does not explicitly state the source of the hydraulic fluid or the reason for the leak. | 1 |
| The classification is ambiguous because the narrative does not explicitly state which panel was open or closed, nor does it provide evidence for the specific components involved. | 1 |
| The classification is ambiguous because the narrative does not provide a clear indication of whether the issue was related to the tape being left on the Static Port or if it was a different problem. | 1 |
| The classification is ambiguous due to insufficient evidence for a single primary problem. | 1 |
| The classification is ambiguous due to the lack of clear evidence for the primary problem. | 1 |
| The classification is ambiguous due to the lack of specific evidence for a primary problem. | 1 |
| The classification is based on the current narrative, which does not provide specific evidence for the current case. | 1 |
| The classification is based on the evidence provided, but there is uncertainty about the exact nature of the problem. | 1 |
| The classification is based on the most directly supported information, but there is insufficient evidence to confirm the primary problem. | 1 |
| The classification is based on the presence of a crack in an exposed area, but no further details about its origin or cause are provided. | 1 |
| The classification of the incident is ambiguous as there is insufficient evidence to determine the exact nature of the problem. | 1 |
| The classification of the problem as 'Aircraft Equipment or System Problems' is not definitively supported by the narrative. | 1 |
| The classification of the problem as 'Aircraft Equipment or System Problems' is not definitively supported. | 1 |
| The cleaners finally arrived for the disinfecting process at midnight. | 1 |
| The communication of what proper procedure should be reviewed and discuss before implementing it at zero hour. | 1 |
| The contribution of the RGB S/N XXXX-24 is unclear. | 1 |
| The contribution of the engine being installed on another aircraft is unclear. | 1 |
| The contribution of the second DHC-8-100 arriving in ZZZ is unclear. | 1 |
| The controller that came off was a XXX-16 and the installed replacement controller was a XXX-15. However, the exact part number and installation details are unclear. | 1 |
| The correct part was installed by ZZZ1 Company Maintenance approximately two days later. However, the exact details of the installation process are unclear. | 1 |
| The corrective action ended by stating no fix and that position transducer on the THSA was suspected to be faulty. | 1 |
| The crew reported the C/B popped, but the write-up does not mention it. | 1 |
| The current narrative does not provide a clear classification or specific contributing factors. | 1 |
| The current narrative does not provide clear evidence that the repair was properly documented or that the damage was already deferred. | 1 |
| The current narrative does not provide evidence for the classification of the aircraft as 'Aircraft Equipment or System Problems' or 'Other Operations' (environment, weather, airport, staffing, software/automation, ATC equipment or airspace structure). | 1 |
| The current narrative does not provide evidence for the classification of the aircraft as 'Aircraft Equipment or system problems' or 'Aircraft Procedure or maintenance procedure problems'. It is unclear whether the issue is related to the flap actuator or the hydraulic system. | 1 |
| The current narrative does not provide evidence for the classification of the aircraft as 'Aircraft Procedure or Operational Problems'. | 1 |
| The current narrative does not provide evidence for the classification of the aircraft as 'Company Policy Problems'. | 1 |
| The current narrative does not provide evidence for the classification of the aircraft as 'Documentation, Manuals, MEL, Charts, or Logbook Entry Problems'. | 1 |
| The current narrative does not provide evidence for the classification of the aircraft as 'Human Factors' (reported human performance circumstances). | 1 |
| The current narrative does not provide evidence for the classification of the aircraft as 'Human Factors' or 'Aircraft Equipment or System Problems'. | 1 |
| The current narrative does not provide evidence for the classification of the aircraft as 'Human Factors' or 'Aircraft Equipment/Tools' or 'Documentation' or 'Parts and Tools'. | 1 |
| The current narrative does not provide evidence for the classification of the aircraft system problem. | 1 |
| The current narrative does not provide evidence for the classification of the battery as a 'parts and tools' issue, as it is not explicitly stated that the battery was not properly installed or maintained. | 1 |
| The current narrative does not provide evidence for the classification of the landing gear system failure as a primary problem. | 1 |
| The current narrative does not provide evidence for the classification of the problem as a 'Parts and Tools' issue, as it is not explicitly stated that the flaps were damaged or malfunctioning. | 1 |
| The current narrative does not provide evidence for the classification of the problem as a single, clearly reported circumstance. It appears to describe a situation where the same inspection resurfaced, but there is no clear evidence that this is a single, unambiguous problem. | 1 |
| The current narrative does not provide evidence for the classification of the problem as a single, clearly reported issue. It appears to describe a situation where the aircraft returned with the discrepancy corrected, but there is insufficient information to confirm that this is the primary problem. | 1 |
| The current narrative does not provide evidence for the classification of the problem as a system failure, equipment malfunction, or system failure. | 1 |
| The current narrative does not provide evidence for the classification of the problem as a system or equipment issue, but as a procedure or documentation issue. | 1 |
| The current narrative does not provide specific details about the exact nature of the problem or the exact cause of the issue. | 1 |
| The current narrative does not provide specific details about the exact nature or cause of the primary problem. | 1 |
| The current narrative does not provide specific details about the location or condition of the pressure gauge, making it difficult to classify the issue. | 1 |
| The current narrative does not provide specific details about the root cause of the cabin pressure issue, making it difficult to classify the problem accurately. | 1 |
| The current narrative does not provide specific evidence for the classification of the aircraft equipment or system problem. | 1 |
| The current narrative does not provide specific evidence for the classification of the problem as a human factors issue, aircraft equipment issue, or other operations issue. | 1 |
| The current narrative does not provide specific evidence for the classification of the problem as a human factors issue, aircraft equipment issue, or other operations issue. The classification is ambiguous. | 1 |
| The current narrative does not provide specific evidence for the classification of the problem as a human factors issue, but it does indicate that the event was due to a lack of resources and a rushed environment. | 1 |
| The current narrative does not provide specific evidence of a contributing factor. | 1 |
| The current narrative does not provide specific evidence of a direct causal relationship between the restraining order and the decision to defer. | 1 |
| The current narrative does not provide specific evidence of a primary problem, and the classification is based on the general description rather than concrete details. | 1 |
| The current narrative does not provide specific evidence of a single aircraft or a specific issue, making it ambiguous. | 1 |
| The current narrative does not provide specific evidence of the primary problem being a system failure or a conduit issue. | 1 |
| The current narrative does not provide specific information about the cause of the aircraft darkening. | 1 |
| The current narrative does not provide specific information about the contributing factors to the problem. | 1 |
| The current narrative does not provide specific information about the exact reason for the discrepancy between the policy and the actual situation. | 1 |
| The current narrative does not provide specific information about the tags' current status or their relevance to the problem. | 1 |
| The current narrative does not provide sufficient evidence to classify it as a single problem, and there is uncertainty about its classification. | 1 |
| The current narrative does not provide sufficient evidence to classify the problem as a clear issue. | 1 |
| The current narrative does not provide sufficient evidence to classify the problem as a specific aircraft equipment issue. | 1 |
| The current narrative does not specify the nature or extent of the pin failure, making it ambiguous. | 1 |
| The current narrative does not specify whether the issue was due to a failure in the oxygen system or a human error, making it unclear. | 1 |
| The cyan advisory message and its relation to the QRH procedure are ambiguous. | 1 |
| The damage to the RH upper cowl was noted. | 1 |
| The decision to continue was based on the fact that the maintenance action was a repair to the gear, not an actual problem with the gear, and the procedure followed was incorrect. | 1 |
| The decision to defer the write up is ambiguous. | 1 |
| The deferral was completed on DATE and due DATE1, but there was no immediate reply, which may indicate incomplete or delayed processing. | 1 |
| The disconnect in static system plumbing is a contributing factor, but its exact nature and impact are not clearly defined. | 1 |
| The documentation error is unclear whether it refers to the preflight or the 337. | 1 |
| The documentation trail showed to me; shows differently. | 1 |
| The event occurred most likely due to distractions on my part. | 1 |
| The evidence provided does not specify the cause of the issue, leaving it ambiguous. | 1 |
| The evidence provided is general and does not directly support a specific classification, making it uncertain. | 1 |
| The exact cause of the asymmetry is unclear, as no further information is available. | 1 |
| The exact cause of the damage is not specified in the narrative | 1 |
| The exact cause of the damage is not specified, making it difficult to determine if the replacement was effective. | 1 |
| The exact cause of the discrepancy is not specified in the narrative. | 1 |
| The exact cause of the problem is not definitively identified. | 1 |
| The exact cause of the problem is unclear, as no definitive evidence is provided. | 1 |
| The exact contribution to the problem is not clearly documented. | 1 |
| The exact nature of the fault codes' presence is unclear. | 1 |
| The exact nature of the issue is unclear, as the narrative does not specify whether the problem was with the CDL procedure itself or with the maintenance process. | 1 |
| The exact nature of the issue is unclear. | 2 |
| The exact nature of the primary problem is unclear. | 1 |
| The exact nature of the problem (e.g., whether it was a hardware issue or a system issue) is not clearly defined. | 1 |
| The exact nature of the problem is unclear, as the narrative does not specify whether the issue was with the ducting installation or another component. | 1 |
| The exact nature of the problem is unclear, as the narrative does not specify whether the wires were incorrectly connected or if the assembly was improperly reassembled. | 1 |
| The exact nature of the problem is unclear. | 1 |
| The exact nature of the red collars' position is not clearly documented. | 1 |
| The exact nature of the system checks and their results is unclear. | 1 |
| The exact nature of the tooling issue is unclear. | 1 |
| The exact reason for the deferral is unclear. | 1 |
| The exact reason for the difficulty in spotting the switches is unclear. | 1 |
| The exact reason for the rudder trim issue is unclear. | 1 |
| The exact reason for the three-day period of inactivity is unclear, as no specific details were provided. | 1 |
| The exact reason for the valve being in the closed position is not clearly stated. | 1 |
| The exact source or cause of the oil is unclear. | 1 |
| The extent of damage throughout the B767-300 fleet is unknown. | 1 |
| The extra vortilons were from installation of a MAX leading edge. | 1 |
| The factors provided are not clearly supported by the narrative. | 1 |
| The factors reported are not all clearly supported by the narrative, and some are inferred or speculative. | 1 |
| The factors reported are not all clearly supported by the narrative. | 1 |
| The factors reported are not clearly supported by the narrative, and some details are speculative. | 2 |
| The factors reported are not clearly supported by the narrative, as some details are speculative or not directly tied to the primary problem. | 1 |
| The factors reported are not clearly supported by the narrative, as some details are speculative or not explicitly stated. | 1 |
| The factors reported are not clearly supported by the narrative, as they are inferred rather than directly stated. | 1 |
| The factors reported are not clearly supported by the narrative, as they are more descriptive of actions rather than the primary problem itself. | 1 |
| The factors reported are not clearly supported by the narrative, as they are not directly tied to the primary problem. | 1 |
| The factors reported are not clearly supported by the narrative, leaving room for uncertainty. | 1 |
| The factors reported are not clearly supported by the narrative. | 1 |
| The factors reported are not sufficiently detailed or specific to support a definitive classification. | 1 |
| The factors reported are not sufficiently detailed or supported by evidence from the narrative. | 1 |
| The factors reported are not sufficiently detailed to support a definitive classification. | 1 |
| The failure of maintenance up-line to open the crew oxygen shut-off valve is not explicitly reported. | 1 |
| The failure to follow these rules by the previous owner/operator led to the problem we have today. | 1 |
| The ferry permit did no address the MACH Trim issue. The safety department agreed this was a difficult scenario. | 1 |
| The fire indication was not indicated on displays. | 1 |
| The fire was extinguished, but the exact cause remains unclear. | 1 |
| The flat on adapter housing is 6 o'clock position. However, the 6 o'clock position is only identified in the inspection/check figure. It is unclear whether this is a standard or specific reference. | 1 |
| The fueling equipment made contact with the aircraft, but the exact nature of the contact is unclear. | 1 |
| The fumes were very strong and concentrated causing me to experience a headache and throat irritation. | 1 |
| The helicopter does not conform to the approved installed STC equipment and previously approved (by XXX/field approval) replacement items. | 1 |
| The hoses were not attached to the fire extinguishers, but the exact reason for this is unclear. | 1 |
| The in climate weather that we were having yesterday. | 1 |
| The inability to operate the APU during the gate start was due to a failure of the Static Inverter I, which was cleared by Maintenance Control. However, the failure was identified as a repeat write-up, which may indicate repeated issues. | 1 |
| The inability to operate the aircraft during the gate return was due to a failure of the Static Inverter I, which was cleared by Maintenance Control. However, the failure was identified as a repeat write-up, which may indicate repeated issues. | 1 |
| The information provided is general and does not specify the exact contributing factors or their nature. | 1 |
| The information provided is general and does not specify the exact nature or cause of the issue, leading to uncertainty. | 1 |
| The information provided is general and does not specify the exact nature or cause of the issue. | 1 |
| The information provided is general and does not specify the exact nature or cause of the problem. | 1 |
| The information provided is incomplete and does not specify the exact nature or cause of the issue. | 1 |
| The information provided is unclear whether the intent of the MELs is to run the APU or to use the MEL for placarding purposes. | 1 |
| The instructor did not know any of these items; which I feel contributed to the loss of control. | 1 |
| The internal safety is intended to prevent the pumps from accidentally being turned off. | 1 |
| The issue is not clearly defined as a single primary problem, and there is insufficient evidence to classify it as a single problem. | 1 |
| The issue is unclear whether it was a system indicator light issue or a system annunciator panel issue. | 1 |
| The issue is unclear whether it was due to the C/B or another problem. | 1 |
| The issue of complacency is understood, but there is no evidence to support the claim of a specific issue. | 1 |
| The lack of compatible fixture brackets for the stand is a contributing factor, but it is not definitively proven that the fixture was not used in a way that caused the issue. | 1 |
| The lack of compliance with the task card in this particular instance is directly related to the time crunch of the flight schedules as it usually is in Line maintenance. | 1 |
| The lack of experience and knowledge on behalf of Mechanics Y and Z may have contributed to the incident. | 1 |
| The lackadaisical approach to such a serious malfunction should seriously erode the confidence in our maintenance organization following approved policies; procedures and best practices to maintain a high level of safety. | 1 |
| The logbook had a sign off from the night before of a periodic inspection and the aircraft was signed back into service. | 1 |
| The logbook note was not provided in the narrative. | 1 |
| The message was latched and would not clear. Maintenance had informed us that the battery had been changed in the aircraft and the system was asking for a system test that it was not able to perform. | 1 |
| The narrative also does not specify whether the oily substance was applied to the smoke detectors in all cargo bays or only some, which could affect the classification. | 1 |
| The narrative contains ambiguous or insufficient evidence for classification. | 1 |
| The narrative does not provide evidence for any clear contributing factors. | 1 |
| The narrative does not provide evidence for the classification of the aircraft as 'Company Policy' or 'Other Operations' or 'Documentation' or 'Parts and Tools'. | 1 |
| The narrative does not provide evidence for the classification of the current problem as Human Factors, Aircraft, Procedure, Company Policy, Documentation, Parts and Tools, Other Operations, or any other classification. It is unclear whether the problem is related to human performance circumstances, aircraft equipment, or other operations. | 1 |
| The narrative does not provide specific details about the cause of the issue, making it difficult to classify the problem. | 1 |
| The narrative does not provide specific details about the cause of the tail pipe fire or the oil servicing process. | 1 |
| The narrative does not provide specific evidence for the classification of the cabin altitude issue as a maintenance issue. | 1 |
| The narrative does not provide specific information about the PM schedule or its implementation. | 1 |
| The narrative does not provide specific information about the actual qualifications or training required for ETOPS status. | 1 |
| The narrative does not provide specific information about the nature or quantity of the oily substance, nor does it specify whether it was applied to the smoke detectors in question. This makes it difficult to classify the issue with certainty. | 1 |
| The narrative does not provide specific information about the reason for the marking issue, making it difficult to classify the contributing factors. | 1 |
| The narrative does not provide specific information about the root cause of the rudder trim issue. | 1 |
| The narrative does not provide specific information about the washer's state or its removal from the tire. | 1 |
| The narrative does not provide sufficient evidence to classify the battery as a 'human factors' issue, as it is not related to human performance or maintenance procedures. | 1 |
| The narrative does not provide sufficient evidence to classify the issue as a definitive primary problem. | 1 |
| The narrative does not provide sufficient evidence to classify the problem as a known issue or as a documented problem. | 1 |
| The narrative does not specify the contributing factors to the problem, such as the cause or the nature of the issue. | 1 |
| The narrative does not specify the exact cause or root cause of the issue, making it ambiguous in classification. | 1 |
| The narrative does not specify the exact contributing factors to the classification as a human factors issue, but it does indicate that the event was due to a lack of resources and a rushed environment. | 1 |
| The narrative does not specify the exact contributing factors to the problem, leaving it ambiguous. | 1 |
| The narrative does not specify the exact nature of the problem or provide evidence for the classification as a human factors issue. | 1 |
| The narrative does not specify the exact type of aircraft or the system involved. | 1 |
| The narrative does not specify whether the darkening was due to the aircraft's own systems or external factors. | 1 |
| The narrative does not specify whether the issue was caused by the Aft Pressure Bulkhead or the cabin VSI, leaving the classification uncertain. | 1 |
| The narrative does not specify whether the oil quantity was a direct result of the engine's operation or a consequence of the situation itself. | 1 |
| The narrative is ambiguous in its classification and evidence, as it does not clearly identify the primary problem or contributing factors. | 1 |
| The narrative is ambiguous in its classification and lacks clear evidence for the contributing factors. | 2 |
| The narrative is an analog to a similar case, not a direct evidence of a primary problem. | 1 |
| The narrative is general and does not specify whether the problem is due to the current maintenance procedures or if it is an accident. | 1 |
| The narrative is incomplete and contains only general statements about the problem, leaving room for ambiguity in the classification. | 1 |
| The narrative is incomplete and contains some truncated information, which limits the ability to extract clear contributing factors. | 1 |
| The narrative is incomplete and does not fully address the contributing factors. | 1 |
| The narrative is incomplete and does not fully justify the classification. | 1 |
| The narrative is incomplete and does not fully support classification. | 1 |
| The narrative is incomplete and lacks the necessary evidence to justify a definitive classification. | 1 |
| The narrative is not sufficiently detailed to justify classification. | 1 |
| The noise problem is still present, but the exact cause and extent are unclear. | 1 |
| The note at the end of the 'Maintenance Procedure' (Note: If there is no relief for a particular emergency equipment; dispatch is not permitted); should be repeated at the end of all three sections of the MEL; 'Remarks and Exceptions'; 'Maintenance Procedures'; and 'Flight Crew Procedures' as a double-check to ensure Maintenance has done it's job correctly in regards to non-deferrable emergency equipment. | 1 |
| The note regarding the bearing is vague and relies solely on the image given. | 1 |
| The outcome of the write-up is uncertain. | 1 |
| The overspeed warning was set to 'Gear Down' but the page was 'blued out' and no access to reset the warning to 'Norm'. Boeing was conferenced in and concluded item can only be reset on the ground. | 1 |
| The oxygen cylinder valve was partially open, but the exact nature of the issue (whether it was a partial closure or a malfunction) is unclear. | 1 |
| The oxygen mask was disconnected, but no further details are provided about the cause or how it was resolved. | 1 |
| The oxygen pressure was decreasing, but the exact cause and extent of the issue are not clearly documented. | 1 |
| The pilot's decision to report the problem in ZZZ2 is not clearly linked to the primary problem of the aileron system. | 1 |
| The placard's accuracy is not specified, making it difficult to determine its cause. | 1 |
| The policy is ambiguous as it depends on the location of the part, which is not specified. | 1 |
| The possibility of a very slow bleed off of fluid is uncertain. | 1 |
| The possibility remains, but there is insufficient evidence to confirm the exact number or presence of such engines. | 1 |
| The practice is unclear whether it is allowed or illegal, depending on the specific context and local management's interpretation. | 1 |
| The presence of a cannon plug over the Stepper Motor suggests a possible issue, but the lack of clear evidence for the primary problem makes this classification uncertain. | 1 |
| The presence of multiple cannon plugs and their removal may indicate a potential issue, but no definitive evidence supports the classification of the problem as a primary issue. | 1 |
| The presence of multiple cues indicating the seat was inoperative and should not be occupied (the sticker; the summary of deferred items sheet; and the DO NOT OCCUPY placard) is unclear whether they were used to indicate the seat's inoperability. | 1 |
| The presence of multiple factors (disassembly, wire reassembly, power testing) indicates a complex issue, making it difficult to classify the problem as a single contributing factor. | 1 |
| The presence of no instructions for the sling is a contributing factor, but it is not definitively proven that the sling was not used in a way that caused the issue. | 1 |
| The presence of the HCU lockout pin and its location in the motor may have been a result of the wind, but there is no direct evidence to confirm this. | 1 |
| The presence of the tang washer on the tire may be an indicator of the previous installation, but there is no direct evidence that this washer was installed or removed. | 1 |
| The previous proposal failed validation. Reconsider the CURRENT narrative and return a new proposal satisfying the schema and exact evidence requirements. | 1 |
| The problem did not replicate until we were in the air. | 1 |
| The problem was not resolved before the end of shift. | 1 |
| The problem was written up day prior and taken care of by Maintenance but as far as I can tell was not flown. | 1 |
| The procedures should be the same; it changed 4-5 times that week alone. | 1 |
| The protocol for traveling to ZZZ is to have a COVID test within an XX hour period of departure time. | 1 |
| The reason for the conversation about the bags is unclear. | 1 |
| The reason for the difficulty in releasing the tow bar is unclear. | 1 |
| The reason for the headset issue is unclear. | 1 |
| The red 'Do not operate' tag was not on the thrust levers and no entry was in the logbook indicating any maintenance was necessary. | 1 |
| The removal from storage workcard was not issued before flight. | 1 |
| The report does not provide specific information about the root cause of the MEL issue. | 1 |
| The report does not specify whether the noise is related to the door seal or other components. | 1 |
| The report is ambiguous due to incomplete information about the damage and its documentation. | 1 |
| The report is unclear due to insufficient details about the inspection process and documentation. | 1 |
| The reported problem was with the aileron system, but the narrative does not explicitly state whether this was the primary problem or if it was a secondary issue. | 1 |
| The right gear collapsed upon entering the grassy area. | 1 |
| The runway in use had a 10-15 [Knot] crosswind while the owner was practicing landings. | 1 |
| The same crew reassembled the engine in what they thought was the correct location of the blades. | 1 |
| The smell was detectable by myself; the D flight attendant; the A flight attendant and at least 2 passengers causing eye irritation; headache and nausea for me; and a headache for the D. | 1 |
| The specific cause of the issue is not definitively identified. | 1 |
| The specific contributing factors are not clearly identified. | 1 |
| The specific nature of the FOD or tool inspection is unclear. | 1 |
| The specific nature of the screwdriver's potential issue is unclear. | 1 |
| The support that was not connected had to remain disconnected so the Cannon plugs could be maneuvered into position. | 1 |
| The system broke down and needs to be looked at. | 1 |
| The tags are dated and from another company, but there is no evidence to confirm their validity or relevance to the current situation. | 1 |
| The thrust reverser was locked-out when it was not required; nor documented as such. | 1 |
| The uncertainty arises from the lack of clear evidence about the leak's origin or the mechanics involved. | 1 |
| The vibration was not clearly identified as a problem, and the evidence is incomplete. | 1 |
| The washer was found on the old wheel assembly in the tire shop and a new washer was robbed from [another aircraft] and placed on the #1 wheel assembly. | 1 |
| The work card step only indicated; if necessary; invert the articulation nut. | 1 |
| The work performed was done after a 24-hour Leak Check had been performed and signed-off. | 1 |
| The workcard does not provide guidance to create a discrepancy or issue the removal from storage workcard before flight. | 1 |
| There is insufficient evidence to determine if the replacement of the brake assembly played a role in the fire. | 1 |
| There is insufficient evidence to determine the specific oil source or cause. | 1 |
| There is no clear evidence of a definitive problem or contributing factor reported in the narrative. | 1 |
| There is no clear evidence to support that the practice is illegal or unsafe. | 1 |
| There is no clear indication of whether the oil quantity was a direct consequence of the engine's operation or a result of the situation itself. | 1 |
| There is no record entry regarding installed monitors/video switching unit being properly documented and no record of the 'aux box' configuration being changed. | 1 |
| There is speculation that the replacement overhead panel costs [Thousands of] dollars. | 1 |
| There were many threats in this scenario: The supplemental procedure did not address the MACH Trim. The supplemental procedure did not address what happens when the CB 2F5 is pulled that we would lose the MACH Trim. Our Vol II specifically says that the MACH Trim will be operative with 1 STAB Channel engaged and operative. | 1 |
| There were scribed marks on the hub which we did not see. | 1 |
| Uncertain | 1 |
| Uncertain whether the crew changed the tire and the logbook entry was due to the work being done. | 1 |
| Uncertain whether the logbook entry was due to a mistake or due to the work being done. | 1 |
| Uncertainty in the current narrative about the exact origin or severity of the odor. | 1 |
| ambiguous | 210 |
| corrections_exhausted | 192 |
| quote_not_found | 192 |
| the FO side data came back; the Captain side never did once it was gone | 1 |
| the accumulator damaged due to not doing the MEL procedure properly | 1 |
| the autoland system deferral may have been improperly implemented | 1 |
| the check valve | 1 |
| the flexible drain line to the inboard nacelle | 1 |
| the yellow system pump | 1 |
| the yellow system reservoir | 1 |

### Erros técnicos, inclusive recuperados

| Motivo | Ocorrências |
| --- | ---: |
| context_limit | 15 |
| output_limit | 1 |

Cobrança de API na execução Ollama local: **US$ 0**. Hardware e energia não foram monetizados.

## Protocolo e reprodução

O [protocolo fixado antes da execução](plan.md) usa as sete classes da taxonomia v0, índice exclusivamente de desenvolvimento e todas as consultas da calibração. O [baseline preservado](../dataset/benchmark.md) foi comparado pelas predições já armazenadas, sem retreino ou alteração de dados.

A matriz usa referências nas linhas, sete classes e uma coluna adicional de abstenção nas colunas. As métricas por classe usam suporte integral, inclusive quando o motor se abstém. Ausência de exemplos numa classe resulta em F1 zero, sem mudar o denominador da macro F1.

Presença literal de citações não demonstra sustentação semântica: `evidence_semantics=not_assessed`. Não há conjunto especializado de fatores/evidências anotados nem julgamentos suficientes para Recall@K ou alegação de qualidade da recuperação. Esta separação aleatória histórica não estima generalização temporal ou uso operacional.

SHA-256 do manifesto: `fe1afb267c588e0f5b1bfde68cc8038878f950ccf16adff1961a542aad994ff0`. SHA-256 do baseline: `47ef4709567e1c38da59929787743c7a08059ad4657f7097755ad6259b12076e`.

O artefato JSON registra configurações homogêneas de grafo, prompt, modelo e índice, predições sem narrativas, estados, falhas, cobertura e uso observado. Resultados misturando configurações, identidades incompatíveis ou evidências inválidas são rejeitados antes da pontuação. Instalação e comandos estão no [README do worker](../../apps/ai-worker/README.md).
