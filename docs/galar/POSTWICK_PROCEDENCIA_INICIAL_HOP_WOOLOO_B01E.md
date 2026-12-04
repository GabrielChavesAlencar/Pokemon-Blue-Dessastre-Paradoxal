# Galar B01e | procedência do inicial, primeiro rival e Wooloo

Auditoria do [Decades no commit exato do laboratório](https://github.com/HazyCrazy/Pokemon-Decades/tree/ff6091b23603b3298ad72a7584b02a51e1d01c0e). O [manifesto do elenco](../../qa/mapid_lab/galar_b01e_postwick_cast_source.json) fixa os caminhos e os blobs Git existentes. Nenhuma imagem foi importada ou copiada e nenhum evento, script de batalha, concessão ou sala foi acrescentado.

| Papel | Fonte fixada | Limite |
|---|---|---|
| Leon | Sprite de mapa NPC_SWSH_Leon.png, retrato GALARIAN_SWSH_LEON.png e tipo GALARIAN_SWSH_LEON em PBS/trainer_types_CTPBS.txt. | As entradas de Leon em trainers_battle_mode.txt são de modos 1×1/2×2/3×3, não provas de campanha ou substitutos para Hop. |
| Inicial e Wooloo | Grookey (GRASS), Scorbunny (FIRE), Sobble (WATER) e Wooloo (NORMAL): espécie, frente, costas, ícone e folha de seguidor. Também há sprite de mapa da mãe de Galar. | Os sprites não provam gatilhos. A folha de Wooloo pode ser usada para planejar a cena, mas a posição, a animação do portão e a sequência não existem nesta prova. |
| Hop | As árvores completas de Graphics/Characters e Graphics/Trainers não mostram arte identificada de Hop; bike_hop e Bellhop são falsos positivos. O tipo e o primeiro encontro de Hop não foram encontrados nos PBS de treinadores sondados. | Não usar Leon, Bede, Marnie ou treinador genérico como substituto. Faltam sprite de mapa, retrato e tipo/registro próprio para o rival; não inferir autorização de importação de material externo. |

A [fonte oficial dos iniciais](https://swordshield.pokemon.com/en-us/pokemon-galar-region/first-partner-pokemon/) confirma trio e tipos. A [gravação direta Sword](https://www.youtube.com/watch?v=PIgeoqMN30U) e o [registro escrito de Postwick](https://marriland.com/sword-shield/walkthrough/grass-badge/postwick/) situam a oferta e o duelo **ao ar livre, no terreno da casa de Hop**, depois de encontrar Leon em Wedgehurst e voltar. A [ficha do primeiro duelo](https://www.serebii.net/swordshield/hop.shtml) distingue os três casos: Hop abre com Wooloo Lv3 (Tackle) e leva o inicial fraco contra o do jogador, Lv5: Sobble (Pound/Growl) contra Grookey; Grookey (Scratch/Growl) contra Scorbunny; Scorbunny (Tackle/Growl) contra Sobble.

Os quatro movimentos exigidos existem no PBS fixado. **Não confiar no conjunto automático de nível de Decades**: Scorbunny tem Pyro Ball e Sobble tem Hydro Pump na lista de Lv1 do PBS auditado. O futuro primeiro time precisa declarar seus próprios movimentos e não herdar um time de outro modo; confirmar também os dados da pilha compilada antes de habilitar o duelo.

## Decisão

É fiel **preparar como candidata** a oferta de Leon no pátio externo de Postwick 7000, âncora autoral (27,19), sem inventar o interior de Hop. Gatilhos necessários: ida a Wedgehurst, encontro de Leon e retorno físico; recusa ou recarga antes da escolha não deve conceder nada, e a confirmação só pode conceder uma vez. A oferta não serve como comprovante de duelo nem libera a floresta. O diálogo interno anterior existe no original e não foi representado; um interior exigiria identidade autorizada e geometria revisada próprias.

**Não ativar a sequência agora.** Ainda falta provar o encontro/retorno de Leon em Wedgehurst e autenticar o elenco de Hop (sprite, retrato e tipo/registro próprio). Wooloo já tem arte correspondente, mas a quebra do portão precisa do resultado real do primeiro duelo. Nada foi ativado para esconder essas dependências. Nenhum novo mapa, ID, execução do motor, save ou publicação.
