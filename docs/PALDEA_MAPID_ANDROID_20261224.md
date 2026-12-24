# Paldea no MapID para Android

**24 de dezembro de 2026 · JoiPlay no POCO · revisão integrada de Porto Medali**

[Progresso no portal](https://pokemondessastreparadosal.vercel.app/paldea) · [Instalação no Android](https://pokemondessastreparadosal.vercel.app/downloads#android) · [Código da revisão](../qa/mapid_lab/android_20261224/) · [Registro central dos mapas](MAPIDS_REGISTRO_CENTRAL.md)

O MapID para Android incorporou as mudanças de Paldea da instalação de testes Porto Medali. A validação física reúne sessões em diferentes revisões. O trabalho ainda exige uma travessia completa em uma partida contínua. Esta publicação documenta a integração existente, sem alterar os MapIDs nem o aceite das fases de Windows.

## O que já foi observado

| Recorte | Evidência e limite |
| --- | --- |
| Movimento | Pelo menos **55 mapas** com deslocamento registrado no Android. A contagem inclui ambientes de teste e não prova as ligações entre todos eles. |
| Liga | O registro de testes contém decisões de vitória contra Rika, Poppy, Larry, Hassel, Geeta e Nemona. Houve repetições e derrotas em sessões diferentes. |
| Team Star | Houve entregas unitárias nas bases Segin (TM062), Schedar (TM038), Navi (TM102), Ruchbah (TM079), Caph (TM167) e no final (TM169). São recompensas da história, separadas das TMs de campo. |
| Treinadores | Em testes no aparelho, Jordi e Stefan concederam ₽ 1.350 cada. A revisão R110 reuniu 234 posições de treinadores. O balanceamento cobriu 273 treinadores e cinco guardas. Essas contagens se sobrepõem. |
| Porto Marinada | A partida voltou ao mapa 8007, junto ao Centro. O registro confirmou 90 de 90 pontos da amostra de terreno e a recuperação do ponto disponível 220403. Os eventos 220122 e 219432 continuaram presentes e ainda disponíveis. |
| Persistência | Há registros de preservação de coletas anteriores, entre elas 220493 e 220486, e de recuperação de itens ainda disponíveis. Falta repetir os testes em cada ponto da tabela cumulativa. |

### Critério para contar os 55 mapas

Na sequência de registros de campo do Android, foram considerados dois registros consecutivos de posição no mesmo mapa de Paldea com deslocamento de uma casa na horizontal ou vertical. Cada mapa entra uma única vez. Um registro isolado de entrada não basta. As sessões brutas permanecem privadas.

```text
8000 8001 8002 8003 8004 8005 8006 8007 8008 8009 8010
8011 8012 8013 8014 8017 8018 8019 8020 8021 8022 8023
8024 8025 8026 8027 8028 8030 8031 8033 8034 8036 8038
8039 8040 8041 8050 8051 8052 8053 8054 8055 8056 8058
8059 8060 8061 8062 8092 8093 8101 8110 8111 8112 8116
```

O atlas mantém 164 entradas de arte e 35 fichas complementares. Um local pode ter várias representações. A contagem de arte não define o denominador do progresso jogável.

## Exploração, serviços e campanha

- Na casa do mapa 8027, a revisão ajustou 64 posições no quarto e 230 no térreo. Em outros 12 mapas, a revisão de entornos registrou 977 aberturas. A ponte da Área 3 do Norte recebeu 15 das 21 liberações previstas.
- O conjunto de 13 Centros Pokémon inclui cura e registro em Glaseado. Em Porto Marinada, a enfermeira do evento 9899 fica em (45, 19), com interação de frente em (44, 19) e a placa 905 preservada.
- Os primeiros encontros de Glaseado e Norte 3 evoluíram para 32 zonas. A V11 registrou 2.296 posições nominais de expansão, incluindo 12 de Surf. As revisões anteriores cobrem parte da mesma área.
- A V13 preservou 431 posições adicionais de grama, 179 na Área Zero e 252 em Dalizapa. A análise estática mostrou conexão em 348 delas. Restam 83 sem prova de acesso. O menu de checkpoints temporários foi retirado antes da V15.
- A integração inclui dez assistentes de ginásio e 184 arquivos de cenários de batalha no aparelho. Os recursos gráficos permanecem fora do Git.
- O código contempla os oito ginásios, os Titãs com Arven, a Team Star, a Liga e a aproximação da Área Zero. Kitakami, Academia Blueberry e as profundezas têm módulos próprios. O conjunto de testes da campanha base não certifica as expansões.

## Lote 6 e a tabela de itens de campo

A V15 contém **188 pontos distintos em 25 mapas**, com **243 unidades**. Os oito registros iniciais incluem os pilotos Dire Hit ×1 (220981) e Fresh Water ×3 (219226) e seis inclusões da V12. A extensão tem 180 linhas. A tabela passou de 130 para 188 pontos, com aumento de 58.

| Medida | Resultado |
| --- | ---: |
| Catálogo de Paldea base | 2.914 |
| Pontos da V15, incluindo os dois pilotos | 188 |
| Percentual de pontos na tabela V15 | 6,45% |
| Pontos de TM na V15 / códigos diferentes | 25 / 23 |
| Identificadores regionais de consumíveis definidos / usados | 29 / 10 |
| Pontos que usam os identificadores regionais | 12 |
| Referências históricas / em comum com a V15 | 131 / 2 |
| União das referências e da tabela | 317 |
| Pontos ainda fora dessa união | 2.597 |

Na comparação com a V14, a V15 reúne 105 candidatos, 81 pontos antes retidos e dois pilotos. Os 40 recibos físicos anteriores pertencem ao histórico. Eles não equivalem a 40 novos testes da V15. O percentual de 6,45% se limita à tabela de itens de campo.

Em Porto, a lógica anterior recusou o Rare Candy 219558 por classificação de item-chave. A checagem do cais sul encontrou uma âncora ou um limite de mapa. A abertura de terreno urbano também exige revisão. As próximas verificações devem cobrir terreno, modalidade, quantidade, persistência após reabrir e tentativa de coleta repetida, sem alterar itens-chave globais.

## Outras mudanças integradas ao Android

- O perfil do jogador libera File A a H e Auto 1 a 3. A restrição de teste a um único arquivo foi retirada.
- Em Kanto, a correção da mensagem da NPC da Rota 16 permitiu obter HM02 sem duplicar o item. No POCO, o teste de Fly pelo menu confirmou Rota 16 → Viridian City → Celadon City.
- O carregador do Cassino voltou a montar seis mapas e 13 equipes do esconderijo. O teste físico chegou ao salão. A sequência do pôster, da chave, do elevador, dos guardas, de Giovanni e da coleta única do Silph Scope passou em bancada com batalhas simuladas. Resta concluir o percurso inteiro no aparelho.
- No mesmo POCO, a etapa entre `MAPID_PLAYER_READY` e `PALDEA_FASTBOOT_FINISH` passou de 162 s a 87 s. A diferença de 75 s mede uma etapa interna em duas execuções. O tempo total de abertura varia.

## Conferência das fontes

A [árvore de fontes](../qa/mapid_lab/android_20261224/src/) preserva os caminhos relativos de 263 scripts Ruby do projeto. Inclui módulos usados em diferentes revisões, auxiliares de teste referenciados pelo carregador, o perfil, as alterações de Kanto e os módulos de Paldea. A presença de um script não indica ativação em todas as partidas. O carregador seleciona os módulos conforme a instalação e as verificações da versão.

Execute na raiz do repositório, com Python 3, para conferir os bytes e as contagens das tabelas sem iniciar o jogo.

```sh
python qa/mapid_lab/android_20261224/verify.py
```

O [manifesto SHA-256](../qa/mapid_lab/android_20261224/sha256.json) identifica cada fonte. O verificador compara os arquivos com o manifesto, verifica a unicidade de IDs e eventos, soma quantidades e confere TMs e consumíveis. Ele não executa mapas, não lê partidas e não substitui os testes no aparelho.

Esta árvore é material de desenvolvimento. Para reproduzir a revisão, use uma cópia compatível da base Android do projeto, conserve os caminhos relativos de `src/` e os arquivos do motor já validados pela base. O ícone de Fly usa uma cópia local de `Graphics/UI/VPM/menu_town_map.png` com o nome `menu_mapid_kanto_fly.png` na mesma pasta. As verificações de diretório, recursos e dados continuam necessárias. O Git não inclui o executável, o pacote do jogo, mapas binários, mídia, logs do aparelho, marcadores de instalação, saves ou backups.

O [ZIP de Android no Google Drive](https://drive.google.com/file/d/1rgW5hDdq0R3LzlHv26kHaiOACM65nMLL/view?usp=sharing) chama-se `BlueMapID-Android.zip` e tem 2.011.709.330 bytes segundo o Drive. A conferência do link e dos metadados é independente da conferência dos scripts da instalação local. A publicação não certifica equivalência byte a byte entre o ZIP e a instalação testada.
