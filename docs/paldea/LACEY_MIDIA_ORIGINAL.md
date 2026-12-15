# Lacey: aprovação da mídia original

O evento costeiro já chama a preparação da luta, mas não inicia batalha sem os quatro arquivos abaixo aprovados. Nenhum arquivo de mídia foi copiado. A antiga dupla de imagens `PALDEA_QA_LACEY` é desenhada pelo script de QA da abertura, não é uma referência autenticada para a luta da Liga.

| Papel | Referência | Caminho exato no jogo |
| --- | --- | --- |
| Batalha | `Battle! (BB League Elite Four)`, disco 6/faixa 11 | `Audio/BGM/MapID_SV_BB_Elite_Four_Battle.ogg` |
| Vitória | `Victory! (BB League Elite Four)`, disco 6/faixa 12 | `Audio/BGM/MapID_SV_BB_Elite_Four_Victory.ogg` |
| Treinadora | Retrato de batalha da Lacey/Taro, aprovado para RPG Maker | `Graphics/Trainers/PALDEA_QA_BB_LACEY_ELITE.png` |
| Treinadora no mapa | Sprite autêntico da Lacey/Taro, em grade 4×4 | `Graphics/Characters/trainer_PALDEA_QA_BB_LACEY_ELITE.png` |

[Catálogo oficial do álbum de Scarlet/Violet + DLC](https://www.pokemoncenter-online.com/4560423196699.html) · [Personagem no site oficial](https://www.pokemon.co.jp/ex/sv_dlc/ja/character/230622_02/) · [Identificação das faixas no encarte transcrito](https://bulbapedia.bulbagarden.net/wiki/Pok%C3%A9mon_Scarlet_-_Violet_%2B_The_Hidden_Treasure_of_Area_Zero_Super_Music_Collection#Disc_6).

## Inventário registrado

- A revisão Decades `ff6091b23603b3298ad72a7584b02a51e1d01c0e` contém `Pokemon SV BBA Elite Four Battle.ogg`, blob `a11ea62becef6dd3563cac268fbcada50dec4b16`. Os bytes são Vorbis 44.1 kHz e duram 299,739 s; não incluem metadados autenticando a origem, e o disco oficial indica 2:54 para a faixa. Pode ser uma versão em repetição, mas não é evidência suficiente para aprovar. SHA-256 exato no contrato.
- Nem a pasta BGM, nem os 809 retratos e 1.259 sprites de personagem do doador têm a vitória da Liga ou um par Lacey/Taro identificável. As listas musicais do projeto e seu diretório de mídia não identificam um par original da Liga Blueberry. Não use as faixas da Elite de outras regiões.
- As quatro entradas continuam sem pin aprovado. O validador não busca arquivos, não copia arquivos, não instala e não testa áudio pelo motor.

## Validação

```sh
python qa/paldea_campaign/validate_lacey_media.py --root /copia/qa --contract docs/paldea/lacey-media-contract.json --report /destino/novo/lacey-audit.json
```

Só uma revisão explicitamente aprovada do contrato, com a origem e os dois hashes de cada arquivo canônico, pode gerar a constante Ruby usando `--emit-ruby`. O validador rejeita arquivos alternativos pelo mesmo nome-base, links simbólicos, bytes divergentes, mídia vazia ou inválida e a apropriação do arquivo de outro papel. Aprovação estática não comprova que o jogo tocou a música.
