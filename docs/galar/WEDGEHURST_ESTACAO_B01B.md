# Galar B01b | interior da estação de Wedgehurst

Segundo recorte físico de [B01b](PLANO_EXECUCAO_WORKFLOWS.md), depois do [exterior](WEDGEHURST_B01B_TERRENO.md). É **um candidato autoral de 27 × 18 tiles**, separado da rua, integrado a nenhum mapa e sem serviço ferroviário ou loja ativos.

## Fonte e desenho

A [prévia da estação de Sword/Shield](https://www.gamesradar.com/pokemon-sword-and-shield-shows-off-a-new-town-during-gamescom-featuring-a-train-station-and-lots-of-wooloos/) mostra hall de acesso, assentos, catracas e atendimento. O [percurso e inventário da estação](https://bulbapedia.bulbagarden.net/wiki/Wedgehurst_Station) distinguem bilheteria, catraca, Poké Mart e trem inicialmente atrasado. O [site oficial das expansões](https://swordshield.pokemon.com/en-us/expansionpass/update/) confirma o papel posterior da estação para o conteúdo de Galar fora do percurso principal.

Os recortes comprovam a organização da área pública, não uma planta da plataforma. O desenho combina vestíbulo sul, bilheteria de um lado, balcão de loja do outro, bancos no hall e linha fechada de catracas ao norte. Troca a arquitetura 3D por piso e mobiliário equivalentes de Kanto. Não representa o trem ou a face oposta da plataforma como áreas jogáveis. Nenhuma captura, textura externa, voz, texto original ou outro mapa foi incorporado.

## Identidade, testes e próximos passos

- Única reserva confirmada: **7023** (`galar:swsh:wedgehurst_station`), em nome de Galar. Wedgehurst exterior (7001), saída ao hall e embarques são contratos futuros. Não reservar outro mapa para o balcão ou plataforma neste lote.
- Paleta montada do interior de Kanto (Map278, papel de origem 7, `Interior general.png`), autenticada pelo hash. O builder confirma que todas as peças originais existem e que as peças usadas respeitam as máscaras. A malha tem **295 células públicas conectadas**, com portão norte e saída sul selados.
- `python qa/mapid_lab/galar_wedgehurst_station.py <MapID Lab com Kanto> <nova pasta de teste fora do jogo>` escreve apenas `Map7023.rxdata` e recibo JSON. Nenhum índice, transporte global, save ou objeto de campanha é alterado.
- A prova desta rodada é estrutural com máscaras sintéticas e leitura do formato RPG::Map. Não prova a aparência no motor, as filas, a programação dos serviços nem a volta de trem. O próximo lote dependente é B01c (ligação física protegida do corredor Postwick–Rota 1–Wedgehurst, sem dar embarque). Estação–Meetup Spot e retorno são B02, com condições de história. Isle of Armor e Crown Tundra ganham seus próprios gates posteriores, independentes do trem inicial e do acesso regional.
