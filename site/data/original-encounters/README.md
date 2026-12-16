# Referências de Pokémon selvagens nos jogos originais

Este catálogo alimenta **Localizações** e a busca inversa na Pokédex do Portal Blue. Ele não é entrada do motor nem modifica MapIDs, o progresso das regiões, a instalação, as tabelas de encontro do Blue ou dados de save.

| Atlas | Fichas | Com espécies de referência | Tabela selvagem não aplicável à ficha | Sem referência precisa |
| --- | ---: | ---: | ---: | ---: |
| Alola | 153 | 90 | 56 | 7 |
| Galar e expansões | 165 | 81 | 78 | 6 |
| Paldea, Kitakami e Blueberry | 199 | 88 | 55 | 56 |
| Hisui (em planejamento) | 149 | 100 | 47 | 2 |
| Total | 666 | 359 | 236 | 71 |

## Como manter os arquivos

- A chave é o ID canônico da ficha em `site/public/data/<região>-atlas.json`, não o número do mapa. Cada entrada publicada tem links para a fonte usada e grupos por método e/ou edição. Os grupos dos originais listam presença de espécies sem converter frequência, clima, horário, requisito de progressão ou nível em uma regra do Blue.
- Use `null` para fichas editorialmente fora do escopo de encontros selvagens, como casas, salas de serviço e arenas comuns. Chave ausente é **sem referência precisa**, não “sem Pokémon”. Quando a checagem exige explicação, use um registro com `state: "not-applicable"` ou `"unverified"`, `note` e `sources`, sem lista de espécies. Encontros especiais comprovadamente capturáveis (por exemplo, Unown de Hisui ou reides de Galar) têm grupo explícito.
- Não herdar a fauna de um mapa vizinho, caverna principal, cidade ou bioma para uma ficha de setor, piso ou sala. Tabelas gerais só servem à ficha geral correspondente. A maior parte das 56 pendências de Paldea são subdivisões da arte aprovada e cavernas sem tabela independente. Snowpoint Temple em Hisui tem espécies confirmadas no piso de entrada (1F), mas a tabela do templo inteiro não foi reaproveitada em 2F/3F.
- Espécies usam número nacional, nome da fonte e sinal de forma alternativa quando aplicável. Na Pokédex só se vincula a forma alternativa se ela tiver correspondência exata; desconhecida não vira a forma comum. Presentes, trocas, batalhas de treinador e chefes não capturáveis não são incluídos como selvagens.
- A configuração da prévia do **Blue** aparece separadamente quando há fonte do projeto suficiente. Duas dessas tabelas estão registradas em `../blue-atlas-preview-encounters.json` (Rota 1 de Alola e de Galar); a inspeção da fonte não equivale a teste de captura no jogo.

## Fontes e atribuição

- Alola e Galar: *The Complete Pokédex Dataset by Cristobal Mitchell*, [base e atribuição](https://github.com/cristobalmitchell/pokedex), [licença dos dados e fontes upstream](https://github.com/cristobalmitchell/pokedex/blob/main/DATA_LICENSE.md), incluindo [PokéAPI (BSD-3-Clause)](https://github.com/cristobalmitchell/pokedex/blob/main/LICENSE-PokeAPI.md). O recorte derivado desses dados é não comercial e compartilhado sob [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/). Os CSVs completos não são distribuídos aqui. SHA-256 do snapshot de `encounters.csv`: `ed93ec0f753d88ff8d3203da892511f382f1a02408dc9270213262778995ba0a`.
- Subáreas de Alola: [Scotts-Thoughts/pokemon-data por localidade](https://github.com/Scotts-Thoughts/pokemon-data/tree/main/encounters/by_location), com o link da edição na respectiva ficha. Nos originais há exceções urbanas estritas, por exemplo, o terreno de captura e a água de setores identificados em Hau’oli. Não se aplica a casas e lojas próximas.
- Fonte pontual para Galar: [Route 9 Tunnel, sem selvagens no trecho original](https://www.thonky.com/pokemon-sword-shield/galar-route-9), separado da tabela da Rota 9.
- Paldea e DLCs: [Pokémon Database](https://pokemondb.net/location), [PokéIDB](https://pokeidb.com/), [Bulbapedia](https://bulbapedia.bulbagarden.net/) e fontes pontuais documentadas na ficha; áreas e métodos sem uma delimitação confiável ficam sem espécies em vez de copiar as do entorno.
- Hisui: [Pokéarth Hisui, do Serebii](https://www.serebii.net/pokearth/hisui/) e material complementar por mecanismo; o crédito e a página de cada área ou captura especial estão na própria ficha.

## Segunda rodada de verificação

Das 187 fichas sem prova na primeira rodada, 116 puderam ser classificadas. Foram acrescentadas referências para 13 grutas nomeadas do Terário, seções exatas de Kitakami e Área Zero, cavernas e trechos externos separados de Alola e capturas fixas de Galar. Capturas únicas são distinguidas das aparições recorrentes; chefes não capturáveis ficam em notas, não em listas de Pokémon selvagens. As áreas urbanas verificadas de Paldea não puxam fauna de seus arredores.
