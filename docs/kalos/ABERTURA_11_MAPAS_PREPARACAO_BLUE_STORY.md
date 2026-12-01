# Abertura de Kalos: 11 mapas anônimos antes do Blue-Story

A construção inicial de
[`kalos_opening_bundle.py`](../../scripts/regions/kalos_opening_bundle.py)
lê três layouts em
[`opening-original-layouts.json`](../../data/regions/kalos/opening-original-layouts.json)
e oito do [construtor de terreno](../../scripts/regions/kalos_opening_terrain.py).
O mapa legado de Vaniville não declarava `new_game_spawn`. O construtor
precisava desse campo tanto para conferir os portais como para emitir o
manifesto. Ele agora normaliza a omissão para `None`, conservando o
ponto explícito no Quarto (2,1).

| Grupo | Mapas autorais | Doador Kanto |
|---|---|---|
| Exterior (7) | Vaniville, R1, Aquacorde, R2, Floresta, R3, Santalune | role 5, Outside |
| Interior (4) | Quarto, Térreo, Centro Pokémon, Ginásio | role 7, Interior general |

A execução **real do construtor** com os arquivos oficiais de referência
FRLG role 5 e 7, em base local descartável, produziu 11 objetos RGSS
`RPG::Map` anônimos e 20 portas simbólicas recíprocas (10 arestas).
A base não mudou, não foi emitido um MapInfos modificado e nenhum ID
foi escolhido. O teste versionado repete o contrato integral com um
doador sintético independente, sem redistribuir arquivos originais.
Essa saída não monta eventos, PBS, batalhas, Ruby, seleção de região,
publicação nem acesso a save; não é prova de campanha pronta.

## Entrada para futura integração, não autorização

1. Obter novo censo somente leitura da instalação exata do Windows
   (`scripts/windows/Bootstrap.cs` acompanha a main e chama
   `scripts/install_game.py`) e da receita exata Android. O
   [registro central](../MAPIDS_REGISTRO_CENTRAL.md) informa 592 mapas
   publicados (207 Decades + 182 Kanto + 203 Hoenn) no censo histórico,
   0 Kalos alocados e regras de exclusão de interiores decorativos.
   Isso não certifica disponibilidade em outro snapshot. Os IDs nas
   provas nativas descartáveis são excluídos da decisão.
2. Depois de auditadas as reservas ativas e referências, aprovar uma
   exportação central com **11 relações origem→destino concordantes**
   nas duas plataformas, revisão de fonte e SHA do MapInfos próprio
   de cada etapa. Aquele censo não substitui o registro central.
3. Usar `Claim.kalos_opening_reservations` de
   [composição de mapas](../../scripts/regions/kalos_johto_production_maps.py)
   e o construtor com `--central-reservations` em área destacada. A
   variante com `--story --battles` também verifica gráficos oficiais
   já instalados e os catálogos PBS; não foi executada neste teste.
   Conferir o índice, arquivos novos e hashes nos verificadores
   KA27/28/29, sem carregar Ruby ou ativar a região.
4. Ainda será necessário um estágio transacional da receita real que
   proteja os mapas/saves existentes, compile em cópia e prove que o
   menu de início, a sessão contínua e o retorno seguro usam apenas
   identidades regionais aprovadas. Não publicar antes dessa prova.

Não há vínculo da abertura Kalos no Blue-Story público nesta etapa.
