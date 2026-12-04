# A04i: procedência da Nemona e posições autorais no portão

A fonte do instalador já contém a personagem certa. A revisão fixa
[`ff6091b2` de Decades](https://github.com/HazyCrazy/Pokemon-Decades/tree/ff6091b23603b3298ad72a7584b02a51e1d01c0e)
fornece, sem baixar outro pacote:

| Função | Arquivo da fonte | Formato autenticado |
| --- | --- | --- |
| Sprite no mapa | [`NPC_SV_Nemona.png`](https://github.com/HazyCrazy/Pokemon-Decades/blob/ff6091b23603b3298ad72a7584b02a51e1d01c0e/Graphics/Characters/NPC_SV_Nemona.png) | PNG RGBA 256×256, grade 4×4, frames 64×64 |
| Retrato de batalha | [`PALDEAN_SV_NEMONA.png`](https://github.com/HazyCrazy/Pokemon-Decades/blob/ff6091b23603b3298ad72a7584b02a51e1d01c0e/Graphics/Trainers/PALDEAN_SV_NEMONA.png) | PNG RGBA 160×160 |
| Tipo correspondente | [`trainer_types_CTPBS.txt`](https://github.com/HazyCrazy/Pokemon-Decades/blob/ff6091b23603b3298ad72a7584b02a51e1d01c0e/PBS/trainer_types_CTPBS.txt#L2264) | Entrada única `PALDEAN_SV_NEMONA` |

O [registro de procedência](../../qa/mapid_lab/paldea_a04i_nemona_provenance.json)
fixa Git blob e SHA-256 dos quatro objetos, incluindo o [créditos
gerais de Decades](https://github.com/HazyCrazy/Pokemon-Decades/blob/ff6091b23603b3298ad72a7584b02a51e1d01c0e/Credits.txt).
Essa verificação não atribui um autor específico sem evidência, não
infere licença para redistribuir e não guarda bytes de sprites no
ramo. O tipo de origem descreve a patente geral da personagem; não
substitui a equipe original da [segunda luta](A04H_NEMONA_SEGUNDA_LUTA_FONTE.md)
nem prova que a preparação da edição atual já compilou o tipo.

Em Área Sul 1 o recorte autoral propõe jogador em (28,2), acima da
rota de chegada da Nemona (28,5) → (28,4) → (28,3), ambos virados um
para o outro ao fim. As máscaras Kanto conferiram as duas passadas
e o piso no mesmo setor alto. O piso de aproximação do portão (28,1)
e o cap (28,0) são separados da posição de cena, e o cap segue
fechado. Estas são **posições autorais 2D**, não coordenadas do
Scarlet/Violet. O ensaio ainda depende de cena nativa, do tipo
resolvido na compilação, das duas conclusões de batalha e de revisita
sem repetição. Nenhum ator, trigger, save ou transferência foi ativado.
