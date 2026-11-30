# KA12 · Achados nos desvios da Caverna Cintilante

O [guia oficial de Pokémon X/Y](https://www.scribd.com/document/909011445/Pokemon-X-Pokemon-Y-the-Official-Kalos-Region-GuideThe-Official-Pokemon-Strategy-Guide-HQ), pp. 161–162, coloca a Hard Stone e a TM65 Shadow Claw nos desvios da primeira galeria. O Blue aproveita dois desvios já desenhados, com coordenadas autorais; não copia o traçado do guia.

| Achado | Evento local (não é MapID) | Desvio autoral | Requisito do cadastro nativo |
|---|---:|---|---|
| Hard Stone | 810 | nicho oeste, (6,6) | `:HARDSTONE` exato, equipável e não é máquina |
| TM65 Shadow Claw | 811 | nicho sudeste, (25,18) | `:TM65` exata, TM reutilizável (não TR), vinculada a `:SHADOWCLAW` existente |

O código confirma o contato físico no evento já endereçado pela galeria antes da retirada e só registra o achado quando a rotina nativa aceita a entrega e uma unidade aparece na mesma bolsa, no mesmo save. Bolsa cheia, cadastro ausente ou máquina incompatível não consomem o achado. Se a TM já está na bolsa, não duplica. As passagens e os bloqueios da Equipe Flare continuam intactos; não há itens largados no trajeto obrigatório.

Referências técnicas pinadas: [Hard Stone](https://github.com/Maruno17/pokemon-essentials/blob/ea7b5d56d2436591160983c4e641a2ceee2d875a/PBS/items.txt#L1674-L1681), [classificação nativa de TM/TR](https://github.com/Maruno17/pokemon-essentials/blob/ea7b5d56d2436591160983c4e641a2ceee2d875a/Data/Scripts/010_Data/002_PBS%20data/006_Item.rb#L171-L197) e [TM65 upstream](https://github.com/Maruno17/pokemon-essentials/blob/ea7b5d56d2436591160983c4e641a2ceee2d875a/PBS/items.txt#L4742-L4750), que aparece como TR em v21.1. A TM fica indisponível no cadastro da referência e só se habilita quando a configuração instalada do Blue provar que é a TM correta. Não há substituição por TR, edição de PBS ou inferência sobre o cadastro final do Blue.
