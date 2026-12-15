# HS03 — passos, eventos e persistência de Hisui

Estado: código fonte em construção, sem execução de testes, sem MapIDs alocados e sem alteração no jogo publicado.

- `runtime_events.rb`: usa a célula de chegada do movimento para consultar a zona, em vez de exigir grama. Só um sorteio por passo concluído; não chama o sistema de selvagens da base para mapas comprovadamente de Hisui. Áreas seguras, missões em curso no controle do motor, teletransportes e células sem zona não disparam batalha. No restante do jogo, a decisão é devolvida intacta à base. Inclui interação local com NPC e treinador.
- `placement_candidates.json`: indexa 7 plantas exteriores e 36 interiores por revisão e hash. 118 de 130 etapas têm candidato visual; 12 precisam de âncora, cenário especial ou interpretação de etapa regional. São 49 de 58 locais simbólicos encaminhados para arte, não portas nem eventos validados.
- `campaign.rb`: recebe apenas o estado próprio de Hisui, valida dependências antes de efetivar restauração e permite as capturas de Mesprit, Azelf e Uxie em qualquer ordem no pós-jogo. A ação da Placa continua condicionada às três.
- `runtime_story.rb`: prepara disparo local de etapas (com prova nativa a fornecer) e passagem condicionada a propriedade, âncora, destino e retorno. Não instala ganchos: não há destinos habilitados.
- `compile_encounter_grid.rb`: converte máscara de terreno em zonas de encontro contíguas; não mistura água e terra, não atravessa células bloqueadas e lista tabelas sem âncora. Depende da máscara física da base QA.
- `runtime_audio.rb`: agrega música de hora/ambiente e combate, volta à faixa do mapa ao terminar batalha e delega à base quando faltar arquivo autorizado.
- `runtime_rewards.rb`: separa recompensas físicas das flags, entrega com comprovante único e mantém entrega pendente se a mochila estiver cheia. A tabela de conversão, o inventário real e o comprovante atômico ficam a cargo da integração.
- Sem edição de `main`, instalador, saves ou outras regiões. Nenhuma música foi importada. A programação da [trilha e dos encontros](./HS02_PROGRAMACAO_ANTES_DOS_TESTES.md) permanece no passo anterior.

## Próximas frentes de programação

1. Fechar zonas de superfície por célula nos cinco mapas de expedição e cavernas. Alimentar a grade com passabilidade e margens verificadas; não derivar colisão só da cor da arte. Resolver os habitats litorâneos e não gerar selvagens na vila, nas barracas ou com o fluxo de história interrompendo o controle.
2. Completar os pontos simbólicos sem localização e ligar as rotas aos acessos de ida e volta. Primeiro verificar a reserva no registro e o índice e os arquivos da instalação QA; sem essa evidência, manter a região desativada.
3. Ligar os handlers à operação real de batalha, captura, NPC, montaria, item, progresso e persistência. Cada handler deve validar condições e efeitos nativos antes de produzir comprovante; o contrato Ruby não substitui os eventos reais.
4. Ligar músicas à lista de arquivos autorizados, classificando ambiente, combate, transição e restauração da música da região anterior. Manter o áudio padrão quando o arquivo Hisui não existir.
5. Só após programar: checagem estática, Windows Game.exe em cópia QA, ida/volta, repetição/recarregamento, tabelas por horário e regressões de outras regiões. Medir separadamente integração e jogabilidade. Não instalar em dispositivos nesta fase.
