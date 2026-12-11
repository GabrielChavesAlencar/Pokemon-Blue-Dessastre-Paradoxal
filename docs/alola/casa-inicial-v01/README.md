# Casa inicial de Melemele — MapID 6027 — v01 USUM

Estado: aprovada visualmente por Gabriel em 11/12/2026 (BRT); sem transfer novo, integração à campanha ou teste no Game.exe.

- Base: `qa/mapid-alola-campaign-unified@85ae3016c4f80797b4cc1ab4b0c9b02a0e3ee9a4`. Registro reserva `alola:usum:player_home` no 6027. Os 22 × 16 tiles e a porta frontal conservam a escala e a posição de QA. A vista 2D representa um piso só.
- Referências: [sala de USUM](https://archives.bulbagarden.net/wiki/File:Player_House_main_room_USUM.png), [quarto de USUM](https://archives.bulbagarden.net/wiki/File:Players_house_male_players_room_USUM.png), [prólogo de USUM](https://www.thonky.com/pokemon-ultra-sun-ultra-moon/beginning-the-game). A planta e mobiliário foram reconstruídos com tiles existentes de Kanto `Interior general`; nenhum pixel de USUM está na matriz. O tapete usa equivalente azul de Kanto, não o desenho original de Snorlax.
- Arte: cozinha em L à esquerda, mesa sobre tapete verde, TV entre as portas, quarto do jogador no canto superior direito com escrivaninha ao norte e cama à direita, quarto da mãe à esquerda. A janela lateral não é passagem para a varanda.
- Contrato da porta em QA lido de `alola_route01_primary_home.py`: casa aproximação (11,13), soleira (11,14); Rota 1B porta (42,36), chegada (42,37). A prévia preserva esse alinhamento e não altera o código nem cria transfer. As âncoras internas da proposta (saída do quarto (16,7), ponto inicial provisório (17,4), mesa (15,4)) não são as do protótipo antigo com quarto à esquerda. Não migrar o spawn ou eventos sem validação específica.
- Verificação local: três camadas de 352 células, 186 células livres conectadas no modelo da prévia, todas as aproximações alcançáveis, saída central, quarto do jogador sem saída falsa, renderização reproduzida byte a byte. Isso não prova passabilidade nem save/reload no motor.

SHA-256 matriz: `611e8943a36fef79977fef53d0cd5814c6ed2271853c59917c351890ec0d6a93`.
SHA-256 PNG limpo: `8694cfffd112b2c55664dc2e0976ce0d6e709d51b4d1dab3a5663518c99ac5c6`.
