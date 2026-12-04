# Paldea C01 / D01: piloto de terreno de Cabo Poco

**Estado:** desenho 2D autoral, exportação estática e núcleo do terreno
percorrido no Game.exe de QA. Não integrado ao instalador nem publicado. Somente
`paldea:sv:cabo_poco` (8000), já reservado no registro MapID Lab. Nenhum MapID
novo e nenhuma alteração de posição ou de acesso no instalador.

## Referências e transposição

- [PD03, primeiro recorte](PALDEA_PD03_DESENHO_E_PRIMEIRO_RECORTE.md) e
  [PD05, atlas e regra de tiles de Kanto](PALDEA_PD05_ATLAS_VISUAL_E_TILES_KANTO.md).
- [Cabo Poco em Scarlet/Violet, captura do jogo](https://archives.bulbagarden.net/wiki/File:Cabo_Poco_SV.png)
  e [casa do jogador, captura do jogo](https://archives.bulbagarden.net/wiki/File:Cabo_Poco_Player_house_SV.png).
  [Registro do percurso inicial no jogo](https://bulbapedia.bulbagarden.net/wiki/Walkthrough:Pok%C3%A9mon_Scarlet_and_Violet/Part_1)
  e [referência de lugares de interesse](https://bulbapedia.bulbagarden.net/wiki/Cabo_Poco).
- [Pokémon, retrospectiva oficial](https://www.pokemon.com/uk/features/reminisce-on-pokemon-scarlet-and-pokemon-violet-with-the-pokemon-tcg)
  confirma a vila como cenário da introdução. O material do TCG não foi usado
  para posição nem escala. Nas capturas, o relevo e a relação entre as duas
  casas apoiam o traçado; as coordenadas abaixo são uma adaptação 2D, não
  uma planta extraída. Capturas e modelos de Scarlet/Violet não foram copiados,
  embutidos nem convertidos.

O piloto tem **46 × 34 tiles**, duas fachadas reconhecíveis e três cotas
representadas no 2D. O jogador pode sair da frente da casa em direção ao
quintal ou pela escadaria até a fachada de Nemona; uma segunda escadaria leva
à areia e à quadra a sudeste. A saída terrestre de Poco Path fica ao norte,
com a aproximação visível e a passagem fechada no piloto. A borda do mar é
só cenário nesta etapa. O desenho evita interiores e casas descartáveis.
A parte exterior da casa do jogador é marco; o interior reservado em 8027,
o acesso a Poco Path (8028), Inlet Grotto, farol, inicial, luta e música
são etapas independentes. Os IDs existentes não são tocados.

## Paleta e reprodução

A geometria foi composta manualmente em
[`paldea_cabo_poco_layout.json`](../qa/mapid_lab/paldea_cabo_poco_layout.json).
O gerador **não carrega a geometria de Pallet para usar como modelo**: uma
vez lido o ID de paleta do mapa-âncora, ele descarta seus demais campos.
Usa o mesmo `Outside` de Pallet de Essentials FRLG 21.1 V1.1, incluindo o
autotile de mar já disponível e as tabelas de passagem, prioridade e
terreno validadas por SHA-256. Na montagem BigID do Kanto, resolve a
paleta pelo mapa Pallet 276 em vez de supor um índice fixo. Não copia ou
empacota PNGs, assets, mapas de terceiros ou arquivos de jogo.

Em uma cópia descartável já montada, com Pallet no ID 276:

```bash
python qa/mapid_lab/paldea_cabo_poco.py --mode installed \
  --kanto-root /tmp/instalacao-descartavel --out /tmp/cabo-poco-stage
```

Use `--mode source` com uma extração local e autorizada da fonte do
Kanto (Pallet no ID 5) para validar somente esta paleta e a exportação.
O destino deve ser separado e novo. O gerador recusa fonte/MapInfo
incompatíveis, colisão física/lógica com 8000, paleta não auditada e
sobreposição de elementos. O lote resultante contém só `Map8000.rxdata`,
uma cópia candidata de `MapInfos.rxdata` com uma única entrada a mais, e
um recibo. **Não copie o índice feito em modo source para uma instalação**;
no modo installed, regenere com a própria cópia descartável. Não há
instrução para tocar em saves ou instalar no usuário.

## Evidência e próximo portão

Com o conteúdo do arquivo FRLG de SHA-256
`48883c8217bcd9e7fa1b9446bddaa9db5f9715a7ba73ac02785b6660769e2683`,
a passagem estática, em duas mãos, alcança **854 células**, incluindo o
quintal, as duas escadas, a frente de cada casa, a quadra e a chegada
à barreira norte. A trava e as bordas não são alcançáveis; o mapa tem
zero eventos e transferências. O arquivo recriado com o ID da paleta
FRLG fonte (= 1) tem SHA-256
`8c8f81cda80ab6dd6745c2317bc314873ecc0cacbf7725da2c7926f58a6f79ed`.
Uma paleta de outro número no Lab gera outro hash do arquivo, sem mudar
as células. Existe prova de colisão, percurso e retorno no motor Windows, abaixo.
A comparação visual manual da versão 2D com as referências, a integração
ao instalador e os eventos de campanha não fazem parte deste portão.
Android, NPC regional, publicação, `main` e Blue-Story estão fora.


### Portão Windows CP02 aprovado no Game.exe de QA

`paldea_cabo_poco_native.py` monta o mesmo lote sobre um Kanto reindexado
descartável de 178 mapas no runner e só injeta a sonda no Game.exe de QA.
Compila primeiro o Kanto sozinho. Depois compara os bytes de 385 mapas,
a tabela de tilesets, a arte de Kanto e as conexões, a partir desse
exemplar compilado.
O trajeto fixo requer 132 movimentos no motor, incluindo a ida e a volta
por cada escadaria, as duas fachadas, o quintal, a quadra e a areia. Também
tenta seis movimentos que devem ser recusados: duas fachadas, a barreira
para Poco Path, um desvio de cada escadaria e a borda do mar. Nenhuma
transferência, reposição durante a caminhada ou gravação de save é aceita.
O workflow fica em `.github/workflows/` no ramo QA isolado; não empacota nem publica o jogo.

A [rodada 47251389067](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47251389067)
aprovou os 132 passos, seis bloqueios e o marcador
`MAPID_PALDEA_CP02_NATIVE_CABO_POCO_TERRACES_AND_COAST_OK`. Os 385 mapas
preexistentes, a arte/paleta e as conexões não mudaram após a compilação
da base; o jogo voltou à posição inicial, sem salvar nem transferir.
Não foi provado acesso pelo NPC ou pelo Novo Jogo em uma instalação real.
