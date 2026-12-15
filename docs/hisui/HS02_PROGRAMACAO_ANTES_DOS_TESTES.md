# Hisui: programação antes de testes

Ramo exclusivo de QA. Não ligar scripts na versão distribuída. O alvo desta rodada é a regra regional e seus catálogos, não um save jogável. Não executar testes de fonte, workflows novos ou testes no motor nesta rodada; solicitação de Gabriel de 15/12/2026 às 12:19 (BRT).

- story.json: 27 missões e as etapas do jogo-base, incluindo cinco montarias, provas dos lagos em paralelo, Red Chain, escolha do clã e ordem Dialga/Palkia, investigações das Plates, Volo e Arceus. campaign.rb resolve ações com evidência de sucesso.
- locations.json: as 105 referências externas da arte aprovada, sem reservar MapIDs. Tabelas por localização, ambiente, horário do jogo, espécie, faixa de nível, forma e peso. Passos em caminhos, campo seco, areia, neve etc. não exigem grama. Água só montado em Basculegion com tabela própria. Nada em passos bloqueados, transições, vilas, acampamentos, cenas ou áreas sem tabela. Intervalo proposto de 4 passos sem sorteio após uma luta, com probabilidade por passo distinta em exterior, caverna e água. São taxas adaptadas à fangame.
- actors.json: NPCs com texto PT-BR e confrontos por local, incluindo derrota/revanche. story_battles.json: vínculos simbólicos e encontros roteirizados independentes.
- music.json: contextos de mapa, interiores, dia/noite e trilhas de batalha. Sem áudio redistribuído. O roteador só retorna faixa real quando um manifesto autorizado por fonte verificar um caminho local e o SHA-256. Sem faixa disponível, mantém o áudio do jogo-base.
- Nenhum script é carregado automaticamente, nenhuma tabela mexe no PBS global, nenhum item é gravado em save e nenhuma viagem é liberada. A habilidade de escalar, surfar e voar entra na camada de jogo após vínculo e teste respectivos.

## Integração posterior

Resolver MapID e lugar somente depois do registro central e da auditoria da base; preservar encontros de outras regiões. Alimentar um contador monotônico só com movimento real e passar relógio, terreno transitável e área segura, depois recibos de vitória/derrota/caixa/crafting. Pokémon de forma regional exigem resolução exata de ID: não substituir se indisponível. As distâncias do desenho não garantem colisão real. Validar movimentos, cenas, formatos Noble, Plate gates, escala bidirecional e migração/reabertura em save descartável, sem mexer nos saves do usuário.

O ponto de ligação futuro está em world_port.rb: ele aceita apenas um registro de Hisui com ID, propriedades de passagem e escopo confirmados. Sem o registro confirmado, devolve o passo ao motor original e não toca em diálogos, áudio ou encontros das outras regiões. As matrizes aprovadas continuam sem MapID; não se incluem dados ou chamadas do motor distribuído.
