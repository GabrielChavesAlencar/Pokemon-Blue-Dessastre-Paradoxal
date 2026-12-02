# MapID Windows integrado: evidências do laboratório

| Etapa | Status | Commit testado | Workflow | Evidência | Limite |
|---|---|---|---|---|---|
| Portão A: Kanto + Johto | Aprovado no laboratório Windows | `abb2b53bf3bba3796ceae08a5181bb3cb7f4c3ac` | [IA02c](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/46961206390) | 463 IDs no mesmo índice; 207 mapas da base intactos; 42 conexões nativas de Johto; Rota 10 ↔ Lavender e Rota 34 ↔ Goldenrod no mesmo processo | Apenas os trechos listados foram percorridos; duas posições iniciais de teste, sem viagem entre regiões |
| Portão B, lote 1 | Montagem estrutural aprovada | `a7b5bf637dc6b9965be352964f3bb70f04283aa6` | [IB01](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/46964208276) | 818 IDs; adicionados 211 terrenos de Hoenn e 144 de Sinnoh | Sem testes no motor nesta rodada |
| Portão B, lote 2 | Montagem estrutural aprovada | `363d5f79207d84491303972ed4ddf77d33589fdb` | [IB02](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/46965937973) | 990 IDs; adicionados 7 mapas de Unova e 165 de Kalos | Somente montado; 12 portas de Unova conferidas estaticamente |
| Portão B, carregamento nativo | Aprovado no Windows | `0d883b2b11d505578ea4496344f3d2d33bc01151` | [IB03e](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/46975784008) | 990 carregamentos; Kanto/Johto retomados; efeitos nativos de 11 portas Unova preservam os destinos | Sem prova de percurso de Unova ou Kalos nesta rodada |
| Portão B, Hoenn | Aprovado no Windows | `0b32e476345dbf504d145d0d62440c15e9b6268c` | [IB04h](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/46978682509) | Rota 124: 2002 → 2003 → 2002 em (10,3), mesmo build de 990 mapas | Personagem de teste preparado, sem validar campanha ou viagens entre regiões |
| Portão B, travessias restantes | Em implementação | Pendente | Pendente | Abertura de Unova seguida de Kalos | Sinnoh apenas terreno; contrato de viagem pendente |
| Migração de saves | Pendente | — | — | — | Apenas slots descartáveis e perfis comprovados |
| Instalador separado | Pendente | — | — | — | Sem publicação nem alteração do Blue-Story |

Sem Android, saves pessoais ou publicação. Os 351 registros sem geometria confirmada ficam fora do build.
