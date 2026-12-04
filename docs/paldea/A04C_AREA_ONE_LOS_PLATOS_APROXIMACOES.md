# A04c: seis aproximações fechadas entre Área Sul 1 e Los Platos

O [percurso no jogo lançado](https://bulbapedia.bulbagarden.net/wiki/Walkthrough:Pok%C3%A9mon_Scarlet_and_Violet/Part_2#Road_to_Mesagoza)
distingue a chegada pela Área Sul 1, a saída oeste e a saída norte de
Los Platos. As estradas oeste e norte só se unem adiante, no Centro
diante do portão sul de Mesagoza. Os candidatos abaixo mantêm essa
distinção. Coordenadas são do desenho autoral 2D, não da versão 3D.

| Par candidato | Área Sul 1 8012 (aproximação → cap) | Los Platos 8001 (aproximação → cap) |
| --- | --- | --- |
| Chegada sul | setor inferior (28,30) → (28,29) | (15,28) → (15,29) |
| Estrada oeste | setor superior (16,27) → (16,28) | (1,15) → (0,15) |
| Estrada norte | setor superior (36,27) → (36,28) | (21,1) → (21,0) |

O [manifesto](../../qa/mapid_lab/paldea_area_one_los_platos_closed_handoff.json)
fixa identidade, revisão e hash dos dois terrenos. A auditoria só
produz um recibo em memória: confirma propriedade e distinção das
6 pontas, a aproximação do lado correto, colisão real da paleta de
Kanto, nenhum atalho no setor de baixo e nenhum destino direto
para Poco Path/Mesagoza/Inlet Grotto. Verifica também que os 221
registros do índice fonte ficam intactos e que os dois mapas
continuam com zero eventos ou encontros. Nenhum arquivo RXDATA,
PBS, link, sprite ou save é alterado pela auditoria.

A Área Sul 1 e Los Platos ainda precisam ser carregados no mesmo
exemplar descartável para a caminhada **até** cada uma das seis
barreiras, com retorno. Este lote não autoriza abrir caps, publicar
ou lançar um workflow Windows. Só após essa prova nativa pode ser
avaliado um overlay de ligação e ida/volta real. A04 não está concluída.
