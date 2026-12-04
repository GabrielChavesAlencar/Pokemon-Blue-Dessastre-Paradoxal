# Alola · plano de execução por workflows

Escopo: converter o roteiro AL00–AL09 para lotes pequenos em GitHub Actions. Referência de campanha: **Ultra Sun/Ultra Moon (USUM)**. Usar o [inventário AD02](../ALOLA_AD02_INVENTARIO_E_PROGRESSAO.md), o [atlas AD05](../ALOLA_AD05_ATLAS_VISUAL_E_TILES_KANTO.md) e o [roteiro AL00–AL09](../ALOLA_ROADMAP_CODEX_100_JOGAVEL_WINDOWS_ANDROID.md). Capturas e guias são referências; não importar seus pixels, eventos, áudio, scripts nem mapas. Nenhum doador identificado em [AD01](../ALOLA_AD01_FONTES_E_DIREITOS.md) está aprovado para importação. Desenhar terreno original em RPG Maker XP/Essentials com tiles/autotiles de Kanto que já existem no Blue; confirmar folha, colisão, prioridade e terreno antes de montar. Casa sem função continua fachada, sem ID.

## Estado e limites

- Canal: ramo experimental de Alola com MapID, Windows hospedado quando houver um único slot pesado; nunca abrir Codex, o PC do jogador, mudar Android, o instalador principal ou publicar a partir deste plano.
- Base de laboratório: bloco **6000–6999**; inventário inicial **94 referências 6000–6093**, não 94 compromissos de criar um mapa. Para cada inclusão, conferir registro central da revisão alvo, candidatos, PRs concorrentes, índice, disco e recibo. Ocupação compartilhada só com evidência de índice + arquivo e registrada no mesmo PR de integração; a referência regional sozinha não libera o número.
- Âncora inicial: Iki Town (C01, **6000**), ramo Alola, prova nativa [AP02b](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47247903207). Confirmou 66 passos de ida e volta pela escada e pelo palco e quatro barreiras com as duas saídas fechadas; nada publicado. Rota 1 (**6010**) e Mahalo Trail (**6028**) são as próximas candidatas. Não há vínculo por NPC, eventos de história ou save de jogador nessa prova.
- Denominadores: acompanhar **0–10 lotes AL aceitos** (somente quando todos os controles daquele lote passam), **mapas com terreno autoral**, **mapas montados**, **mapas caminhados no motor** e **vínculos testados**, por lote. Relatar as cinco contagens separadamente e a revisão. Um mapa não é jogável só por existir no índice ou carregar, e uma cena não equivale a completar a ilha. Não calcular percentual de mapas até fechar a lista de mapas necessários e justificar as referências que ficarão externas/fachadas. Linha de base do plano: 1 terreno autoral, 1 mapa montado/testado em isolamento, 0 vínculos, 0/10 lotes completos (AL00 ainda requer prova no índice final).

## Ordem, recortes e critérios

| Lote | Âncoras e trabalho em rodadas pequenas | Aceite do lote |
|---|---|---|
| AL00 / AP01–AP02 | Reserva e titularidade; revisão de fontes e restrições; fonte Kanto fixada; teste de ocupação e preservação das outras regiões. Iki (6000) como padrão de terreno, testes e saídas seladas. | Reproduzir montagem no índice alvo, controles negativos de colisão, versão do tileset e igualdade dos índices/arquivos das outras regiões. |
| AL01a / AP03–AP05 | Rota 1: desenhar primeiro o trecho principal da subida e a escada a Iki; complementar casa do jogador, arredores e mirante/escola com identidades já reservadas quando necessários. Mahalo: trilha, ponte e Ruins of Conflict. Montar terreno individual primeiro; depois juntar Rota 1 ↔ Iki ↔ Mahalo, com ida/volta vindas do mapa vizinho e sem saídas falsas. | Motor carrega cada mapa e caminha pelo corredor; os selos ficam fechados antes de cada conexão real; nenhum interior gratuito, teleporte para substituto ou salto de parte da rota. |
| AL01b / D01–D03 | USUM: evento de Yungoos/inicial em Rota 1, Hau antes de Iki, cena de Lillie/Nebby e 1 Spearow na ponte, retorno/itens de Kukui; festival posterior e Z-Power Ring uma vez. Laboratório/escola, Hau’oli, Rota 2, Verdant Cavern/Ilima, Rota 3/Melemele Meadow, Grande Prova Hala em Iki e Tauros. | Começar do zero e repetir com save descartável; todas as escolhas de inicial, batalhas, itens uma vez e rota de ida/volta; não trocar posição da escolha pela versão SM. Só habilitar a viagem para Akala depois de Hala. |
| AL02 | Travessia para Heahea, Paniola, rotas 4–6, rancho, Brooklet Hill/Lana, Lapras. | Viagem/retorno reais e bloqueio antes da prova; primeira prática e obstáculos de água só após a capacidade concedida. |
| AL03 | Royal Avenue, rotas 7–9, Wela/Kiawe, Lush Jungle/Mallow, Konikoni/Olivia; primeira visita a Aether. | Confirmar a ordem das provas e voltas; desbloquear Ula’ula apenas após o marco; visita a Aether não marca o capítulo posterior. |
| AL04 | Malie, rotas 10–14, Hokulani/Sophocles, Tapu Village e Thrifty Megamart abandonado/Acerola; Mudsdale. | Visitas de antes/depois e controles dos obstáculos; travessias posteriores seguem fechadas. |
| AL05 | Rotas 15–17, Sharpedo, Po Town, Nanu, capítulo principal de Aether. | Conferir o caminho de ida e volta e ativação única; não repetir a primeira visita. |
| AL06 | Seafolk, Ancient/Vast Poni, Machamp, altar, Ultra Megalopolis/Necrozma. | Percurso nativo do clímax nas variantes USUM implementadas, volta segura e bloqueios antes do marco; não transplanta roteiro SM. |
| AL07 | Mina e desafios locais, última Grande Prova de Hapu, Mount Lanakila, Elite Four e primeiro desafio de título com Hau. | Todas as batalhas corretas, transição de Liga e registro do primeiro título; não tratar Hau como campeão prévio ou trocar pela estreia de Kukui de SM. |
| AL08 | Defesas de título, Rainbow Rocket, Ultra Beasts, Tapu, áreas de Poni e Battle Tree. | Pós-jogo só com recibo de Liga; cada acesso, retorno, prêmio e variante previstos, sem reativar o clímax. |
| AL09 | Censo final dos mapas necessários, acessos, serviços, variantes e preservação de saves, da campanha e das outras regiões. | Matriz completa e teste de atualização/rollback sem publicar. Publicação só em rodada autorizada; Android posterior/manual separado. |

Os três recortes AL01a/AL01b/AP são subtarefas de **um** lote AL01. Itens opcionais podem ficar claramente marcados e em fila sem abrir o próximo gate canônico.

## Regra de operação de cada rodada

1. Anotar fonte visual por trecho (edição, capítulo/minuto, incertezas), papel dos tiles Kanto, mapa/IDs e entradas/saídas; quando a fonte não prova o trajeto, a porta fica fechada. Checar índice, arquivos (inclusive colisões de nome/case), PBS, warps, conexões e donos. Nunca renumerar outra região para liberar um destino.
2. Implementar em ramo isolado; gerar a geometria e fazer revisão estática com CI Linux pequena. Auditar matriz dimensional/RXDATA, arquivo/índice, máscara de passagem, vizinhança, degraus, becos sem saída, posse e não sobrescrita. Gerar apenas comprovante, nunca distribuir o pacote de terceiros.
3. Com o slot disponível, montar em diretório descartável, usando fontes fixadas; testar no Game.exe Windows, com perfil isolado, coordenadas naturais de chegada/saída, movimentos reais de ida e volta e negativas antes/depois. Onde houver evento: conferir acionamento, save sintético, reabertura e idempotência. Sem saves reais. Acompanhar o workflow em execução no intervalo combinado; nenhuma checagem repetida quando não houver execução.
4. Falhou: separar download/setup de erro do mapa/evento; verificar log, preservar o último commit verde, corrigir em commit pequeno e rodar só o workflow atingido. Não abrir o lote seguinte com gate pendente. Se for fonte/ambiente indispensável e não houver equivalente verificado, informar o bloqueio e avançar apenas trabalho independente (geometria/documentação sem integração).
5. Rollback: artefatos de QA descartáveis sem mexer na base. Se um lote integrado falhar, reverter o commit do próprio lote e restaurar o recibo/índice do verde; não apagar reservas nem reatribuir aliases. Verificar igualdade dos arquivos antigos, reabrir save sintético da versão anterior e documentar o impacto. Não marcar pronto nem publicar enquanto o teste estiver vermelho.
6. Passou: registrar revisão, run, escopo, totais e pendência; indicar o avanço palpável aqui. Só o controlador comum autoriza o próximo Windows pesado, para não concorrer com outras regiões.

## Referências de campanha

- [Guia oficial USUM](https://www.pokemon.com/uk/pokemon-video-games/pokemon-ultra-sun-and-pokemon-ultra-moon/); [índice do guia por trechos](https://bulbapedia.bulbagarden.net/wiki/Walkthrough:Pok%C3%A9mon_Ultra_Sun_and_Ultra_Moon).
- [Part 1: subida, Iki e Mahalo](https://bulbapedia.bulbagarden.net/wiki/Walkthrough:Pok%C3%A9mon_Ultra_Sun_and_Ultra_Moon/Part_1); [Part 2: Rota 1 ampliada e festival](https://bulbapedia.bulbagarden.net/wiki/Walkthrough:Pok%C3%A9mon_Ultra_Sun_and_Ultra_Moon/Part_2). O atlas AD05 é a fila de vistas base para as demais ilhas; conferir a edição específica nos pontos ambíguos.

## Dependências opcionais novas

- [AL07/AL08: par Solgaleo e Lunala na versão unificada](ALOLA_SOLGALEO_LUNALA_VERSAO_UNIFICADA.md): escolha inicial opcional na campanha e espécie complementar no mesmo ponto da Plank Bridge só após captura inicial e primeiro título de Alola. Planejamento; não altera Necrozma, não reserva ID e não avança a métrica dos lotes.

### Evidências nativas independentes do AL01

- [AP06g, Rota 1 ↔ Iki](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47326496282): ida e volta descartáveis após vitória e derrota reais contra o primeiro Hau (Rowlet, Popplio Lv. 5), sem saves ou mudança no mundo instalado.
- [AP04b, trilha de Mahalo 6028](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47328520721): 98 passos, 4 recusas físicas, duas escadas, ambas as extremidades fechadas e sem conexão com Iki. Com AP02b e AP03b, são **3 terrenos testados em isolamento**, e só **1 ligação testada em memória**. Plank Bridge, 6029, prólogo e ligações da campanha continuam fora dessa contagem; AL01 não concluído.

- [Plank Bridge: prova de identidade e proposta futura](ALOLA_PLANK_BRIDGE_PROVENIENCIA.md): dados USUM separam a ponte da trilha e das ruínas; só uma candidatura inicial sem número. Não abre saída nem altera AL01/AL07.
