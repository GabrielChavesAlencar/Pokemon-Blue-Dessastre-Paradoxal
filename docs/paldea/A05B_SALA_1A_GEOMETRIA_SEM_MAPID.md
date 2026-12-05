# A05b · Sala 1-A isolada, sem MapID

Esta adaptação original desenha uma **sala de aula**, separada do laboratório
de Biologia e do saguão 8031. A [primeira apresentação em Violet](https://www.youtube.com/watch?v=dLwBy9JLR0c&t=5106s),
a [captura de aula em Scarlet](https://www.youtube.com/watch?v=Sm3OLNN1GGA&t=11s)
e o [registro visual da recepção na sala](https://www.thonky.com/pokemon-scarlet-violet/the-academy)
mostram o quadro ao fundo da posição do professor, a mesa de ensino, as fileiras
de alunos e o espaço de circulação. A tela da [Nintendo](https://www.nintendo.com/au/games/nintendo-switch/pokemon-scarlet/)
também documenta Jacq como professor de Biologia. Não se converte escala/câmera
do jogo 3D em coordenadas oficiais; quadro/frente é a orientação local da
composição 2D. A adaptação não copia telas, mobília em imagem ou mapas de terceiros.

A forma 23×18 usa os tiles do mesmo recibo passáveis/sólidos do recibo autenticado
de Kanto em [A04x](A04X_SAGUAO_ACADEMIA_SEM_EVENTOS.md) (paleta interna Museu,
slot fonte 18). Uma mesa para o professor, 9 mesas de trabalho em 3 fileiras,
7 marcos de caminhada e 268 células acessíveis em ida/volta. A segunda fileira
é um marco visual, não um evento de sentar. Não foi integrada arte de Jacq;
a porta, o ponto de entrada, a volta e o seletor original de salas não foram
deduzidos da câmera. Todo o perímetro continua sólido, inclusive o fundo.

A CI compõe e desserializa um RPG::Map somente em memória, reproduz os bits
do recibo de paleta da A04x (não efetua nova extração no runner), e rejeita
abertura do perímetro, mesa atravessável, piso desconectado, vínculo de sala
e qualquer ID. As coordenadas do ensaio não são poses de chegada. Continuam
faltando reserva auditada, referências para a volta física, ativo exato de Jacq
e execução da cena nativa. Não há mapa numerado, `MapInfos`, evento, transferência,
save, missão, instalação ou Windows. Contagens permanecem **12/88** terrenos
candidatos numerados e **2/20** fases aceitas.
