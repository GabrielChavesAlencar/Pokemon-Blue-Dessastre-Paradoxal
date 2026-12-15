# Celadon: música original no MapID Android v6 (QA isolado)

A compilação usa `android/poco-kanto-v6-20261215` no commit `dd189222d8495457a0a7b667a89eac5fcce8792e` e o inventário MapInfo do arquivo Android anterior. O v6 já usava uma faixa OGG para várias áreas de Kanto, mas não para Celadon ou para o ginásio. A tabela antiga já indicava os temas corretos para a cidade e o ginásio; a presença dos respectivos MP3 no aparelho não foi comprovada. Isso não é diagnóstico de um defeito global no JoiPlay.

| Ambientes identificados | MapIDs | Música autêntica |
| --- | --- | --- |
| Cidade, casa, mansão, restaurante, hotel | 372, 74, 75, 598, 599 | Celadon City |
| Centro Pokémon, cinco pisos da loja, terraço e elevador | 373–380 | Pokémon Center |
| Ginásio da Erika | 381 | Pokémon Gym |

A fonte descompilada de FireRed é fixada por commit e blob em `frlg_evidence.json`. O tema do Centro Pokémon também é o original da loja, inclusive no terraço e elevador. O índice Android conserva os sete mapas da loja com nome de prévia; a música não cria portas, não ativa transições e não muda o estado desses locais.

O inventário não contém um Game Corner, sala de prêmios ou esconderijo da Equipe Rocket em Celadon. Os temas originais dessas áreas ficaram registrados para quando houver mapas reais verificados; nenhum mapa de outra região foi reaproveitado. A mansão de um mapa é a representação atual dos condomínios originais.

A integração adiciona somente um módulo de overworld, o bloco opcional de carregamento no boot e as faixas OGG originais 25 e 40, transcodificadas a partir do catálogo existente no projeto. Reusa a faixa 21 já presente no v6. Não altera mapas, o manifesto original, música de batalha, outros mapas, saves, ou preferências explícitas de música/silêncio. Para reunir com a correção da Rota 16, preserve ambos os blocos do boot; não sobreponha cegamente os dois arquivos.

A build e os testes são de fonte, formato de áudio e resolução de eventos na cópia descartável. Nenhum teste físico, instalação ou lançamento faz parte desta tarefa.

## Erika: batalha, separada do tema ambiente

A [definição de Erika](https://github.com/pret/pokefirered/blob/ce6406d8c2eaf46d543c8a2606de0c3cb1951982/src/data/trainers.h#L4165-L4173) usa a classe de líder. O [seletor de batalha](https://github.com/pret/pokefirered/blob/ce6406d8c2eaf46d543c8a2606de0c3cb1951982/src/pokemon.c#L5864-L5867) usa `MUS_VS_GYM_LEADER`, faixa 27 no catálogo; a rotina de vitória original tem `MUS_VICTORY_GYM_LEADER`, faixa 28. A música de ambiente do ginásio continua sendo a faixa 25.

O segundo bloco de integração corrige só o evento real de Erika (Map381, tipo `BLUE_KANTO_LEADER_ERIKA`, nome Erika, evento estável `KANTO_124_001`, versão 0). Verifica também o treinador ou tipo no callback do motor e reusa, sem copiar, a faixa 27 autenticada pela própria versão v6. Outros treinadores, encontros, preferências de silêncio e o callback de vitória são intocados. O escopo se desfaz mesmo se a luta falhar e não modifica insígnias, prêmios, estado ou saves.
