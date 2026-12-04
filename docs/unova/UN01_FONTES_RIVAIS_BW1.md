# Unova UN01 — fonte dos rivais BW1

## Resultado separado por camada

- **Fonte identificada:** [manual Pokémon White](https://csassets.nintendo.com/noaext/image/private/t_KA_PDF/DS_Pokemon_White#page=5) estabelece Cheren e Bianca como os amigos que recebem o inicial junto ao protagonista; [anúncio Nintendo de B2W2](https://www.nintendo.com/en-gb/News/2012/Pokemon-Black-Version-2-Pokemon-White-Version-2-and-Pokemon-Dream-Radar-launching-October-12th-2012-647545.html) distingue o retorno dois anos mais tarde. O catálogo White e os sprites BW1 são separados de B2W2.
- **Programado:** inspeção somente leitura, com tamanhos, Git blobs e SHA-256 fixados; o log prova a verificação. Nenhum sprite, PBS, mapa, script de jogo, save ou arquivo derivado do Decades é copiado ou entregue.
- **Motor:** nenhum teste novo. Permanecem sete mapas, 12 portas do piloto e a viagem de ida e volta por Nuvema 4002, nos recibos anteriores. **Campanha White jogável:** nenhuma nova fase comprovada.

## Arquivos revistos

Fonte imutável: [árvore Decades ff6091b](https://github.com/HazyCrazy/Pokemon-Decades/tree/ff6091b23603b3298ad72a7584b02a51e1d01c0e).
Os quatro PNGs foram inspecionados visualmente como candidatos BW1; não é uma comparação bit a bit com o cartucho. As folhas principais têm quatro direções por quatro quadros de 64×64, total 256×256; os retratos frontais são 160×160. Os arquivos `_2` e variantes B2W2 não são selecionados.

| Rival | Caminhada (Graphics/Characters) | Retrato (Graphics/Trainers) | Tipo no PBS adicional |
|---|---|---|---|
| Bianca | NPC_B1W1_Bianca.png | UNOVAIAN_B1W1_BIANCA.png | UNOVAIAN_B1W1_BIANCA · Female |
| Cheren | NPC_B1W1_Cheren.png | UNOVAIAN_B1W1_CHEREN.png | UNOVAIAN_B1W1_CHEREN · Male |

As duas definições existem em `PBS/trainer_types_CTPBS.txt`, **não** em `PBS/trainer_types.txt`. Isso não prova compilação na mistura da campanha nem autoriza copiar `SkillLevel = 100`, equipes ou balanceamento do doador. O teste não carrega Game.exe, não roda Ruby do doador e não escreve arquivos.

## Aquisição direta, créditos e dependências

O [Credits.txt fixado](https://github.com/HazyCrazy/Pokemon-Decades/blob/ff6091b23603b3298ad72a7584b02a51e1d01c0e/Credits.txt) cita DiegoWT para o pacote de overworld e Barubary para rips de VS de BW, mas não vincula os dois retratos a esse crédito por arquivo. O [post do próprio DiegoWT](https://www.eeveeexpo.com/resources/370/) pede crédito no uso e proíbe redistribuir o recurso; ainda falta cotejo exato da origem dos PNGs e tratamento da licença de cada retrato. Não inferir autorização do fato de os arquivos estarem públicos. A Juniper encontrada nesta coleção está rotulada B2W2; **não** é a arte aprovada da Juniper BW1. 

**Decisão de 04/12/2026:** adquirir na fonte original, na revisão fixada e com hashes verificados, como no fluxo por fonte das outras regiões. Quando o mesmo arquivo já estiver presente na base trazida pelo usuário, conferir os bytes e referenciá-lo; não copiar um segundo pacote. GitHub, Actions e distribuição do Blue não devem anexar sprites, PBS ou pacotes do doador. A verificação em Ubuntu lê os arquivos em memória, sem instalá-los. Não é necessário obter uma autorização para uma redistribuição que não acontecerá; isso não resolve a origem por arquivo, os termos aplicáveis ao uso, a escala em jogo nem a vinculação de NPC e trainer type. A Juniper BW1 segue sem fonte local validada.

## Continuidade

Rodar o job leve já existente; o marcador termina em `SOURCE_ONLY`. Qualquer aprovação deve apontar para a execução e a revisão corretas. O prólogo UN02 pode preparar auditorias de sequência e fixtures sem depender das artes, mas não ativar atores, batalhas, regravação nem portas narrativas. O Castelo de N (4040) permanece só reserva. Janela Windows pesada só depois de coordenar a vaga; nenhum teste manual está pronto para o Gabriel nesta etapa.
