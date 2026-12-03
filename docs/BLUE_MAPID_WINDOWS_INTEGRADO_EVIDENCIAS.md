# MapID Windows integrado: evidências do laboratório

| Etapa | Status | Commit testado | Workflow | Evidência | Limite |
|---|---|---|---|---|---|
| Portão A: Kanto + Johto | Aprovado no laboratório Windows | `abb2b53bf3bba3796ceae08a5181bb3cb7f4c3ac` | [IA02c](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/46961206390) | 463 IDs no mesmo índice; 207 mapas da base intactos; 42 conexões nativas de Johto; Rota 10 ↔ Lavender e Rota 34 ↔ Goldenrod no mesmo processo | Apenas os trechos listados foram percorridos; duas posições iniciais de teste, sem viagem entre regiões |
| Portão B, lote 1 | Montagem estrutural aprovada | `a7b5bf637dc6b9965be352964f3bb70f04283aa6` | [IB01](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/46964208276) | 818 IDs; adicionados 211 terrenos de Hoenn e 144 de Sinnoh | Sem testes no motor nesta rodada |
| Portão B, lote 2 | Montagem estrutural aprovada | `363d5f79207d84491303972ed4ddf77d33589fdb` | [IB02](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/46965937973) | 990 IDs; adicionados 7 mapas de Unova e 165 de Kalos | Somente montado; 12 portas de Unova conferidas estaticamente |
| Portão B, carregamento nativo | Aprovado no Windows | `0d883b2b11d505578ea4496344f3d2d33bc01151` | [IB03e](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/46975784008) | 990 carregamentos; Kanto/Johto retomados; efeitos nativos de 11 portas Unova preservam os destinos | Sem prova de percurso de Unova ou Kalos nesta rodada |
| Portão B, Hoenn | Aprovado no Windows | `0b32e476345dbf504d145d0d62440c15e9b6268c` | [IB04h](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/46978682509) | Rota 124: 2002 → 2003 → 2002 em (10,3), mesmo build de 990 mapas | Personagem de teste preparado, sem validar campanha ou viagens entre regiões |
| Portão B, Unova | Aprovado no Windows | `9d2bcec63190d6311b069fd13919c198ac30e832` | [IB04u](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/46993737515) | 12 travessias em 7 mapas, bloqueio antes do parceiro e tabela de encontros nativa | Abertura, não campanha completa |
| Portão B, Kalos | Aprovado no Windows | `064501ec84edef7d7fe68b370e1ed10930c8ffcb` | [IB04k](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/46999729485) | 20 travessias em 11 mapas, volta ao 5000; regressões Unova, Hoenn e 990 carregamentos no mesmo processo | Abertura, não campanha completa |
| Viagens no laboratório | Limites auditados em documentação | — | [Contrato de viagem](VIAGEM_REGIONAL_LIVRE_NPC.md#limite-no-mapid-lab-windows-integrado) | Nenhum destino de viagem foi habilitado por essas provas | Sinnoh apenas terreno; sem novo NPC ou troca de estado regional |
| Menu Continuar do build integrado | Controle aprovado no Windows | `1be1a7b47508bc20ef0aa056442661b74427036c` | [IM01](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47001117024) | Slot nativo descartável no Diner 598, bytes intactos | Slot criado já no ID novo; não prova migração |
| Migração sintética K06 | Conversão e rollback nativos aprovados | `282e534f187574560279dbbbafdda44406ba890e` | [IM02](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47004127333) | Diner 276 → 598; 3 recibos inválidos recusados; reversão byte a byte | `Game.load` em processos frios; menu Continuar ainda pendente; não vale para saves reais |
| Menu Continuar pós-migração e reversão | Aprovado no Windows para a fixture K06 | `bf702f2e70c81340370e8bc26c3d06edc3bcbf8d` | [IM03](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47005454702) | Slot migrado e restaurado reabertos pelo menu nativo, com bytes preservados | Não cobre saves reais, nem migração dos IDs 604/606 pelo motor integrado |
| Instalador separado | Downloads de ferramentas testados; montagem e instalação pendentes | `bf702f2e70c81340370e8bc26c3d06edc3bcbf8d` | [Preparação do exe](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47005454692) | Python e MinGit das fontes oficiais, cache validado e adulteração recusada | Não instala/não abre o jogo; sem publicação nem alteração do Blue-Story |

Sem Android, saves pessoais ou publicação. Os 351 registros sem geometria confirmada ficam fora do build.

## Preparação em paralelo, sem substituir o build integrado

- [Kalos no Windows: preparação estrutural](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/46989090667), commit `1cf4a8c75507f34a87ab131a12ef9260b97c10c4`: 20 portas em 11 mapas de abertura; pontos e comandos de transferência iguais à autoria; nenhuma alteração de terreno. Posteriormente percorridas no IB04k.
- A fonte oficial de Johto falhou durante a preparação da rodada de Unova. Sem fonte oficial verificada, não se substitui nem se redistribui nenhum arquivo. A [sonda oficial](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/46991763056) confirmou o SHA-256; o preparo automático voltou a funcionar sem pedir pacote.
- A triagem de saves abaixo roda sem os mapas de Johto. Os [13 testes de preparação](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/46990223395) passaram. Isso não aprova a fase 2 nem instrui migração para jogador.

### Matriz de slots sintéticos

| Identidade autenticada pelo recibo da fixture | Mapa anterior | Novo mapa | O que ainda precisa de prova |
|---|---:|---:|---|
| `kanto_k06_fixture`, revisão `1fc0449bfab86b855fddb0f15042e683b64bcacb` | 276 (restaurante de Celadon) | 598 | Continuar no build integrado com slot migrado e depois restaurado |
| `kanto_k04_fixture`, mesma revisão fixada | 604 (Rota 9) | 347 | Coordenada passável no motor e menu Continuar no integrado; não adotar automaticamente posição da fixture |
| Recibo ausente, arquivo alterado, dono ou revisão incompatíveis | Qualquer | Recusar | Preservar os bytes originais |

O ID 276 também é válido para Pallet no destino. Nunca se aplica uma troca global nem se presume o dono pelo número. O pacote experimental não migra saves automaticamente.
