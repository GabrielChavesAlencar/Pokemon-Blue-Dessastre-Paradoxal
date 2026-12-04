# Alola · Plank Bridge (Melemele), proposta de identidade

**Candidata a reserva posterior, não reservada.** Chave proposta em documentação: `alola:usum:mahalo_plank_bridge`. Nenhum número Blue/XP foi escolhido, nenhum mapa ou passagem foi criado. Este registro complementa a [prova isolada da trilha externa 6028](../../qa/mapid_lab/alola_trail6028_handoff.md) e não repete a [regra da dupla de lendários](ALOLA_SOLGALEO_LUNALA_VERSAO_UNIFICADA.md).

## Identidade verificável em USUM

| Evidência | Trilha externa | Plank Bridge | Ruins of Conflict |
| --- | --- | --- | --- |
| Ordinal no extrato de mapas de encontros, 3DS | 019 | 020 **e** 021 | 022 a 025 |
| Tabela de nomes de localização, 3DS | 26 e 28 | 29 (0x001D) | 30 e 32 |
| Candidato no Blue | 6028, terreno testado em isolamento | Sem número / sem terreno | 6029, referência distinta |

- Os extratos de dados de [Ultra Sun](https://gist.github.com/SciresM/a539739085e24af55dffdf443cb70eb2) e [Ultra Moon](https://gist.github.com/SciresM/deecdcf5fc49fc8191a29d111643c6b6) separam o nome da ponte da trilha e das ruínas nas mesmas posições. Ambos os registros da ponte têm zero tabelas de encontros aleatórios. Isso **não** exclui inimigos por evento e **não** prova qual ordinal contém qual cena, estado visual ou ligação interna.
- A [tabela de localização original](https://bulbapedia.bulbagarden.net/wiki/List_of_locations_by_index_number_(Sun,_Moon,_Ultra_Sun,_and_Ultra_Moon)) documenta outra enumeração. Nem a lista de nomes, nem os ordinais do extrato são MapIDs de RPG Maker XP. O 29 do nome de localização não autoriza **6029**, que está atribuído à referência de Ruins of Conflict em [alola_lab_candidate.json](../../qa/mapid_lab/alola_lab_candidate.json).
- O [atlas de Mahalo](https://www.serebii.net/pokearth/alola/mahalotrail.shtml) distingue a área principal da ponte e sua travessia sobre o desfiladeiro com cascata. As capturas do início em [Ultra Sun](https://www.youtube.com/watch?v=wwg3fe8WsXM) e [Ultra Moon](https://www.youtube.com/watch?v=MUAaUStv1qI) são referências qualitativas do jogo; a auditoria futura deve registrar os instantes e vistas úteis, incluindo o ponto em que termina a subida, margens e ponte reconstruída. **Não** copiar imagem, modelo, mapa, sprites ou sons. O futuro terreno deve ser original e usar os tiles de Kanto existentes.

## Por que merece uma única candidatura inicial

A ponte não é uma casa de NPC nem um atalho dispensável: é o local específico de uma cena obrigatória de AL01 e reaparece com função independente em AL07/08. Levar primeiro **uma** identidade candidata para o processo central, com estados de integridade narrativos, sem propor dois Maps só porque aparecem dois ordinais na tabela. Só justificar uma segunda identidade se material autorizado comprovar geometria/espacialidade persistente distinta e uma combinação de páginas/camadas não representar o original sem distorção. A leitura do registro central em `main` não comprova vaga livre; conciliá-lo com alocações MapID por região, manifests/índice real, outras branches e PRs quando for pedido reservar. Nenhum estado é ativado por esta proposta.

| Marco futuro | O que é comprovado / o que fica pendente |
| --- | --- |
| Primeiro resgate | No [início USUM](https://bulbapedia.bulbagarden.net/wiki/Walkthrough:Pok%C3%A9mon_Ultra_Sun_and_Ultra_Moon/Part_1), Lillie pede ajuda e cura a equipe; de três Spearow, apenas um combate é jogado, no nível **4**, com Keen Eye, Leer e Pursuit, sem item. Não usar níveis de hacks, não iniciar encontro aleatório nem três batalhas, não tratar como hau ou colocar o combate em 6028 por falta de ID. Confirmar na gravação o passo preciso, recusa/rendição e regras de captura antes de codificar. |
| Colapso e saída segura | A ponte instável treme, Nebby provoca o colapso e Tapu Koko resgata ambos. Lillie entrega a Sparkling Stone uma vez; o retorno e as entregas seguintes de Kukui ficam em Iki. A sequência futura deve provar retorno seguro sem salto de área, sem recompensa/flag duplicada; sem reproduzir queda como travessia para as ruínas. |
| Reconstrução e revisita | Na fonte USUM, [a ponte volta a existir na visita posterior](https://bulbapedia.bulbagarden.net/wiki/Walkthrough:Pok%C3%A9mon_Ultra_Sun_and_Ultra_Moon/Part_29), distinta tanto do resgate quanto do portão da Liga. A condição cedo após Ilima durante Mina continua para checagem no original; a prova planejada de AL07 usa a janela de Gladion já corroborada. Não reencenar resgate nem premiar Sparkling Stone ao revisitar. |
| Encontros complementares Blue | Manter um único ponto de retorno documentado em AL07/08 na ponte, sem terceiro local, cenário cosmético ou atalho. Não modificar o clímax de Necrozma, o prólogo ou visitas a Ruins of Conflict para habilitar o segundo lendário. |

**Antes de reservar:** localizar as duas versões visuais da margem e do deque em USUM; conferir quais diferenças são temporárias; confirmar critérios locais de estado e passagem sem editar as saídas; consultar o registro com os manifests; bloquear se a fonte, os limites ou o dono divergirem. Depois, e só com reserva aprovada, produzir terreno autoral fechado como os pilotos anteriores; qualquer trânsito e evento nativo ficam para fases à parte.
