# AL01l · Hau’oli, recorte autoral da orla

O [quadro Beachfront do jogo USUM](https://www.gamerguides.com/assets/media/17/134/pokemon_usum_020_beachfront_right.jpg) mostra a faixa de rua elevada, descida para a areia e fachadas atrás da via. O [panorama do jogo USUM](https://archives.bulbagarden.net/wiki/File:Hau%27oli_City_USUM.png) separa a praia da zona comercial e da marina. O cruzamento a leste em direção à Rota 1 e a continuação pela rua são zonas de contato visual bloqueadas. Usar as imagens como referência, não como textura, mapa ou dado importado.

O desenho original tem **42 × 30** células e mantém fachadas inacessíveis a norte, rua contínua, rampa a sudeste e areia ao sul. As escadas de Kanto encenam a mudança de nível da rampa, sem reproduzir perspectiva ou coordenadas 3D. A contenção de rochas antes da água é um **limite temporário de QA**, não uma afirmação de que a orla original era inacessível para sempre. Não há corredor que contorne a rampa nem piso seco adjacente à água. Sem Surf, encontros, warp, compras, loja, ator, música nem texturas externas.

**6001** é a reserva **já existente da cidade C02 inteira**. Este recorte não instala nem usa o número: fica em memória e não é a cidade toda, a escola 6030, a Rota 1 ou a área de compras. A futura instalação precisa compor e auditar as demais zonas antes de ocupar slot, sem criar IDs por aproximação.

O CI verifica casco fechado, acessos secos e serialização sintética; depois confere a folha Outside, o Sea without shore e as três tabelas de Kanto instaladas no pacote autoral pinado (sem distribuir os arquivos). Cada célula é comparada com o desenho e a tabela de passagem, sem iniciar RPG Maker ou Game.exe.
