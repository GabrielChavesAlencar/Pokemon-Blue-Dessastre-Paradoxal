# Celadon: saída oeste e casa do Fly (Kanto / Android)
 
**Estado:** candidato de código em QA; não instalado nem jogado no POCO. Não confundir a saída de Celadon com uma correção da Ciclovia inteira.

## Fonte exata e escopo

- POCO arquivado identifica Celadon como MapID 372 e não tem um vizinho ativo da Rota 16 nos IDs da fonte 136–140.
- A fonte assinada desta edição do projeto liga **Celadon 114 Oeste, deslocamento 0**, a **Rota 16 136 Leste, deslocamento 0**. O alinhamento do jogo de Game Boy é diferente e não foi aplicado ao RPG Maker.
- Norte: Cut da Rota 16, portaria 137 nos dois lados, porta original da casa 138. NPC 1 dá HM02 uma vez, confirmado no código fonte oficial [FireRed](https://github.com/pret/pokefirered/blob/ce6406d8c2eaf46d543c8a2606de0c3cb1951982/data/maps/Route16_House/scripts.inc). Obter o HM é diferente de poder voar: requisitos de Kanto para Fly permanecem como já estavam.
- Sul: a obra não resulta em atalho pela Ciclovia. O Snorlax original permanece como bloqueio sem batalha e o corredor de baixo fica fechado neste candidato; o futuro trabalho precisa integrar Poké Flauta e bicicleta. A casa ao norte não depende disso.

## Preparação de uma cópia descartável

A ferramenta não modifica a entrada percorrida e escreve apenas uma nova pasta marcada como **não instalável**. Para montar, fornecer cópias autorizadas de `Data/Map372.rxdata`, `Data/MapInfos.rxdata`, `Data/Tilesets.rxdata`, `Data/map_connections.dat`, `Data/map_metadata.dat`, `Data/blue-kanto-install.json` e dependências de textura Kanto. Não copiar saves. O perfil inicial aceita a identidade dos dados compartilhados do POCO arquivado; se a instalação corrigida divergir, autenticar a sua revisão antes de alterar o perfil, não trocar cegamente hashes no manifesto. Após montar, ainda falta integrar o módulo Ruby no bootstrap real, verificar recursos e política de campo no motor, map metadata/encounters/áudio da Rota 16, revisão e teste no JoiPlay em cópia descartável.

```sh
python3 scripts/regions/stage_celadon_west_route16.py --source "/copia/Essentials FRLG"
python3 scripts/regions/stage_celadon_west_route16.py --source "/copia/Essentials FRLG" \
  --base "/copia/MapID" --plan "/copia/route16-pinned-plan.json" --out "/copia/route16-staging"
```

O plano contém `pinned` (SHA-256 por arquivo de entrada), `targets` (fontes 136, 137 e 138 encaminhadas para IDs Kanto posteriormente certificados como vagos) e `tilesets` (mesmas chaves e slots existentes com colisão e gráficos idênticos à fonte). O mapa de Celadon não é regravado, e nenhuma posição ou tamanho da tabela compartilhada de tilesets é alterada.

## Identidade dos HMs nesta atualização

O arquivo [compilado do projeto-base](https://github.com/HazyCrazy/Pokemon-Decades/blob/ff6091b23603b3298ad72a7584b02a51e1d01c0e/Data/items.dat) traz HM01 → Cut, HM02 → Fly, ambos HMs não consumíveis, e HM05 → Waterfall. A versão real do POCO ainda não foi lida: o delta v6 preserva a base e não documenta o conteúdo ou o hash do próprio `Data/items.dat`. Por isso, a montagem agora exige a cópia desse arquivo com hash e valida os quatro registros diretamente.

Cut exige alvo próprio, Kanto, Cascade, item HM01 cujo golpe é realmente Cut e o veredito permitido da política nativa. A entrega de Fly não exige Thunder; usar o golpe fora de combate continua dependendo de Thunder e de um Pokémon compatível. `POKEFLUTE` e `BICYCLE` são itens-chave; o patch não reutiliza o estado do Snorlax da Rota 12 (Map650, evento 1, self-switch A) nem abre o sul da Rota 16.
