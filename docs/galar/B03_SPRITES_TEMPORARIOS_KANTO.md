# Galar B03 · visual de caminhada temporário para Bede e Milo

A pesquisa separou arte de batalha das folhas de caminhada. O [criador Brumirage](https://www.smogon.com/forums/threads/brumi-workshop-commission-open-returning-to-temporary-layoff.3660693/) disponibiliza um Bede frontal livre para uso na seção Sword/Shield. A [biblioteca Showdown](https://play.pokemonshowdown.com/sprites/trainers/) lista Bede e Milo frontais de Kyledove com crédito e sem edição sem permissão. Isso não fornece as 16 poses de campo. A [folha RPGM de Milo](https://www.pokengine.org/trainers/01o9if40/Milo?collection=10wrt2fg) não é usada devido à [política de uso do Pokéngine](https://www.pokengine.org/legal/public-use-policy). O [projeto Sword and Shield Ultimate Plus](https://github.com/Ddaretrogamer/Sword-and-Shield-Ultimate-Plus/blob/main/README.md) publica um patch GBA, não uma folha XP licenciada independentemente. Não foi encontrada uma folha 4×4 reutilizável para nenhum dos dois nesta busca.

Por isso, nestes [requisitos de cena de Galar](B03_REQUISITOS_DE_CENA.md), a validação usa **só substitutos visuais temporários de Kanto**:

| Rótulo de Galar conservado | Contexto QA | Alias de caminhada já existente (temporário) |
|---|---|---|
| Bede | primeira mina 7026, confronto de Bede | `trainer_PSYCHIC_M`, silhueta jovem com motivo psíquico |
| Milo | Rota 4 7014, cena com Wooloo | `trainer_POKEMONRANGER_M`, roupa verde de trilha |

São PNGs transparentes originais **128 × 192**, 16 poses de **32 × 48**, iguais byte a byte no arquivo de referência Kanto e na [base Decades fixada](https://github.com/HazyCrazy/Pokemon-Decades/tree/ff6091b23603b3298ad72a7584b02a51e1d01c0e/Graphics/Characters). Os hashes e os nomes do arquivo estão no manifesto; não houve recoloração, adaptação, inclusão de arquivos ou pacote de assets. O teste baixa apenas os dois arquivos existentes para uma pasta descartável e confere os hashes; não publica nenhum sprite.

O resolvedor de QA só devolve o nome visual nessa combinação de ator, mapa e cena; não cria trainer type, identidade, diálogo, item, batalha, evento, abertura, mecanismo de save ou alias de combate. Milo não vira Ranger e Bede não vira Psychic; apenas o desenho de campo é substituído nesta prova. Nenhum dos dois foi montado no jogo, e a Rota 4 e a mina continuam seladas. Hop fica em prova separada.
