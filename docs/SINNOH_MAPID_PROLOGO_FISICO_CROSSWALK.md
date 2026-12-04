# Sinnoh MapID | início físico e terreno do primeiro inicial

O novo jogo deve começar no cenário e chegar fisicamente ao primeiro Pokémon. Escolher Sinnoh no título não deve entregar inicial, movimentar o jogador para Lago Verity nem reativar a abertura de um visitante/save antigo. Esta entrega amarra as fontes, não declara a cena ou aprovação já instalada.

| MapID Lab | Papel | Geometria preparada |
|---|---|---|
| 3000 | Quarto do jogador (referência 452) | SR04: 12×10 autoral, slot 25 da paleta de interiores |
| 3001 | Casa do jogador, 1F (453) | SR04: 16×12 autoral, slot 25 original |
| 3002 | Twinleaf (454) | SR03: Map194 do arquivo fixado, 36×36 |
| 3004 | Rota 201 (456) | SR03: Map193 do mesmo arquivo, 64×30 |
| 3005 | Lago Verity (457) | SR03: Map196, 62×50 |
| 3009 | Margem do Lago (461) | SR03: Map195, 26×22, necessário ao caminho fonte |
| 3003 | Casa de Barry (455) | SR04: 14×12 autoral; a introdução, não a batalha, é dependência do roteiro S13 |

Os IDs acima são **propriedade/reserva da composição MapID**, não remapeamentos de saves. A J11C tem uma linhagem independente: nove modelos autorais com passabilidade estimada, posições/sprites sem comprovação e nenhum evento compilado. Não usar as geometrias J11C para as coordenadas do builder privado de SR03/SR04.

## Primeira composição segura

O [crosswalk](../qa/mapid_lab/sinnoh_physical_prologue_crosswalk.json) aceita só a reserva exata dos sete papéis e cruza CH06, S13, [S14](SINNOH_S14_TRES_INICIAIS_EVENTOS_FISICOS_ACEITE.md) e [G12](SINNOH_G12_HANDOFF_FINAL_B10_B11_44_CASOS.md). A fonte é o [builder privado já existente](../scripts/regions/sinnoh_private_visual.py): candidata escada do quarto (10,8), 1F (13,3), porta 1F (8,11), entrada Twinleaf (13,22), atores e posições próximas das bolas (44–46,38) em 3005. São **candidatas**, não aprovações, e não vêm de um mapa procedural alternativo. A Rota 201 deve levar à **margem 3009**, não disparar o antigo atalho simbólico direto para o Lago. O builder documenta duas vias de entrada/retorno 3009↔3005, condicionadas na ida e sempre livres na saída. Não copiar scripts do mapa original.

O verificador de terreno puro pode receber bytes scratch do SR04 já comprovados via manifesto e checar classe, dimensão, índice, paleta, ausência de eventos pré-existentes e conectividade conservadora. Não abre instalação do usuário, não monta sprites, não cria tiles/warps e não altera o cadastro. A CI desta etapa testa apenas a auditoria de fontes e fixtures negativos; ela **não executa este probe sobre a instalação nem o Game.exe**.

## Gate para uma próxima rodada

1. Reexecutar a inspeção dos bytes **pré-eventos** SR04 em scratch conhecido e revisar vias com passabilidade real/ação; comprovar também sprite/folha e os IDs físicos. O recebimento único requer ação de uma das três bolas só depois da cena especificada com Rowan; S14 não prova que isso já foi montado.
2. Qualquer nova oferta/restrição na cena consulta `BlueMapIDLabRegionalStart.prologue_pending?("SINNOH")` e registra via `record_prologue_starter!("SINNOH", mon)` apenas após a adição real de uma das três espécies. O marcador é estabelecido exclusivamente pelo próprio **Novo Jogo** regional. Não derivar de equipe, mapa, insígnias, marcador de teste ou seleção de título; perfil anterior e visitante permanecem intactos.
3. Provar a cadeia apenas até primeiro inicial em perfil descartável: quarto → 1F → Twinleaf → Rota 201 → margem → Lago, cenas exigidas por S13 (mãe/Barry/Rowan), pressão de A, cancelamento/repetição sem duplicar. Provas de rival, Pokédex e campanha completa continuam separadas. G12 com zero aprovações anteriores não ganha nenhum caso nesta rodada.
