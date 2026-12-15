# HS09 — NPCs, treinadores e trilha de Hisui

Código na branch de programação, não instalado. Não foram executados testes, workflows nem Game.exe.

## NPCs e treinadores
- `native_actor_demands.json` agrupa 39 papéis em 35 identidades: a mesma personagem reaparece com papéis diferentes, por exemplo Arezu no pântano e no salão. Rei e Akari têm perfis alternativos; a batalha seleciona o nome oposto ao protagonista e não usa o texto “Rei ou Akari” como nome de adversário.
- Há 21 batalhas comuns associadas a uma identidade. O confronto em cadeia Volo/Giratina é separado; os scripts especiais (incluindo Irida na floresta) não entram no executor de batalhas comuns.
- `blue_actor_bindings.rb` exige evidência do sprite, identidade, hash, revisão da base e tipo realmente registrado no motor. Não usa substituto de Kanto, não pega tipo de outra região por aproximação e não inventa índices.
- `blue_npc_pages.rb` prepara páginas de NPC por botão de interação em cópia descartável. Recusa coordenadas não revisadas, portas/células rejeitadas pela leitura de terreno, eventos ocupados e duas cópias da mesma pessoa num lote. O comando não carrega código livre nem coordenadas da arte. O host ainda precisa instalar a ligação e aplicar a disponibilidade da história.
- Referência interna de API: [batalha de Bianca](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/qa/mapid-unova-campaign-unified/qa/unova_campaign/un02_bianca_first_battle.rb) somente para `NPCTrainer` e `TrainerBattle`, sem importar tipo, gráfico ou comportamentos de Unova.

## Música
- `audio_intake.rb` prepara a lista de áudio local autorizado para o catálogo. Confere lançamento/disco/faixa, autorização vinculada ao hash, pasta de Hisui e nomes de reprodução sem ambiguidades. Não baixa nem inclui arquivos. Sem lista aceita, o jogo deve continuar com o áudio-base pelo roteador de contexto.
- Os 66 registros e 34 contextos existentes continuam sem arquivos incorporados. O caminho de reprodução precisa da confirmação do host do Blue; este lote não mexe no áudio de outras regiões.

## Estado
128/130 passos com mapa visual aprovado; 1 automático e 1 com desenho não aprovado. 65/68 tabelas externas com zonas visuais. 0/130 passos no motor, nenhuma arte de personagem vinculada, nenhuma faixa integrada, nenhum novo teste. Próximo: comportamento nativo dos serviços e evidência de encaixe da campanha na base QA.
