# Paldea base — handoff da linha de programação (QA)

## O que compila nesta linha

Os 8/8 desafios de ginásio têm eventos físicos montados nos mapas aprovados, controle de derrotas e nova tentativa, vitória nativa necessária, insígnia neste registro regional e recompensa sem repetição. Isso mede **só desafios de ginásio preparados em código e compilados estaticamente**; não mede campanha completa, navegação entre municípios, BGM ou distribuição.

| Ginásio | Mapa(s) | Conteúdo programado |
|---|---|---|
| Cortondo / Katy | 8003 | Prova da azeitona e arena |
| Artazon / Brassius | 8004 | 10 Sunflora físicos, adversários em três pontos, retorno e MT020 |
| Cascarrafa / Kofu | 8006 e mercado | Leilão, registro, luta e MT022 |
| Levincia / Iono | 8005 | Três buscas, duas lutas, relatório e MT048 |
| Medali / Larry | 8009 | Receita secreta, três alunos opcionais com pistas, restaurante, arena e MT025 |
| Montenevera / Ryme | 8011 | Três duplas consecutivas, torcida limitada à batalha, palco e MT114 |
| Alfornada / Tulip | 8010 | Duas sequências de reações cronometradas adaptadas para 2D, dois treinadores e MT120 |
| Glaseado / Grusha | 8040/8041 | Descida em 90 segundos, seis bandeiras físicas, recepção de dois níveis e MT124 |

A prova Glaseado usa deslocamento normal 2D e não a física das montarias do Switch. O marcador da torcida de Ryme usa aumento em estatísticas após um nocaute, com ciclo determinístico local. A Poética de Levincia usa cinco interações físicas no cenário 2D, não a interface de streaming do Switch. Imagens dos treinadores geradas nos cenários são temporárias de QA, não a arte original licenciada. Nenhuma alteração atingiu dados globais de espécies, golpes ou encontros; correções necessárias em times individuais são referências efêmeras por identidade.

**Evidência estática dos oito**: run [49595833453](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/49595833453), conteúdo 0de4709e12d281cb62207172998d48e0880857a7. O job mostra `PALDEA_APPROVED_GLASEADO_GRUSHA_STATIC_OK 14 94`; esta execução terminou vermelha em uma etapa posterior da Liga, não por causa dos ginásios. Apenas Katy tem uma vitória anterior observada no Windows; esta rodada executou **zero** partidas nativas no Windows ou JoiPlay.

## Rota da Vitória

A máquina de estados da Liga contempla as oito insígnias reais, dez perguntas de Rika com Academia e categoria do inicial reais, respostas cruzadas de Ginásio/treinador/tipo, quatro batalhas da Elite, Geeta e a Nemona final na praça. Só essa última vitória grava `paldea.story.victory.nemona_final.v1`, consumido pela Área Zero. As três linhas continuam independentes. Os testes de regras [49595586619](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/49595586619) tiveram 4 execuções, 52 asserções e zero falhas; isso não prova atravessamento/jogabilidade. A geometria da Liga está em preflight separado nesta mesma linha: Mesagoza noroeste, mapa 8033, entrada da entrevista, arena, terraço e Nemona em 8002.

**Mesclagem 8002**: monte Starfall primeiro; a linha de Liga preserva os objetos existentes e acrescenta IDs livres. Liga reserva `Paldea: Mesagoza trail to the Pokemon League [QA]` em (12,0), posição (12,1), e `Paldea: Nemona in Mesagoza final match [QA]` em (50,51), posição (50,52). O compilador protege os seis pontos ocupados pela implementação Starfall acordada. Não troque o Map8002 inteiro pela cópia de outra linha.

## Titãs desta linha

- Klawf 8014: duas batalhas, câmara, prato e registro, conforme a prova anterior. A mudança recente da testemunha QA usa a seleção nativa de alvo no reteste futuro. Deslocamento por Dash não está habilitado.
- Deserto Asado 8034: duas batalhas com o próprio Titã da versão (Great Tusk/Iron Treads), Arven com Scovillain no segundo duelo, câmara da Erva Mística Ácida e registro da refeição. Preflight sólido em [49590094326](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/49590094326), marker `PALDEA_APPROVED_ASADO_TITAN_STATIC_OK 8034 5 220`. Física de Glide, modelo autônomo do Titã e recaptura do ex-Titã não entregues aqui. Os outros Titãs e Arven final pertencem a linha separada.

Faltam navegação regional completa, demais frentes da campanha nesta composição, dados completos de NPCs/itens selvagens fora dos cenários acima, músicas por ambiente, validação nativa e empacotamento integrado Windows/Android. Nada foi instalado nem publicado.
