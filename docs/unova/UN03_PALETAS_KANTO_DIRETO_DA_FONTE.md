# UN03: alternativas de Kanto para Striaton e Dreamyard

A direção visual de Gabriel é Kanto. Os rascunhos anteriores em Blue permanecem somente como evidência histórica de coordenadas, fluxo e colisão; não são arte para novos mapas. São mantidas as geometrias editáveis de Unova e os roteiros Black/White 1, sem usar mapas prontos de outras regiões.

Primeiro gate: ler os slots de tilesets do FRLG original fixado, usando exteriores de Pallet/Pewter, floresta de Viridian e ginásio de Pewter só para identificar paletas. Loga nomes, dimensões e hashes/associações de autotiles. Não importa mapa, evento, script, imagem ou dado no jogo, nem anexa material do doador; sem mudança no registro. Se a fonte passar, escolher peças concretas e verificar prioridades e colisão, preparar amostra editável com Kanto, então validar caminho norte e sul no motor em cópia descartável. Striaton continua fechado no candidato 992. A fonte exige crédito à equipe original de Pokémon Essentials; nenhum direito de distribuir assets de terceiros é presumido.

## Primeira checagem de origem aprovada

[Ubuntu 47654153555](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47654153555), job 146096626796, tentativa 1, `ffb9e116828aadc5940b82a41ed9796518c3bc41`: Pallet, Pewter externo e Floresta de Viridian usam `Outside.png`, slot 1, 256×16064, SHA-256 `269d26248caa09c44596e0bfcdcd0034f9b39957288461a428875f8c1aca0650`. Ginásio de Pewter usa `Gyms interior.png`, slot 14, 256×4608, SHA-256 `25fafd19dcc67a3e78b9a144cbab5a3322fb49dbc78f42260de473c0b1502b52`; reservado para checar no recorte próprio. Certifica identidade, não aparência ou colisão.

A rodada seguinte usa apenas `Outside.png` do mesmo arquivo original para classificar peças FRLG candidatas pelas regras de passagem e pela cor, sem copiar geometrias. É um rascunho em memória para comparar cada célula passável de Striaton e Dreamyard e manter apenas as saídas já propostas. A terceira camada decorativa e o ginásio não entram nesta primeira rodada. Não instala nem abre o norte da Rota 2.

## Colisão dos exteriores no motor

[Windows 47657266824](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47657266824), job 146106478076, tentativa 1, `76e0dde3449788d8e8c13949a85a0d85dc9c1f7a`, `UNOVA_UN03_KANTO_CORRIDOR_NATIVE_DETACHED_OK`: o motor conferiu as quatro direções em 1.824 células de dois mapas temporários, 38/38 passos em Striaton e 25/25 em Dreamyard; três limiares na borda, sem transferências ativadas. 207 mapas de base preservados, nenhum evento/salvamento instalado. A imagem não foi renderizada: este recibo comprova colisão, não aparência. Ubuntu 47657266587 e 47657266655 passaram na mesma revisão.

Próximo recorte: o interior autoral do ginásio, em três estados de cortina (0, 1, 2), usando a paleta de Kanto do slot 14 diretamente da fonte. Validar máscaras, acesso às placas, percurso e retorno; só após esse teste de fonte, provar no motor. Não abrir acesso pela cidade ou ativar desafios/insígnias neste recorte.

[Ubuntu 47660301381](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47660301381), job 146116065748, tentativa 1, `79fb4143a9df949944fe3ee65e2701db9e1bb3c8`, `UNOVA_UN03_KANTO_GYM_CURTAINS_SOURCE_ONLY`: nas três máscaras do ginásio, as 2.139 células correspondem ao desenho, com guia a 8 passos, placas em ordem, líder inacessível com 0 ou 1 cortina abertas e 24 passos ida ou volta com as 2 abertas. Borda fechada. A seleção de peças é provisória, sem aprovar cor ou renderização. A prova original do motor deve agora medir as mesmas três máscaras, incluindo todos os pontos das placas e do guia, sem ativar eventos.

[Windows 47660394899](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47660394899), tentativa 1, job 146116359868, `7ef8b3cc9486604b5ccecb1fbf28ec0b1045fa9a`: `UNOVA_UN03_KANTO_GYM_CURTAINS_NATIVE_DETACHED_OK`. O motor conferiu as quatro direções em 2.139 células e 42 verificações de chegada/retorno para guia e placas. Sem caminho ao líder nos estados 0/1; 24 passos em cada sentido no estado 2. Zero bordas, eventos, mapas instalados e saves; 207 mapas originais preservados. É uma prova de colisão ainda sem renderização. Ubuntu 47660394611 passou na mesma revisão.

## Encaixe de acessos, sem instalação

Próximo recorte: três pares recíprocos, Rota 2 ↔ Striaton, Striaton ↔ Dreamyard e Striaton ↔ ginásio. A saída do ginásio usa o vestíbulo interior, sem abrir a borda. O ensaio serializa os seis comandos de transferência separadamente, testa que nenhum desembarque dispara outra porta, consulta as reservas sem alterá-las e conserva a Rota 2 existente fechada. Abertura efetiva, posição final de arte e fluxo de Fennel ainda não estão aprovados.
