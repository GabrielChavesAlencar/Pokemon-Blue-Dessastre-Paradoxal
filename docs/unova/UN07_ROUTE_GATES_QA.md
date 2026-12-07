# UN07 — aproximações e fontes de QA

Não abrir mapa, receber pedra, escolher dragão ou marcar campanha com um recibo de fonte. Usar apenas tiles e sprites de Kanto pinados ou autoria aprovada nesse estilo, e documentar os layouts como autorais. O manual White de referência e limites da etapa estão no [preflight](UN07_WHITE_OPELUCID_LEAGUE_PREFLIGHT.md). A fonte Kanto não fornece mapas originais de Unova.

| Porta de evidência | SHA e workflow | Resultado |
| --- | --- | --- |
| Registro e ordem das insígnias White | `1a33cc5`, [47719497140](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47719497140) | 17 referências existentes, nenhum novo MapID. Iris em Opelucid e `LEGEND` na oitava posição. |
| Rota 8 neutra | `f4f2244`, [47719684810](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47719684810) | 1.320 células, cinco caminhadas de ida e volta, limites para Icirrus/Moor/Tubeline fechados. Falha inicial `9eb073c`: o validador exigia ponto inicial dentro do mapa. Reteste alterou só esse ponto, não a fronteira. |
| Dragonspiral baixa neutra | `43531cc`, [47719626907](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47719626907) | 1.428 células, dois patamares separados, destroços autorais, escadas e cena ausentes. Não é mapa ou puzzle exato do DS. |
| Tubeline e Rota 9 neutras | `5e1284d`, [47719775878](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47719775878) | 1.350 e 1.080 células, 4 caminhos ida e volta. Sem Ghetsis, portais ou chegada a Opelucid. |

## Dependências de história

- Em UN07, provar cada porta física de ida e volta sem abrir as áreas seguintes, então compor depois de confirmar a ordem White. Rota 8 e o bloqueio em Tubeline são gates distintos; um ensaio isolado de travessia de Rota 8 não prova o gate da pedra.
- Conferir os trechos Dragonspiral, Relic Castle e Nacrene Lenora em evidência de White; a orientação inicial consta no roadmap de fontes do projeto, U22–U24. A escolha do jogador no Castelo e as atribuições ao time de N não podem ser escritas em UN07. Qualquer diferença no prenúncio para conservar a escolha da versão unificada deve ser identificada como adaptação, não fato do original.
- Reservar o encontro pós-Liga ao mesmo ponto da primeira escolha somente em UN10, com primeira captura, quatro membros da Elite e Alder verificados. 4040 continua fechado.
