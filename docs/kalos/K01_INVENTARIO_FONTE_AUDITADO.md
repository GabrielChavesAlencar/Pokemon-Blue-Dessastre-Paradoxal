# Kalos · K01 · inventário autoral e identidade

**Resultado de fonte:** [run 47306448930](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47306448930), commit `28840093157c2c9b7a39e3c9e103f6ee84d098a8`, marcador `KALOS_K01_AUTHORED_165_IDS_AND_GEOMETRY_CONTRACT_OK`.

- **165/165** geometrias autorais correspondem ao SHA do registro MapID aprovado; **165 IDs distintos** no bloco 5000–5164, dos quais **11** pertencem à abertura 5000–5010. Identidades vieram do registro fixado no pai `b6315916340adb316231dd5329596bcc50d4bfe5` (blob `d226d569e872c33b6655b2b41bec30efa45ccd21`).
- **164 conexões simbólicas de ida e volta** registradas. O grafo declarado tem **4 componentes** com 113, 5, 32 e 15 mapas. Isso confirma o que o gerador declara, não que todos os componentes se conectam em execução. Não abrir fronteiras sem porta autorizada.
- Distribuição dos papéis de paleta existentes: **64** externos (papel 5), **84** internos (7), **17** cavernas (36). Esses números não atestam a arte nem a passagem no motor.
- As três regressões exercitam baseline, manifesto alterado, colisão de ID, mudança de geometria e porta sem recíproca. Não houve Game.exe, Android, novo MapID, save, publicação ou alteração no registro central.

**Régua do plano:** registrar `K01-M: auditado em fonte`. Isso é um ponto inicial comprovado da régua nova de 56 itens, não um recálculo nem redução do progresso histórico. K01 completo ainda requer consolidar evidências de eventos (E), insumos/ativos (D) e critérios de compatibilidade integral (C); nenhuma fase de teste nativo, integração ou mapa jogável subiu com este run.

## Rodada combinada E → D → C

A [rodada 47307313007](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47307313007), commit `6b8338e60e210073eb74126e8ba502f57b58cbee`, passou nesta ordem, **sem iniciar o jogo**:

| Verificação | Prova medida | Limite do resultado |
| --- | --- | --- |
| E — declarações do caminho crítico R12–Hall | **24/24** tabelas auditadas, **170/170** eventos com ID local único, área/tile válido e destino Ruby que o compositor realmente chama, em **72** mapas. | Não é censo de eventos dinâmicos ou de toda a campanha, nem prova que a batalha abriu. Os demais mapas e a abertura têm suas próprias rodadas/recibos. |
| D — receita e direitos do doador | **19/19** entradas declaradas aceitas: 4 arquivos de mapa/tabelas, 15 gráficos. Pin do FRLG e origem de TheTinfoilTemplar iguais ao registro autorizado; proibição de redistribuição preservada. | Nenhuma mídia foi baixada ou aberta. Arte dorsal Serena/Calem, montaria/neve e recibo de cascata R22 continuam separados e pendentes. |
| C — regressão no mesmo runner leve | **6/6** testes: baseline válida, módulo de destino, callback inexistente, identidade fora de Kalos/duplicada, dono/pin e membro de arquivo fora do escopo. | Contrato da fonte; não é prova do runtime compilado nem validação de jogabilidade. |

A [primeira rodada](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47307065032) parou em E: a auditoria supunha que uma declaração sempre chamaria o Ruby do próprio módulo. Corrigido para ler o destino do código que gera a página. Nas alas de Wikstrom/Drasna, `BlueKalosLeagueEntry.battle` é a implementação certa porque preserva a tentativa compartilhada. Nenhuma lógica do jogo foi alterada para passar.

No placar, `K01-M` segue registrado, e os três resultados acima entram com o seu escopo, **sem fechar a fase inteira** enquanto a revisão integral não existir. A distinção vale também para a R12: falta o chamador hospedado já permitido e o runtime byte a byte; não atestar montagem.
