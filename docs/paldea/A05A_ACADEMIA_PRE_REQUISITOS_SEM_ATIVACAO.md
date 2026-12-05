# A05a · Referência do primeiro dia da Academia, sem ativação

A Caça ao Tesouro é o estudo independente da escola que dá espaço aos três
arcos. [The Pokémon Company](https://press.pokemon.com/pt-BR/NEW-CHARACTERS-POKEMON-AND-FEATURES-REVEALED-FOR-POKEMON-SCARLET-AND-P)
confirma a escolha de caminho; as gravações do próprio jogo em [Scarlet](https://www.youtube.com/watch?v=rkPoOZ5oYZU&t=5642s)
e [Violet](https://www.youtube.com/watch?v=aJESRqYH51U&t=3453s) e o [roteiro da primeira visita](https://marriland.com/scarlet-violet/walkthrough/the-academy/naranja-uva-academy/)
servem de referência à ordem abaixo. Nenhum diálogo, áudio, imagem ou mapa
dessas fontes foi copiado.

| Lugar | Obrigatório na referência original | O que ainda não está no jogo deste projeto |
|---|---|---|
| Pé da escadaria de Mesagoza, **antes** da escola | Penny e os dois Recrutas da Team Star; Nemona dá a Tera Orb entre as duas lutas. Isso não é a segunda luta com Nemona no Portão Sul, nem uma obrigação de usar Tera no segundo combate. | Recrutas e Penny com atores/eventos originais de dono ainda não vinculados; o índice da cidade está reservado, sem instalar essa cena. |
| Saguão e sala 1-A | Nemona recebe, Clavell fala do incidente, Jacq conduz a apresentação à turma. | Só o terreno do saguão, **8031**, e a ida/volta isolada do [A04ab](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47493210425). Sala 1-A e atores inéditos não têm mapa/pose validados. |
| Professores, cantina e retorno ao saguão | Pode visitar os dois ambientes em qualquer ordem: Nemona apresenta os Ginásios após falar com Geeta; Arven apresenta os Titãs na cantina. **Ao sair da cantina**, há a primeira ligação anônima de Cassiopeia. Os dois briefings precedem a diretoria. | Duas salas e seus retornos ainda não têm terreno/poses. A ligação não é ator de campo, não revela Penny e não disponibiliza Starfall. |
| Diretoria e dormitório | Clavell e a videoconferência da edição (Sada/Koraidon ou Turo/Miraidon); Nemona encaminha ao quarto, descanso e convocação. | Mapa de cada sala, poses, personagem do diretor e forma legítima de apresentar o professor por vídeo. Descansar não é habilitar um checkpoint global. |
| Pátio e volta para frente/escadaria | Clavell anuncia a Caça; depois conversa Nemona/Arven, **segunda** ligação com bases de Team Star e a introdução da montaria. | Pátio, volta dirigida, posições e donos sem proof. O discurso isolado não abre automaticamente oeste/leste; montaria básica não entrega avanços de Titãs. |

O seletor de salas no interior é navegação local, **não** Fly ou viagem entre
regiões. A fonte prova a saída da cantina para o saguão e o regresso do pátio
à frente da Academia, não fornece coordenadas para nosso tilemap 2D.
Faltam seis espaços separados no catálogo; nenhum MapID foi inventado
para suprir essa lacuna. **8002** continua sendo Mesagoza; **8031** continua
sendo a reserva única da Academia base. O índice Decades fixado (207 entradas,
blob `6901f5fa54bcb3ee7d4fe98d40b2912185501b30`) não contém entrada da escola
de Paldea com esses nomes. Blueberry Academy é outra região/DLC; não usar como fonte.

## Atores e dono do progresso

Na árvore autenticada do Decades `ff6091b23603b3298ad72a7584b02a51e1d01c0e`,
o arquivo de Nemona já foi comprovado na prova anterior. Existem **nomes e Git
blobs** candidatos de Geeta, Sada e Turo, mas isso não confirma a caracterização
de tela ou a pose nesta cena. Clavell, Jacq, Arven, Penny e os dois recrutas
da escadaria não estão vinculados a arte exata autorizada; não substituir por
um NPC genérico. A primeira e a segunda interferência de Cassiopeia são
ligações sem revelar identidade. Somente metadados retornaram desta inspeção.

Na base atual, `regions.json` conhece `PALDEA` como **planned**, não destino
ativo, e `BlueRegionalRespawn` não é dono de checkpoints de Paldea. Nem
título, A04ab/respawn descartável, visita física, teleporte, item de outra
região ou conclusão de Katy pode fabricar o recibo escolar. A política
de execução futura deve confirmar cena nativa e poses no mesmo save
descartável, uma vez, com proprietário Paldea verificado pelo motor,
então validar depois as voltas **8002↔8013/8014** e Fly apenas para
locais já visitados, sem contornar gates. Nenhuma API de save, bandeira
da campanha ou roteiro em jogo está incluído aqui.

## Checagem desta rodada

O workflow Linux verifica a sequência **em referência** com as duas ordens
legítimas de briefing, duas chamadas, um único recebimento lógico da Tera Orb
e nenhuma promoção de salas, ator ou lado da cidade. Ausência de etapas,
IDs inventados e atalhos falsos reprovam. Isso não é execução da escola,
não abre A05, não mexe no Windows e conserva **12/88** terrenos-fonte e
**2/20** fases aceitas.
