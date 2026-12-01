# Pesquisa e planejamento de batalhas até Paldea

## O que o portal está mostrando

Este catálogo histórico documenta adversários, equipes, níveis e variações **das edições originais indicadas na ficha**. O selo **Não implementado** indica que aquela escalação histórica não tem ligação verificada com uma batalha no Blue. É possível haver outro time do mesmo personagem no catálogo do Blue; o selo fica apenas na referência adicional. Nenhum arquivo do jogo, estatística de implementação ou save é alterado pelo portal.

O catálogo Blue continua separado: inclui conteúdo do jogo-base, integrações e pilotos que têm exportações próprias. A escala por dificuldade de 70%/90% pertence a esse catálogo quando comprovada. Não se aplica a estas fichas de referência. Classe, rota, versão, inicial, revanche, forma e fase só aparecem quando documentados. O número do registro da fonte é uma referência ao arquivo consultado, **não** um MapID ou ID PBS do Blue.

### Cobertura consolidada

<!-- COVERAGE_START -->
| Região | Treinador | Ginásio/prova | Chefe/rival | Liga/Copa | Total | Com equipe |
|---|---:|---:|---:|---:|---:|---:|
| Kanto | 159 | 0 | 3 | 0 | 162 | 162 |
| Johto | 144 | 15 | 31 | 10 | 200 | 200 |
| Hoenn | 238 | 0 | 14 | 0 | 252 | 251 |
| Sinnoh | 631 | 16 | 71 | 10 | 728 | 723 |
| Unova | 542 | 11 | 53 | 9 | 615 | 613 |
| Kalos | 445 | 24 | 98 | 10 | 577 | 577 |
| Alola | 153 | 8 | 63 | 54 | 278 | 278 |
| Galar | 58 | 10 | 20 | 77 | 165 | 165 |
| Hisui | 3 | 0 | 39 | 0 | 42 | 42 |
| Paldea | 289 | 23 | 52 | 12 | 376 | 376 |
| **Total** | | | | | **3395** | **3387** |
<!-- COVERAGE_END -->

As contagens medem **registros de combate ou variantes**, não pessoas únicas, percentual do jogo, nem cobertura exaustiva dos cartuchos. Um mesmo adversário pode ter várias equipes. Inventários regulares variam por região; locais ainda não identificados permanecem indicados como tal. A tela agrupa treinadores principais quando a identidade é conhecida e omite duplicatas exatas já presentes no Blue. O corpus não vira automaticamente uma lista de implementação.

## Fontes e limites por região

| Região | Edição e referência principal | Pendente / decisão para o Blue |
|---|---|---|
| Kanto | [FRLG, descompilação pinada](https://github.com/pret/pokefirered/tree/ce6406d). Partes de rotas e Armazém Rocket/Sevii ligados aos scripts; líderes e Liga atuais permanecem no catálogo Blue. | Cruzar os treinadores ausentes com os mapas ativos, preservar finais e revanches já aceitos e verificar Sevii separadamente. Não redistribuir ativos ou ROM. |
| Johto | [HeartGold/SoulSilver, descompilação pinada](https://github.com/pret/pokeheartgold/tree/1bb969b). Inclui líderes ainda ausentes no catálogo Blue, Liga, revanches, Silver, Rocket e Kimono Girls. | Conferir mapa/ator/retorno da prévia privada e escolher contratos HGSS/Crystal antes de materializar. Não usar índices de origem como MapIDs. |
| Hoenn | [Emerald, descompilação pinada](https://github.com/pret/pokeemerald/tree/3dfc6a0). Times de rotas e Frontier; a equipe de Noland é sorteada, portanto não há time fixo. | Cruzar nomes/warps/PBS da edição escolhida com os dados já publicados, e provar o funcionamento de cada modalidade do Frontier. |
| Sinnoh | [Trainer data de Platinum](https://github.com/pret/pokeplatinum/tree/79f40c44924565dc1e88a498db9728f633dabe01/res/trainers/data) e [exportação Platinum do cartucho](https://github.com/JonatanUHC/PokeFeur/blob/012259145f9f29fb33d64ecc218dff1c966bb1fd/vanilla_exports/pokemon_platinum_version_usa.js). A lista exclui entradas de teste/inativas; o cruzamento dos times normalizados foi feito com o descompilado. | Ligar locais restantes, cenário e IDs. Níveis de Platinum são referência histórica, não nível nativo da campanha Blue. Instalação e aceite seguem próprios. |
| Unova | [Black](https://github.com/JonatanUHC/PokeFeur/blob/012259145f9f29fb33d64ecc218dff1c966bb1fd/vanilla_exports/pokemon_black_version_usa_europe_ndsi_enhanced.js) e [White](https://github.com/JonatanUHC/PokeFeur/blob/012259145f9f29fb33d64ecc218dff1c966bb1fd/vanilla_exports/pokemon_white_version_usa_europe_ndsi_enhanced.js). As diferenças de edição foram preservadas; os contextos de Black 2/White 2 não foram misturados. | O contrato atual é White/BW. Verificar encontro, localização e a cadeia de N/Ghetsis em base montada. Não transformar uma alternativa Black em fato da campanha White. |
| Kalos | [X](https://github.com/JonatanUHC/PokeFeur/blob/012259145f9f29fb33d64ecc218dff1c966bb1fd/vanilla_exports/pokemon_x_usa_en_ja_fr_de_es_it_ko_decrypted.js) / [Y](https://github.com/JonatanUHC/PokeFeur/blob/012259145f9f29fb33d64ecc218dff1c966bb1fd/vanilla_exports/pokemon_y_usa_en_ja_fr_de_es_it_ko_decrypted.js). Inclui ginásios, Liga e adversários do Battle Château; revanches de Château não são revanches da Liga. Dummies e linhas sem identificação suficiente ficam de fora. | Decidir política X/Y quando houver diferenças, comprovar sprites, ligações e perfil de oponentes da Maison. Não inventar projeções Blue ou eventos sem terreno. |
| Alola | [Mapas e tabelas SM/USUM](https://www.serebii.net/pokearth/alola/) e páginas de referência por ficha. Separa provas, Kahunas, Elite Four, desafios finais e defesas do título; não chama prova de ginásio. | Conferir demais cavernas/cidades, Battle Tree e Rainbow Rocket antes de declarar o recorte integral. Provar fluxo de provas, aliados e recompensas. |
| Galar | [Mapas Sword/Shield e rosters](https://www.serebii.net/pokearth/galar/) e páginas por ficha. A Copa dos Campeões substitui Elite Four; distinguir equipes exclusivas, etapas da Copa e rematches. Uma variante tardia de Milo com itens conflitantes na fonte ficou fora. | Rever estádios, DLC, Battle Tower e Galarian Star Tournament. Implementar condições de Dynamax e exclusivo da edição só depois de fonte e cenário confirmados. |
| Hisui | [Legends: Arceus](https://www.serebii.net/legendsarceus/) e registros de partidas ligados às fichas. Inclui Volo, Giratina, nobres e lutas selecionadas. Não existe Liga/Elite Four nessa edição. | Conferir treino e missões restantes; preservar fases distintas dos nobres. |
| Paldea | [Scarlet](https://github.com/JonatanUHC/PokeFeur/blob/012259145f9f29fb33d64ecc218dff1c966bb1fd/vanilla_exports/pokemon_scarlet_global_en.js) / [Violet](https://github.com/JonatanUHC/PokeFeur/blob/012259145f9f29fb33d64ecc218dff1c966bb1fd/vanilla_exports/pokemon_violet_global_en.js), com [conferência de áreas e gatilhos](https://www.serebii.net/pokearth/paldea/). Titãs, Team Star, ginásios, Elite Four, rivais e equipes DLC são identificados. 91 registros brutos sem associação segura foram retidos fora do índice. | Verificar os encontros ainda sem vínculo, condições de jornada, fases dos Titãs, Starmobiles e regras de Tera. Identificar DLC e Parque Blueberry separadamente, sem supor nível automático. |

As ligações dos arquivos originais e a evidência adicional de local aparecem nos cartões quando os dados as contêm. As exportações são leituras factuais de cartuchos, não uma licença para publicar arquivos do jogo. O portal guarda somente os nomes, contextos, espécies/níveis de referência, chaves e links; usa os sprites que já são mostrados na Pokédex, e identifica imagens de espécie-base quando não há arte de determinada forma.

## Ordem para sair da pesquisa e entrar no jogo

1. **Contrato por encontro**: identificar edição, região, função, ator, mapa, entrada e retorno, pré-requisitos, versão, família de rematches e fase da história. Fazer o inventário de registros não localizados e guardar conflitos de fonte explícitos.
2. **Ancorar dados no Blue**: escolher Sprite/MapID/EventID a partir de inventário real e registro central; não copiar ID original nem reusar ID ocupado. Vincular tipos PBS, variantes, equipes, níveis de campanha e formas respeitando a fonte aprovada. Conservar o time histórico separado.
3. **Montar sem ativar**: arquivos de mapa/PBS/Ruby em ramo separado, gatilhos opt-in, dupla/fase/derrota tratadas. Preservar saída, recibos de vitória, desbloqueios e saves existentes. Sem ativos não licenciados em commits.
4. **Provar a batalha real em ambiente isolado**: ida/volta, diálogo, equipe e regras esperadas, vitória/derrota, rematch, reabertura e recuperação. Testes separados no Windows e JoiPlay se aplicável. Um arquivo PBS, preview ou imagem no site não prova aceitação.
5. **Promover ficha somente por evidência**: exportar o oponente e o time do Blue com revisão, evidência e variantes efetivas. Retirar o selo apenas da escalação ligada e validada, sem atribuir o resultado aos demais perfis históricos. Publicar pelo canal autorizado.

## Reprocessar a pesquisa

O script [export-planned-battles.py](../site/scripts/export-planned-battles.py) recebe arrays JSON de encontros revisados, com região, nome, área (quando identificada), papel, edição, link, equipe opcional e identificador/contexto da fonte. Gera os arquivos `site/public/data/planned-battles-*.json`. Os dados são carregados por região para não transferir todas as fichas a cada visita. Não execute código dos dumps para renderizar a página; use somente dados normalizados e validados. Uma referência com time dinâmico/ausente fica sem equipe em vez de exibir membros inventados.

## Equipes por nível e evoluções

Cada equipe (inclusive as revanches com dados) tem três abas: **Equipe-base**, **Time por nível** e **Evoluções**. O nível informado pertence à ficha; não filtra adversários. Para equipes comuns com escala confirmada, os três primeiros modos usam 70% do maior nível sem ovos, e Master usa 90%, arredondados para baixo com mínimo 1. As mudanças partem sempre da equipe-base. Exemplo da ficha de Anthony: Caterpie → Metapod no nível inimigo 12, e → Butterfree no 15.

A projeção segue [Campaign.rb](../scripts/battle_polish/Campaign.rb) e [EvolutionScaling.rb](../scripts/battle_polish/EvolutionScaling.rb): evolução por nível natural +5, item simples 30, troca 40 e amizade 45. O guia mostra o limite no adversário e o nível equivalente do jogador, que pode não ser atingível num modo. Esta prévia não presume horário ou gênero nem escolhe quando mais de um destino está elegível, e não simula reforços Master, substituições por limites de atributos nem ajustes adicionais. Chefes, rivais e Liga mantêm a escalação autoral. Para equipes externas, as evoluções disponíveis vêm da Pokédex do portal como referência, não como previsão para o Blue ou promessa da edição original.

Quando houver mais de um destino na Pokédex, a aba **Time por nível** mostra também os caminhos separados. Wurmple tem Silcoon e Cascoon no nível natural 7, conforme a personalidade, e cada ramo tem sua própria forma final. Para Nincada, Ninjask é a evolução principal no nível natural 20. Shedinja é bônus que exige espaço no time e uma Poké Bola; não substitui Ninjask na previsão. Esses métodos especiais aparecem como referência e não passam a fazer parte do simulador automático do treinador.

Para equipes com o selo **Não implementado**, **Time por nível** exibe as imagens e os níveis originais de cada posição, além das evoluções conhecidas da Pokédex. Exemplo: Mali (Rota 2 de Unova) tem Purrloin no nível 7 na referência; Liepard é uma evolução natural no nível 20, não uma previsão do confronto no Blue. Quando uma forma não tem correspondência confirmada, o guia sinaliza a imagem-base e não inventa sua evolução.
