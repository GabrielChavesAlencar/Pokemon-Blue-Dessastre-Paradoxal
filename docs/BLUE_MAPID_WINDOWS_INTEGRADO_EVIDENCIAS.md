# MapID Windows integrado: evidências do laboratório

| Etapa | Status | Commit testado | Workflow | Evidência | Limite |
|---|---|---|---|---|---|
| Portão A: Kanto + Johto | Aprovado no laboratório Windows | `abb2b53bf3bba3796ceae08a5181bb3cb7f4c3ac` | [IA02c](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/46961206390) | 463 IDs no mesmo índice; 207 mapas da base intactos; 42 conexões nativas de Johto; Rota 10 ↔ Lavender e Rota 34 ↔ Goldenrod no mesmo processo | Apenas os trechos listados foram percorridos; duas posições iniciais de teste, sem viagem entre regiões |
| Portão B, lote 1 | Montagem estrutural aprovada | `a7b5bf637dc6b9965be352964f3bb70f04283aa6` | [IB01](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/46964208276) | 818 IDs; adicionados 211 terrenos de Hoenn e 144 de Sinnoh | Sem testes no motor nesta rodada |
| Portão B, lote 2 | Montagem estrutural aprovada | `363d5f79207d84491303972ed4ddf77d33589fdb` | [IB02](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/46965937973) | 990 IDs; adicionados 7 mapas de Unova e 165 de Kalos | Somente montado; 12 portas de Unova conferidas estaticamente |
| Portão B, motor | Em implementação | Pendente | Pendente | Carregar os 990 no mesmo Game.exe e repetir Kanto/Johto | Depois faltam Dive/Unova/Kalos e auditoria de viagem |
| Migração de saves | Pendente | — | — | — | Apenas slots descartáveis e perfis comprovados |
| Instalador separado | Pendente | — | — | — | Sem publicação nem alteração do Blue-Story |

Sem Android, saves pessoais ou publicação. Os 351 registros sem geometria confirmada ficam fora do build.
