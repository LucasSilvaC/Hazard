# Motor de IA — problema principal ASRS

**Ensaio legado com desvio de protocolo:** o prompt v1 enviou identificador, grupo, versão e hash da narrativa em messages e identidade no JSON Schema. Não há demonstração de vazamento de rótulos ou influência nos resultados; esse conteúdo adicional impede usar este ensaio como demonstração estrita de inferência somente narrativa. O lote bruto foi preservado integralmente. A correção e o segundo ensaio estão descritos no [protocolo](plan.md). Os hashes de fontes deste artefato correspondem à pontuação anterior à correção de código; a geração original ocorreu na mesma árvore local sem commits, conforme o registro de execução.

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
| review_required | 347 |
| technical_failure | 71 |
| missing | 0 |

Tentativas de inferência no grafo: **582**; respostas do provedor: **511**; tentativas de recuperação: **418**; ciclos de correção: **164**.

Uso retornado pelo provedor: `{"eval_count": 301566, "eval_duration": 1659660713998, "load_duration": 23488141200, "prompt_eval_count": 996860, "prompt_eval_duration": 111962953986, "total_duration": 1857758846800}`. Uso não retornado em falhas e número de chamadas HTTP de embeddings não são inferidos a partir dos nós do grafo.

### Motivos de revisão

| Motivo | Ocorrências |
| --- | ---: |
| After hanging up he informed me that the ACP requested that we go to a different airport due to another aircraft being available to complete this trip. | 1 |
| Ambiguity in the classification and lack of definitive factors. | 1 |
| Any one of these latent failures prevents the locking solenoid pawl from retracting out of the interior cabin door handle recess and prevents the user from moving the interior door handle. | 1 |
| Any particular meaning of the remaining numbers is not provided; so this incident could have been prevented if the flight crew had been given the means to verify the correct year of the database and if the preflight procedures required such verification. | 1 |
| Building Maintenance and Line Maintenance Management have been seeking a suitable location to move this operation but have had multiple roadblocks finding available space. | 1 |
| Due to a brake fault message; among other issues; we decided it would be safest to come to a stop on the runway and be towed off. | 1 |
| Due to the early operating hours; there wasn't an immediate reply. | 1 |
| Due to the inoperative APU associated with the MAU 3A fail we were only on battery power to the gate. | 1 |
| Due to the inoperative spoilers; speed brakes; brake fault; and other system degradations so we requested a wider base pattern and slowed earlier to ensure a stable flaps full approach as directed by the QRH. | 1 |
| During check flights we discovered Maintenance Manuals on company Web site was not current. We notified [the company] and was informed that current revision will be installed. | 1 |
| I accept full responsibility for the incident and damage. | 1 |
| I am not certain that I am responsible for this occurrence; but the possibility is there. | 1 |
| I am not sure of the exact state of these airplanes and am worried that if left alone the rubbing and chafing could get worse. | 1 |
| I believe that a PA INOP is 'not' a no-go. A missing intercom should be a no-go item. | 1 |
| I cannot directly address why this event occurred. | 1 |
| I decided that the weather conditions present and forecast at the departure and destination and enroute structures would not require use of the TKS system for inflight icing. | 1 |
| I did not feel this was the right way to go; but I was unable to find any other limits for the clevis rod; so [with] the assurance of both Engineering and the Engine desk knowing what we had. | 1 |
| I did not find a document in work to change the program and couldn't find one. | 1 |
| I do not know how I made this error. | 1 |
| I don't know what all actions other people had to do; but I was advised by my Supervisor to fill out a report. | 1 |
| I found out our Maintenance Manager pulled the airplane from service before revenue flight to correct the problem; thus leading to a fact finding meeting. | 1 |
| I have no recollection of exact aircraft and night of event occurrence. | 1 |
| I informed my manager immediately using an email about the incident. | 1 |
| I know that opinions have changed a few times over whether or not we should be closing panels but I've always been of the belief that we should always call Maintenance when panels are open. | 1 |
| I looked at the logbook and saw in the lower right corner 'MTO W/O Closed' with the 'YES' circled. | 1 |
| I should've paid more attention to the QRH procedure that the First Officer was reading. | 1 |
| I was able to procure the splices on the airfield. I was offered an automotive crimper and a hair dryer to complete the task. | 1 |
| I was not otherwise familiar with the system. | 1 |
| I was offered an automotive crimper and a hair dryer to complete the task. I declined. | 1 |
| I was unaware that there was a problem with the repair until after my days off. | 1 |
| I was unsure if this was a valid deferral and contacted our director of operations for clarification. | 1 |
| I'm not sure if they signed off the logbook prior to actually completing the inspections or if someone just forgot to close up after they were completed. | 1 |
| I'm not sure if you've worn a mask and spoken through a megaphone; but that's not really a reliable means of communication with a mask on. | 1 |
| I'm unsure of the tail number of the aircraft in question. | 1 |
| In hind sight; I should have done a better job of checking a system and general area before operationally checking the system. | 1 |
| In order to open the cabin door when one of the first three conditions exist: Battery power must be cycled off and back on to release the solenoid, there is a 4 - 5 second window to open the door before the locking solenoid activates again, and the door can be opened using the outside cabin door handle. | 1 |
| In the event the instructions are not clear and there is any doubt on actions that should be taken; personnel performing the task should stop immediately and ask for help or contact the manufacturer to gain a better understanding of the task at hand. | 1 |
| It is a relatively easy task to perform and I double and in fact; triple checked my work on this task before my shift was over. | 1 |
| It is my belief that since we have been doing the Phase-A and Phase-B Inspections that this task has been overlooked. | 1 |
| It is unclear whether [Maintenance's] dismissive approach to an oil leak is the primary problem or if other factors contribute to the issue. | 1 |
| It is unclear whether the 14th Right Duct issue was caused by the right engine or the fire loops wiring. | 1 |
| It is unclear whether the AMT's are aware of the specific reset window requirement. | 1 |
| It is unclear whether the AMT's are aware of this reference change. | 1 |
| It is unclear whether the FAA-8130 tag from our Air Carrier was issued for either part [Flap-Flaperon]. | 1 |
| It is unclear whether the Flap and Flaperon were sent to the Shop and the proper inspection was accomplished. | 1 |
| It is unclear whether the MEL status conflict was due to a conflict between the MELs or if it was a result of the MELs themselves. | 1 |
| It is unclear whether the Standby ADI was unreliable and giving false indications based on the information provided. | 1 |
| It is unclear whether the air distribution duct and gasper ventilation ducts accumulated debris from years of operation. | 1 |
| It is unclear whether the aircraft manufacturer's amendment is directly related to the incident or if it is a separate issue. | 1 |
| It is unclear whether the aircraft was released as expected. | 1 |
| It is unclear whether the company parts tracking tag and P/N tags were put on these two units. | 1 |
| It is unclear whether the current narrative supports a classification of 'Human Factors' or another class. | 1 |
| It is unclear whether the debris appeared to be relatively new and may have been dislodged from recent Maintenance operations. | 1 |
| It is unclear whether the debris was cleared in a manner that would be considered an approved method to verify the pitot tube was cleared. | 1 |
| It is unclear whether the error in fueling was due to a calculation error or a procedural mistake. | 1 |
| It is unclear whether the events described are directly related to the primary problem of the narrative. | 1 |
| It is unclear whether the issue was caused by the MEL being improperly applied or if it was a separate problem. | 1 |
| It is unclear whether the issue was caused by the aircraft picking up its own shadow and reading it as a conflict, or if it was a different problem. | 1 |
| It is unclear whether the issue was caused by the hydraulic system or other factors. | 1 |
| It is unclear whether the issue with the autopilot is related to the system itself or to the pilot's actions. | 1 |
| It is unclear whether the issue with the circuit breakers was caused by the service performed at the same time or by other factors. | 1 |
| It is unclear whether the leak was caused by the shutoff valve itself or by other factors. | 1 |
| It is unclear whether the maintenance personnel who found the issue were the ones responsible for the problem. | 1 |
| It is unclear whether the reason for the blades being changed is related to residual oil/grease or another factor. | 1 |
| It is unclear whether the reported ECAMS counter was effective in making the deferral moot. | 1 |
| It is unclear whether the screw-on tool was used in a different context than the previous incidents. | 1 |
| It is unclear whether the screw-on tool was used in conjunction with training or if it was used in a different context. | 1 |
| It is unclear whether the spill was caused by the previous crew or an unknown individual. | 1 |
| It is unclear whether the unsecured seat row was caused by the forward attachment point being improperly positioned or by an unrelated issue. | 1 |
| Lack of communication between Engine Program Manager and Lead Mechanic. | 1 |
| Manpower constraints don't make this a certainty. | 1 |
| More careful monitoring of paperwork; signoffs and proper procedures. | 1 |
| More focus and attention to detail when signing off work performed will prevent incidents like this from happening in the future. | 1 |
| Most of the bushings are found in [Stores] Kit XXX [Parts Bin] for the Maintenance Base; since this is a common repair at every [C-Check] visit. | 1 |
| Multiple departments were involved in this incident and I cannot comment on how Engineering determined what limits to use for the damage. | 1 |
| Neither one of us ever checked the manual; just took Manager's word that an overtorqued engine is serviceable. | 1 |
| Neither the shop technicians nor the flight crew caught this error until a flight was attempted. | 1 |
| No clear evidence is provided about the specific cause of the high engine oil temperature. | 1 |
| No clear evidence of a primary problem reported in the narrative. | 1 |
| No further damage was done to aircraft; people; or property on the ground. | 1 |
| No other contributing factors are reported. | 1 |
| No specific contributing factors are reported for the classification. | 1 |
| No specific contributing factors are reported for the current case. | 2 |
| No specific contributing factors are reported for the primary problem. | 1 |
| No specific contributing factors are reported in the narrative. | 1 |
| No supplemental or 'unannunciated' checklist were available. | 1 |
| Not sure if the PM on the vehicle does not include the oil bowser. | 1 |
| Safety and in accordance with procedures should be top priority over flight schedules. | 1 |
| Similar narratives are unlabeled analogies, never evidence for the current case. | 30 |
| Since its discovery the repair has been evaluated with a damage tolerance assessment by a Structural Designated Engineering Representative and incorporated into our structural inspection program. | 1 |
| The 6 o'clock position is only identified in the inspection/check figure. Even there it is not clear. | 1 |
| The CBS went through the approval process and went for publication. | 1 |
| The Captain was made aware of the HAZMAT parts before the entry door was closed and the air stairs pulled from the aircraft. | 1 |
| The EICAS Caution message 'IDG 2' is caused by a low oil pressure or high oil temperature condition; and should be manually disconnected and deferred per MEL 24-11-1a; regardless of whether or not the IDG had been disconnected by the [flight] crew. | 1 |
| The FAA's questioning is not directly tied to the current situation, making it unclear if it's a direct issue. | 1 |
| The FCF checklist modified and updated to include this item since it can easily be installed backwards. | 1 |
| The FO who remained in the cockpit said the brake temperatures never got above 4.6 and that was brake #7. | 1 |
| The FOM does not provide any means of determining the correct year of the database because only the first 3 characters of the database ID are decoded. | 1 |
| The Oil Monitoring Program did not flag the consumption because it is triggering point of 8 quarts added at any given time was not exceeded. | 1 |
| The PIC declined due to its runway length and proximity to our position. | 1 |
| The PIC was on the phone with the ACP while I was flying. | 1 |
| The THSA failure is not clearly linked to the replacement process, and there is insufficient evidence to confirm the cause. | 1 |
| The Work Card provided no partial sign-off for Step-4; which states [to] change the window heat wiring. | 1 |
| The Work Card states [to] change the window heat wiring, but the sign-off is incomplete. | 1 |
| The actions of maintenance and subsequently operations via its investigation are incorrect. They are not investigating the discrepancy - they are investigating the timing of when we supposedly discovered it. | 1 |
| The aircraft continues to be operated as an electronic news gathering rotorcraft with unapproved equipment installed. | 1 |
| The aircraft has an issue that has been covered up and no one will look at it. | 1 |
| The aircraft has been squawked previously and returned to service but the problem persists. | 1 |
| The aircraft logged around 2 hours since engine replacement. The aircraft arrived this afternoon and [another maintenance technician] and I checked the aft mount to discover bushings not installed. We took the aircraft out of service and made repairs. | 1 |
| The aircraft owner was advised, but the reason for the advice is unclear. | 1 |
| The aircraft was removed from service [after its flights] for this task and repairs to be accomplished. | 1 |
| The aircraft was returned to service; however, the exact nature of the damage and its impact on the RH upper cowl is not specified. | 1 |
| The bolt was long enough to prevent the landing gear from retracting. | 1 |
| The cause is easy to figure out. The only way to fix it is to have a computerized completed items sheet that only shows items cleared and then the computer copy and paper completed items sheet would always match! | 1 |
| The cause is the component that controls steering through the rudder pedals was installed backwards. | 1 |
| The cause is unclear and requires further investigation. | 1 |
| The cause of the damage is not definitively attributed to the accumulator itself | 1 |
| The check still did not get completed by us and a small portion of the check was turned over to day shift. | 1 |
| The classification and factor need to be supported by evidence from the current narrative. | 1 |
| The classification and factors are based on general observations rather than specific evidence. | 1 |
| The classification and reported contributing factors are not fully supported by the narrative. | 1 |
| The classification is ambiguous as no clear evidence is provided for the contributing factors. | 1 |
| The classification is ambiguous as no clear evidence is provided for the primary problem. | 1 |
| The classification is ambiguous as no clear evidence supports a single primary problem. | 1 |
| The classification is ambiguous as no clear primary problem is explicitly reported. | 1 |
| The classification is ambiguous as no clear primary problem is explicitly stated in the narrative. | 2 |
| The classification is ambiguous as no clear primary problem is supported. | 3 |
| The classification is ambiguous as no specific primary problem is clearly identified. | 1 |
| The classification is ambiguous as the narrative does not clearly identify the primary problem as either a human performance issue, aircraft equipment/system problem, or other operations issue. | 1 |
| The classification is ambiguous as there is insufficient evidence to determine the exact contributing factor. | 1 |
| The classification is ambiguous as there is insufficient evidence to determine the primary problem from the narrative. | 1 |
| The classification is ambiguous as there is insufficient evidence to determine the primary problem. | 2 |
| The classification is ambiguous as there is no clear evidence of a primary problem in the narrative. | 1 |
| The classification is ambiguous as there is no clear evidence of a primary problem. | 1 |
| The classification is ambiguous as there is no clear evidence to support a single primary problem. | 1 |
| The classification is ambiguous as there is no clear primary problem identified in the narrative. | 1 |
| The classification is ambiguous as there is no clear primary problem reported. | 1 |
| The classification is ambiguous because the narrative does not clearly identify a single primary problem, and there are multiple contributing factors that are not clearly linked to a single issue. | 1 |
| The classification is ambiguous because the narrative does not clearly identify a single primary problem. | 9 |
| The classification is ambiguous because the narrative does not clearly identify the primary problem as a human factors issue, aircraft equipment issue, procedure problem, company policy issue, or documentation issue. | 2 |
| The classification is ambiguous because the narrative does not clearly identify the primary problem as a human factors issue, equipment problem, procedure issue, etc. | 1 |
| The classification is ambiguous because the narrative does not clearly identify the primary problem as a specific issue or problem type. | 1 |
| The classification is ambiguous because the narrative does not clearly identify the primary problem as a specific issue related to the aircraft's equipment or system, but rather describes a broader operational situation. | 1 |
| The classification is ambiguous because the narrative does not clearly identify the primary problem as a specific issue related to the pitot tube disfigurement. | 1 |
| The classification is ambiguous because the narrative does not clearly identify the primary problem as a specific issue, such as a hardware failure, system malfunction, or procedural error. | 1 |
| The classification is ambiguous because the narrative does not clearly identify the primary problem as a specific issue, such as a system failure, equipment malfunction, or procedure error. | 1 |
| The classification is ambiguous because the narrative does not clearly identify the primary problem as either a human factors issue, aircraft equipment problem, or other operations issue. | 1 |
| The classification is ambiguous because the narrative does not clearly identify the primary problem as either human factors, aircraft equipment, or other operations. | 2 |
| The classification is ambiguous because the narrative does not clearly identify the primary problem as one of the listed categories. | 4 |
| The classification is ambiguous because the narrative does not clearly identify the primary problem. | 4 |
| The classification is ambiguous because the narrative does not clearly specify the primary problem or contributing factors. | 1 |
| The classification is ambiguous because the narrative does not clearly specify the primary problem, and some factors are not clearly reported. | 1 |
| The classification is ambiguous because the narrative does not clearly specify the primary problem, and the contributing factors are not clearly identified. | 1 |
| The classification is ambiguous because the narrative does not clearly specify the primary problem, and there are multiple contributing factors that are not clearly linked to a single issue. | 2 |
| The classification is ambiguous because the narrative does not clearly specify the primary problem, and there are multiple contributing factors that could be interpreted in different ways. | 1 |
| The classification is ambiguous because the narrative does not clearly specify the primary problem, and there are multiple contributing factors. | 1 |
| The classification is ambiguous because the narrative does not clearly specify the primary problem, and there is insufficient evidence to determine the exact nature of the issue. | 2 |
| The classification is ambiguous because the narrative does not clearly specify the primary problem. | 2 |
| The classification is ambiguous because the narrative does not explicitly state the primary problem, but it does indicate that the exhaust system was improperly assembled. | 1 |
| The classification is ambiguous because the narrative does not provide a clear primary problem or contributing factor. | 1 |
| The classification is ambiguous because the narrative does not provide a clear primary problem or contributing factors that can be classified definitively. | 1 |
| The classification is ambiguous because the narrative does not provide a clear primary problem or contributing factors that can be definitively classified. | 1 |
| The classification is ambiguous because the narrative does not provide a clear primary problem or contributing factors. | 1 |
| The classification is ambiguous because the narrative does not provide clear evidence for a single primary problem. | 1 |
| The classification is ambiguous because the narrative does not provide clear evidence for a specific primary problem, and the contributing factors are not clearly identified. | 1 |
| The classification is ambiguous because the narrative does not provide clear evidence for the primary problem. | 2 |
| The classification is ambiguous because the narrative does not provide clear evidence of a primary problem, and the contributing factors are not clearly identified. | 2 |
| The classification is ambiguous because the narrative does not provide specific evidence for the primary problem, and the factors reported are not clearly supported. | 1 |
| The classification is ambiguous because there is insufficient evidence to determine the exact nature of the primary problem. | 1 |
| The classification is ambiguous because there is insufficient evidence to determine the primary problem. | 4 |
| The classification is ambiguous because there is no clear primary problem reported in the narrative. | 1 |
| The classification is ambiguous due to insufficient evidence for other contributing factors. | 1 |
| The classification is ambiguous due to insufficient evidence for the primary problem. | 2 |
| The classification is ambiguous due to insufficient evidence. | 3 |
| The classification is ambiguous due to the lack of clear evidence for a specific problem. | 1 |
| The classification is uncertain due to insufficient evidence for the primary problem. | 1 |
| The classification of the incident as a human factors issue is based on the evidence provided, but there is uncertainty about the extent of the human factors impact. | 1 |
| The classification of the problem is uncertain due to the lack of clear evidence from the narrative. | 1 |
| The communication of what proper procedure should be reviewed and discuss before implementing it at zero hour. | 1 |
| The company needed the airplane in haste and items were falsely documented. | 1 |
| The company ordered that aircraft to sit for three days before having a deep clean then released. | 1 |
| The cotter pin issue is a specific problem, but the narrative does not provide enough information to confirm its occurrence or its impact on the aircraft. | 1 |
| The current Shop was formally a Warranty Office and has poor ventilation and is not of adequate size. | 1 |
| The current narrative does not provide evidence for the classification of this issue as a repairable defect. | 1 |
| The current narrative does not provide specific evidence for the classification of the primary problem. | 1 |
| The current narrative does not provide specific information about the time period for the Next Due Date for weight inspection. | 1 |
| The current note does not provide sufficient evidence to classify the issue as a clear primary problem. | 1 |
| The danger tags are dated XX/Sep/2020 and were from another company, which may indicate a previous issue or a different entity, making it unclear if they are part of the current problem. | 1 |
| The decision to divert to ZZZ2 is based on the assumption that the previous maintenance was sloppy, which is an uncertain factor. | 1 |
| The decision to replace the propeller was made, but the A.D. 2004-10-14 was inadvertently missed. | 1 |
| The decision was made to replace the engine. The engine arrived; [the maintenance technician] and I began installation [and] engine installation went well we continued installation and completed installation on IAW EC135 MM. | 1 |
| The discrepancy is described as corrected, but the exact nature of the correction is unclear. | 1 |
| The documentation of the no fix statement is incomplete, making it difficult to classify the issue accurately. | 1 |
| The engineering order placed a life limit of 500 cycles or 1 year whichever occurs sooner on the repair with 100HR recurring visual inspections in the interim. | 1 |
| The error was discovered over the weekend, but the reason for the error is unclear. | 1 |
| The exact cause of the discrepancy between the fuel stick totals and the actual fuel in the tank remains uncertain. | 1 |
| The exact cause of the issue remains uncertain due to incomplete information. | 1 |
| The exact cause of the leak is not specified in the narrative. | 1 |
| The exact location of the oil leak is unclear. | 1 |
| The exact nature of the MEL status conflict is unclear, as the narrative does not provide further details. | 1 |
| The exact nature of the damage caused by the accumulator is unclear | 1 |
| The exact nature of the discrepancy is unclear. | 1 |
| The exact nature of the primary problem is unclear, as the narrative does not provide sufficient details about the headset's functionality or the specific issue with the tow bar. | 1 |
| The exact nature of the spill or the unknown substance is not specified. | 1 |
| The exact reason for the maintenance delay and subsequent decision to take the airplane out of service is unclear. | 1 |
| The exact reason for the reweighing process is unclear. | 1 |
| The extra vortilons were from installation of a MAX leading edge. | 1 |
| The factors are not clearly supported by the narrative. | 1 |
| The factors provided are analogies and do not provide direct evidence for the current case. | 1 |
| The factors reported are not all clearly supported by the narrative, and some details are inferred or assumed. | 1 |
| The factors reported are not all clearly supported by the narrative, and some details are truncated or incomplete. | 1 |
| The factors reported are not all clearly supported by the narrative. | 16 |
| The factors reported are not all non-empty and do not fully support a single, clear classification. | 1 |
| The factors reported are not all supported by evidence from the current narrative. | 1 |
| The factors reported are not all supported by the narrative, and some are inferred or assumed. | 1 |
| The factors reported are not all supported by the narrative. | 1 |
| The factors reported are not clearly supported by the narrative, and some are inferred or speculative. | 1 |
| The factors reported are not clearly supported by the narrative. | 12 |
| The factors reported are not sufficient to justify a definitive classification. | 2 |
| The factors reported are not sufficiently detailed or clearly supported. | 1 |
| The factors reported are not sufficiently detailed or specific to justify a definitive classification. | 1 |
| The factors reported are not supported by the narrative. | 2 |
| The failure of the Static Inverter I was identified and cleared as instructed by Maintenance Control. | 1 |
| The failure to ensure the error was checked in the FOM | 1 |
| The failure to follow FAR 91.419(a) led to the problem we have today. | 1 |
| The failure to make sure the error was checked in the FOM | 1 |
| The failure to thoroughly research the problem and to make AML write up | 1 |
| The fire indication was not indicated on displays. | 1 |
| The fire was extinguished, but the exact cause was unclear. | 1 |
| The honeycomb core was not removed, but the exact nature of the repair is not specified. | 1 |
| The information provided is general and does not specify the context or the actual problem being reported. | 1 |
| The information provided is incomplete and does not fully address the root cause of the issue. | 1 |
| The instruction from my Supervisor was ambiguous and unclear about the exact requirements. | 1 |
| The issue is attributed to the replacement of cylinders 3 and 4 during the annual inspection, which is a known contributing factor. | 1 |
| The issue of complacency is mentioned, but it is not explicitly stated whether this caused the incident. | 1 |
| The issue was written up day prior and taken care of by Maintenance but as far as I can tell was not flown. | 1 |
| The issue with the FO Airspeed and Altitude indications on the First Officer side has been resolved after the global grounding and has been flown at least 13 times. | 1 |
| The issue with the ILS test on the Captain side has been resolved after the global grounding and has been flown at least 13 times. | 1 |
| The issue with the ILS test on the First Officer side has been resolved after the global grounding and has been flown at least 13 times. | 1 |
| The issue with the autopilot on the First Officer side has been resolved after the global grounding and has been flown at least 13 times. | 1 |
| The left leading edge of wing had two extra vortilons. | 1 |
| The line side mechanics had already done their maintenance inside and outside of the aircraft and taxied it back to the hangar before the Supervisor had received the call from Maintenance Control; (to my understanding). | 1 |
| The logbook entry shows 'MTO W/O Closed' with the 'YES' circled. I didn't look for any narrative in the pink Maintenance part. | 1 |
| The maintenance team's inability to locate the exact source of the leak is uncertain. | 1 |
| The methods used did not fix the problem and as a result placed the crew and aircraft in an unsafe situation. | 1 |
| The narrative does not provide evidence for any of the listed contributing factors. | 1 |
| The narrative does not provide evidence for the cause of the abort takeoff. | 1 |
| The narrative does not provide evidence for the classification or contributing factors. | 1 |
| The narrative does not provide evidence for the steps taken to resolve the issue. | 1 |
| The narrative does not provide specific details about the nature or cause of the issue, making it difficult to classify the problem. | 1 |
| The narrative does not provide specific information about the root cause of the discrepancy, such as a manual configuration error or a system malfunction. | 1 |
| The narrative does not provide sufficient evidence to classify it as 'Aircraft' or 'Documentation' or 'Other Operations'. | 1 |
| The narrative does not provide sufficient evidence to determine the exact contributing factors. | 1 |
| The narrative does not provide sufficient evidence to support the classification or identify contributing factors. | 1 |
| The narrative does not specify any contributing factors beyond the reported issue with the Krueger/Notch Flap. | 1 |
| The narrative does not specify any contributing factors beyond the reported test procedures and maintenance communication. | 1 |
| The narrative does not specify the exact contributing factors, making it uncertain. | 1 |
| The narrative does not specify whether the cotter pin was actually missing or if it was a result of other factors. | 1 |
| The narrative does not specify whether the time period is different from the one stated in EC/RA # XXXX-XXXXX. | 1 |
| The narrative is an analog and does not provide evidence for the current case. | 1 |
| The narrative is incomplete and truncated, making it difficult to extract all relevant evidence. | 1 |
| The narrative is incomplete and truncated, which may limit the amount of information available for classification. | 1 |
| The narrative is incomplete and truncated. | 1 |
| The note regarding the bearing is vague and relies solely on the image given. | 1 |
| The note was left in the cockpit, but it was not brought to my attention at the time. | 1 |
| The oil pressure began to fall on the number 4 engine. | 1 |
| The oil quantity indication reading '0' but oil pressure and oil temps remained normal. | 1 |
| The only way to fix it is to have a computerized completed items sheet that only shows items cleared and then the computer copy and paper completed items sheet would always match! | 1 |
| The other 5 temperatures on the right side were considerably lower. | 1 |
| The oxygen equipment needs to be segregated from ANY hydraulic or petroleum product at all times. | 1 |
| The oxygen mask was disconnected during the A CHECK, but the exact nature of the disconnect is unclear. | 1 |
| The oxygen mask was reconnected, but the exact time or context of this action is unclear. | 1 |
| The pilot's decision to report the problem is unclear and may be influenced by personal or procedural factors. | 1 |
| The problem did not replicate until we were in the air. | 1 |
| The problem has occurred three times before on the same aircraft. | 1 |
| The problem is the paperwork tells you how to remove and reinstall but states that you turn off the ELT and make sure it's off before sending it to the vender. WHEN INSTALLING IT SAYS NOTHING ABOUT TURNING THE SWITCH TO THE 'ARMED' OR ' ON' POSITION! SO IT LEAVES YOU WITH INSTALLING IT AND LEAVING IT IN THE 'OFF' POSITION PER THE PAPERWORK! | 1 |
| The reason for the discrepancy is not definitively stated. | 1 |
| The red 'Do not operate' tag was not on the thrust levers and no entry was in the logbook indicating any maintenance was necessary. | 1 |
| The repair was unknown at the time because no record of it was entered in the aircraft maintenance logs nor was there a form 337 filed with the FAA. | 1 |
| The repairs were for water ingress, but the specific nature of the water ingress is not clearly stated. | 1 |
| The report does not provide evidence that the oil leak was caused by the previous maintenance, making the classification ambiguous. | 1 |
| The report does not provide specific details about the contributing factors, such as the exact cause or the specific actions taken. | 1 |
| The report does not provide specific details about the damage to the RH upper cowl or its extent. | 1 |
| The report does not provide specific details about the source or origin of the odor, leaving it ambiguous. | 1 |
| The report does not provide specific information about the cause of the autopilot failure. | 1 |
| The report does not provide specific information about the contributing factors to the primary problem. | 1 |
| The report does not provide specific information about the source or origin of the smell, making it difficult to classify the contributing factors. | 1 |
| The report does not specify the exact contributing factors to the primary problem. | 1 |
| The report does not specify the exact nature or cause of the odor, making it unclear whether it was due to the smell similar to dirty socks or another odor. | 1 |
| The report does not specify the exact nature or extent of the issues reported. | 1 |
| The report does not specify whether the primary problem is related to the APU system or another component, making it ambiguous. | 1 |
| The report does not specify which particular brake line issue is being referred to, making it difficult to classify. | 1 |
| The report is an untrusted narrative and cannot be used to justify classification or determine the contributing factors. | 1 |
| The report is incomplete and contains only a few clear statements about the brake situation. | 1 |
| The reported problem was with the aileron system, but the exact nature and extent of the issue are not clearly stated. | 1 |
| The same crew reassembled the engine in what they thought was the correct location of the blades. | 1 |
| The sign off didn't say what they did. | 1 |
| The situation was starting to put me into the yellow and I expressed my concerns about the airworthiness of the plane. | 1 |
| The software in the program is supposed to take a 15 DAY rolling average and trigger an alert; apparently this did not happen either. | 1 |
| The specific details about the aircraft's performance and the reliability of the Standby ADI are not fully specified in the narrative. | 1 |
| The specific details of the M/M reference are not clearly stated. | 1 |
| The supervisor remained in the office watching us stamp off paperwork and was surprised to hear that the check was not done yet and was going to be turned over to first shift. | 1 |
| The task was not found in the Maintenance/Inventory Tracking Program or the Approved Aircraft Inspection Program (AAIP). | 1 |
| The testing procedure did not say actual wheel speed could not be used. | 1 |
| The work card step only indicated; if necessary; invert the articulation nut. | 1 |
| There are at least 3 opportunities to discover this problem before the airplane flew; and an additional opportunity before I discovered the problem. | 1 |
| There are numerous examples of NTSB accident reports where a safer outcome was achieved thanks to the pilots communicating with Maintenance while in flight; and throughout my training with Company I have always been trained to use all resources available. | 1 |
| There is a large disparity within our local and third party Maintenance programs. | 1 |
| There is insufficient information to determine the exact contributing factors | 1 |
| There is insufficient information to determine the exact contributing factors to the primary problem. | 1 |
| There is no Structural Repair Manual (SRM) or Engineering relief for this un-airworthy condition to continue in service without immediate repair. | 1 |
| There is no clear evidence of a primary problem in the narrative. | 1 |
| There is no clear evidence that the note was relevant to the current situation. | 1 |
| There is no evidence provided in the narrative that the issue with the radio altimeter part was due to a manual configuration error in the TRAX program. | 1 |
| There is no record entry regarding installed monitors/video switching unit being properly documented and no record of the 'aux box' configuration being changed. | 1 |
| There is speculation that the replacement overhead panel costs [Thousands of] dollars. This may be the reason the panel was not originally replaced. | 1 |
| There was literally no way we as a crew could know anything was going on until after dispatch contacted us. | 1 |
| Uncertain whether the oil bowser is being looked at in the past. | 1 |
| We conducted all maintenance according | 1 |
| We should've had better CRM between each other. | 1 |
| ambiguous | 235 |
| corrections_exhausted | 112 |
| quote_not_found | 112 |

### Erros técnicos, inclusive recuperados

| Motivo | Ocorrências |
| --- | ---: |
| context_limit | 69 |
| output_limit | 2 |

Cobrança de API na execução Ollama local: **US$ 0**. Hardware e energia não foram monetizados.

## Protocolo e reprodução

O [protocolo fixado antes da execução](plan.md) usa as sete classes da taxonomia v0, índice exclusivamente de desenvolvimento e todas as consultas da calibração. O [baseline preservado](../dataset/benchmark.md) foi comparado pelas predições já armazenadas, sem retreino ou alteração de dados.

A matriz usa referências nas linhas, sete classes e uma coluna adicional de abstenção nas colunas. As métricas por classe usam suporte integral, inclusive quando o motor se abstém. Ausência de exemplos numa classe resulta em F1 zero, sem mudar o denominador da macro F1.

Presença literal de citações não demonstra sustentação semântica: `evidence_semantics=not_assessed`. Não há conjunto especializado de fatores/evidências anotados nem julgamentos suficientes para Recall@K ou alegação de qualidade da recuperação. Esta separação aleatória histórica não estima generalização temporal ou uso operacional.

SHA-256 do manifesto: `fe1afb267c588e0f5b1bfde68cc8038878f950ccf16adff1961a542aad994ff0`. SHA-256 do baseline: `47ef4709567e1c38da59929787743c7a08059ad4657f7097755ad6259b12076e`.

O artefato JSON registra configurações homogêneas de grafo, prompt, modelo e índice, predições sem narrativas, estados, falhas, cobertura e uso observado. Resultados misturando configurações, identidades incompatíveis ou evidências inválidas são rejeitados antes da pontuação. Instalação e comandos estão no [README do worker](../../apps/ai-worker/README.md).
