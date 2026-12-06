# UN04: pré-auditoria independente de Nacrene e Castelia

Este levantamento pode ser feito enquanto o circuito da UN03 termina de ser verificado. Não abre a fase, nem muda a condição de saída de Striaton. Só lê o registro central e os contratos White BW do projeto.

- Eixo proposto: Striaton ↔ Rota 3 ↔ Nacrene ↔ Pinwheel ↔ Skyarrow ↔ Castelia.
- Ramificações com função: Rota 3 ↔ Wellspring, Nacrene ↔ museu ↔ ginásio de Lenora e Castelia ↔ ginásio de Burgh. Nenhuma casa sem evento. A ligação museu–ginásio faz parte de um único complexo, não exige prédio duplicado.
- Cheren de Rota 3 continua separado de Cheren opcional da Escola; os contratos colocam a Plasma de Pinwheel e Castelia em recortes distintos. Confirmar a sequência Wellspring/Pinwheel com fonte localizada BW1 antes de montar.
- BASIC e INSECT permanecem ligados aos desafios locais. Nesta rodada ainda faltam mapa/cores, portais, equipes, programação de eventos e provas nativas. Não libera fase, não instala dados, não aloca MapIDs e mantém o Castelo 4040 como referência.

[Ubuntu 47684491594](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47684491594), tentativa 1 job 146192851786, `6dc10d3add97f967881ba8950f94cc5482bbbccb`: `UNOVA_UN04_RESERVED_TOPOLOGY_PREFLIGHT_ONLY`. Conferidas dez reservas existentes e proposta conectada de nove ligações, sem nova alocação. A campanha permanece fechada.

[Ubuntu 47687692844](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47687692844), tentativa 1 job 146202865605, `d6d1ac0654b9189ee1cf52658d04d55ea4f269cf`, `UNOVA_UN04_ROUTE3_KANTO_WEST_SEAM_SOURCE_ONLY`: rascunho Kanto 40×30; 1.200 células, pousos vizinhos e percurso reversível a Cheren (14 passos). Oeste e norte de Rota 3 protegidos; a saída oeste existente de Striaton não foi aberta. Sem eventos, MapID alocado ou motor.
Próximo recorte usa só dois mapas descartáveis para testar a saída oeste no motor com controles já comprovados no circuito UN03 (Trio, resgate e C-Gear). Retorno não pode travar o jogador. A pré-auditoria paralela de Lenora/Burgh lê fonte especificamente BW1 sem montar ginásios ou liberar UN04.

[Windows 47687841978](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47687841978), tentativa 1 job 146203329230, `4e0bd3fd8a56cfb8715bfe998c3d1fdb60c48969`: `UNOVA_UN03_WEST_EXIT_ROUTE3_NATIVE_SCRATCH_OK`. Três bloqueios e duas transferências reais entre Striaton e a Rota 3, retorno possível sem as marcas, norte/oeste da Rota 3 ainda fechados. Neste ensaio as marcas de Trio/resgate/C-Gear são pré-condições; sua execução verdadeira está no recibo do circuito de Accumula. 207 mapas originais intactos, zero saves, saída histórica de Striaton inalterada. Nenhuma montagem do perfil integrado.

## Equipes localizadas em BW1 e próxima fonte de geometria

[Ubuntu 47688023286](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47688023286), tentativa 1 job 146203901963, `b7a223dc086a6a6fd5b376217675a3b6ce6c47ad`: encontrou as duas tabelas BW1 ligadas a [Lenora em Nacrene](https://www.serebii.net/pokearth/unova/nacrenecity.shtml) e [Burgh em Castelia](https://www.serebii.net/pokearth/unova/casteliacity.shtml). A extração anterior não associava níveis à coluna, não era aceite de elenco. Os nomes/níveis e ataques presentes no recorte foram anotados, sem decidir compra de itens, IDs de treinador ou ativar batalhas.

O primeiro recorte de geometria após aceite técnico UN03 identifica uma paleta de caverna Kanto rastreável (Mt. Moon/Diglett's Cave) apenas para uma Wellspring autoral. Rota 3 continua fechada ao norte/oeste enquanto Wellspring e Nacrene não forem provadas. Os mapas doadores não serão copiados.

[Ubuntu 47688133580](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47688133580), job 146204245064, tentativa 1, `111c49fc7f7c8e71a8c6f907f085dac8f6eff0a5`: as cavernas de Mt. Moon e Diglett usam `Caves.png`, slot 6, 256×6368, fonte FRLG fixada. O Centro Pokémon que também apareceu pelo nome foi descartado. O recorte seguinte desenha Wellspring em 32×24 e prova apenas o corredor até o ponto de Plasma, a volta e a costura proposta com a Rota 3. Sem copiar geografia dos doadores, instalar mapas, escrever arte ou ativar eventos.
