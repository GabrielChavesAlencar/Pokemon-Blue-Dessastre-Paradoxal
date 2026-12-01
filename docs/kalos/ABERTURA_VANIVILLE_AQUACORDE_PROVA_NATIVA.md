# Corredor inicial até Aquacorde no motor (QA isolado)

O [piloto #446](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/pull/446)
já verificou Quarto ↔ Térreo ↔ Vaniville em Windows hospedado: 4
transferências nativas e 3 reaberturas de saves descartáveis. Não abriu a
saída R1. Esta prova usa o mesmo ponto de chegada de Vaniville (5,6),
conserva o traçado autoral da vila e verifica o trecho seguinte.

- **Vaniville (19×14)** é lida do
  [layout autoral](../../data/regions/kalos/opening-original-layouts.json).
- **Rota 1 (19×13)** e **Aquacorde (27×21)** vêm do
  [construtor de terreno](../../scripts/regions/kalos_opening_terrain.py).
- As quatro transferências usam coordenadas recíprocas e a direção
  original de entrada, sem atalhos. A cena deve completar **78 passos**
  entre as transferências, passar pelo centro da praça em (13,10) e
  retornar ao ponto de partida. Depois da posição inicial, o teste não
  teleporta o jogador nem chama configuração manual de mapas.
- Térreo e Rota 2 permanecem fechados nesta cópia, sem substituir
  eventos de história. Não inclui escolha de inicial, batalhas, saves,
  Android, outros mapas, viagem regional ou seleção de Kalos.

O [workflow existente](../../.github/workflows/kalos-r17-native-dry.yml)
reutiliza a compilação fixada do produto
`e53a9b9f2ec1b9c222133f79efc2a7e525b4cb75`, conserva as provas R17/R22
e roda este quarto escopo só em uma nova cópia/perfil descartáveis.
Os IDs 297–299 já verificados na base só podem entrar se o índice
fixado E os arquivos de origem confirmarem novamente que estão livres.
Nenhuma reserva global, instalação do público ou publicação é feita.

Aceite: `KALOS_OPENING_CONTIGUOUS_NATIVE_OK:3_MAPS_4_TRANSFERS_78_STEPS`.
A estrutura Marshal, a tabela do doador Kanto role 5 e a continuidade
do caminho autoral passaram localmente. A circulação no motor precisa
ser confirmada no runner Windows.
