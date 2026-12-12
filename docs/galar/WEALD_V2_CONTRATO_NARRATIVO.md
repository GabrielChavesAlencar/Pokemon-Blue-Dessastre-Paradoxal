# Galar | Primeira visita à Weald V2: contrato de eventos

**Somente contrato executável e testes.** Nenhum novo evento foi montado em Game.exe; o teste anterior provou apenas a porta seca sob autorização exclusiva de QA e a negativa legítima antes de Hop. A integração com a luta real, o save e o instalador continua bloqueada até os recibos nativos.

## Fonte e diferenças da adaptação

- [Partida de Sword gravada em Switch, capítulo 21:38](https://www.youtube.com/watch?v=qUfifk_w2ys&t=1298s), [guia gravado pelo próprio autor, episódio 2](https://www.youtube.com/watch?v=XnYCT8p0C08) e [texto que acompanha a gravação](https://marriland.com/sword-shield/walkthrough/grass-badge/slumbering-weald/): corrida atrás do Wooloo com Hop, primeiro encontro selvagem, ponte, avisos, figura na névoa, Leon, Wooloo resgatado e retorno a Postwick. Os três contatos garantidos são **Skwovet Nv. 2 → Rookidee Nv. 2 → Skwovet Nv. 3**; não há encontros aleatórios durante essa primeira visita. Os encontros comuns permitem lutar ou fugir sem captura; para a adaptação uma fuga genuinamente bem-sucedida conta, mas desmaiar ou interromper mantém o contato pendente.
- A fonte descreve a aparição de Zacian em Sword e Zamazenta em Shield como `???`. Fuga recusada não gasta turno. Três tentativas de lutar não causam dano e, ao fim da terceira, a névoa encerra a cena. O contrato usa uma cena narrativa sem Pokémon capturável efetivo: não mexe em HP, experiência, mochila, Pokédex, prêmio ou escolha da dupla. Silhueta/efeitos e se a interface exibirá ataques individuais continuam pendentes; não simular vitória, fuga real ou captura.
- A [despedida de Postwick no guia de Marriland](https://marriland.com/sword-shield/walkthrough/grass-badge/slumbering-weald/) descreve o dinheiro, e o [guia publicado com a licença Pokémon Company International, seção Route 1 Revisited](https://www.gamerguides.com/pokemon-sword-and-shield/guide/story-walkthrough/galar-beginnings/route-1-revisited#early-capture) documenta as **cinco Poké Bolas** recebidas junto da despedida. O contrato cobre as cinco Poké Bolas; os 30.000 do original são reconhecidos, mas nenhuma regra de economia do MapID é sobrescrita até verificar o dinheiro inicial e a prevenção de duplicação. A despedida não é o resgate e não entrega a recompensa de 20 bolas de Leon na Rota 2.

## Ordem vinculada à geometria aprovada

Os pontos da tabela são centros válidos/internamente alcançáveis no mapa autoral **7022 50×72**, não coordenadas de Sword/Shield. Os IDs dos eventos e sprites novos ainda precisam ser reservados e testados em montagem isolada. Fonte visual V2: [PNG e JSON arquivados](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/galar/exteriores-v3/22-slumbering-weald-v2.json).

| Ordem | Contato | Centro aprovado para a adaptação |
|---|---|---|
| 0 | Hop já resolvido pelo motor, mesmo recebedor e inicial utilizável; corrida do Wooloo vista | Postwick 7000, (1,30) |
| 1 | Entrada exclusivamente por Action da dupla testada | 7022, (48,66) |
| 2 | Skwovet Nv. 2 | (39,65) |
| 3 | Ponte | (22,32) |
| 4 | Rookidee Nv. 2 | (27,31) |
| 5 | Primeiro aviso sonoro | (30,29) |
| 6 | Skwovet Nv. 3 | (35,28) |
| 7 | Segundo aviso sonoro | (36,27) |
| 8 | Névoa; três lutas ineficazes | (37,27) |
| 9 | Leon confirma a segurança do Wooloo | (37,27) |
| 10 | Transição narrativa específica do resgate; não a porta de volta | 7000, (1,30) |
| 11 | Ação verificada da mãe; entrega atômica das cinco bolas | Casa 7021; contato nativo da mãe a vincular |

Não substituir as oito manchas visuais de grama por spawns aleatórios. O norte profundo e o santuário permanecem fechados. O limite antigo 35×26 é inválido. A existência de uma trilha física alternativa não satisfaz os gatilhos: só observações do evento correto, na ordem, progridem. Uma ida por teleporte, saída antecipada ou derrota não geram recibo. A saída opcional retém apenas os contatos já concluídos; para recuperação após desmaio o caso candidato exige derrota real e o exato ponto seguro em Postwick, cuja chegada deve ser comprovada no motor antes de ativar.

## Próxima ligação nativa

1. Permitir a entrada somente após comprovante autêntico de Hop (inclui derrota legal quando o inicial estiver novamente utilizável), identificação do inicial no mesmo jogador e perseguição nativa de Wooloo. A porta do QA anterior não consumia a perseguição, portanto ainda não pode ser habilitada em produto.
2. Vincular por mapa e evento/interpretador ativos; obter desfecho do combate síncrono e contexto do mesmo save por callback de motor, não por flag, log ou teleporte. O modelo recebe observações tipadas de **fixture** agora, removíveis da instalação. Um futuro adaptador precisa autenticar proveniência e rejeitar dados de controles externos e replays de um processo/slot anterior. Não serializar a cena modal da névoa a meio do turno.
3. Publicar `galar.story.initial-weald-return.v1` apenas após Leon e a transição narrativa para Postwick, com `schema`, `milestone`, `owner_id` e `starter_personal_id`, a forma já esperada por Rota 1/Wedgehurst. Conferir a condição extra da despedida para a habilitação de captura, em separado.
4. Tratar entrega da mãe como atualização única e atômica da mochila e do estado. No motor, a falha de capacidade tem de deixar tudo intacto e permitir novo diálogo. Não gravar durante a operação; comprovar restauração/Continue antes e depois, ainda no mesmo inicial, e sem duplicar bola ou dinheiro. Nos testes deste contrato, bolsa e save são **simulados separadamente**, não entradas do jogo.
5. Testar ambas as saídas e retorno frio, fila dos encontros com derrota/fuga, Run sem gastar turno na névoa, rota fechada ao santuário, ausência de itens/Pokédex/flags da dupla e ausência de captura, XP e recompensa no evento. Não contar nenhum desses casos como nativo pelo teste Python.

Teste: `python qa/mapid_lab/test_galar_weald_v2_story_contract.py`. Com `GALAR_WEALD_ART` apontando para os dois arquivos da revisão aprovada, também verifica que os pontos e pernas do roteiro existem no corredor seco. A workflow dessa branch verifica ambos os modos; não publica arte, save ou executável.
