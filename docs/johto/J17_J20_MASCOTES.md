# Johto: mascote escolhido na campanha e o outro depois da Liga (J17/J20)

**Implementado em contrato destacado, não instalado.** Escolha explícita e permanente
por aventura quando houver interface aprovada; não escolher por save antigo nem
interpretar Crystal como HGSS. A ordem não exige capturar o primeiro para oferecer
o outro após o fim da Liga local. Nenhum prêmio, remoção de item, transição,
captura, edição de save ou montador chama este módulo.

| Escolha inicial | Campanha (cinco vitórias e ritual certificados) | Após Liga de Johto registrada na mesma aventura |
|---|---|---|
| Ho-Oh | Rainbow Wing + Clear Bell; topo de Bell Tower | Lugia com Silver Wing; câmara de Whirl Islands |
| Lugia | Silver Wing + Tidal Bell; câmara de Whirl Islands | Ho-Oh com Rainbow Wing; topo de Bell Tower |

A [política autoral existente](../../scripts/regions/johto_guardian_policy.py)
distingue pares de itens e cadeias geográficas; o
[estado legado](../../scripts/regions/JohtoLegendaries.rb) distingue primário e
secundário, mas seus marcadores e uma flag de Liga sem vínculo não são provas.
[Cinco duelos J17](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47317263152)
comprovam sequência, não o sino ou ritual. O
[adaptador investigado em J20](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47318677971)
não identifica de maneira durável a aventura e o arquivo selecionado: vitória
sobre Lance, marca em RAM, Hall de outra região e última vaga manual não substituem
o recibo local autenticado. A nova lógica recebe esses recibos apenas de portas
confiáveis futuras; objetos fabricados nas fixtures não certificam nada no jogo.

As duas arenas continuam separadas. **O único ponto de retorno comum ainda não
foi escolhido nem comprovado.** Pode vir de adaptação autorizada, nunca de uma
suposição de que parque/guarita, o NPC de viagem, uma das arenas ou o próprio Hall
são o ponto. A função só produz proposta quando o digest independente confere com
uma revisão de **ambos** os alvos nativos e os dois retornos coincidem exatamente
em ID, posição e direção no mesmo ponto. Sem a revisão, nenhuma opção fica elegível.

A [lista de terreno fixada](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/5e2618daf3cdaf729ef1b6666cb4ee3d01c15fdf/qa/mapid_lab/johto_lab_candidate.json)
confirma Ecruteak (1006), Route 41 (1043) e Whirl Islands/B1F/B2F/B3F
(1044–1047) como terrenos de origem. Não comprova câmara/trigger de Lugia,
um topo autoral de Bell Tower, nem transferências recíprocas. Tower Path (1015)
e Battle Tower (1042) são nomes e papéis diferentes; nenhum é a arena. Não confundir
Burned Tower ou seu porão com a arena de Ho-Oh. Não reservar novos IDs aqui.

## Próximas etapas que dependem de prova real

1. Obter revisão dos itens competentes, atores, espécie/nível, arenas reais e seus
   caminhos de ida/volta; conferir passabilidade, trigger, orientação e IDs
   existentes. Escolher e revisar o retorno comum sem abrir um atalho que ignore
   história/Surf/Whirlpool, a guarita ou os portões de J16.
2. Vincular uma escolha irreversível à identidade real da aventura, sem default
   ou sobrescrita de saves antigos. Vincular a prova oficial J17 ao mascote exato e ao sino/ritual e a
   prova J20 da Liga local ao registro durável da mesma aventura. Sem a prova
   J20, o segundo mascote continua fechado mesmo que Lance tenha sido derrotado.
3. Ligar e testar callbacks nativos de batalha, fuga/perda, retorno e captura sem
   duplicação. Derrota não respawna automaticamente; eventual revanche exige
   projeto separado com recibo pós-Liga renovado. Testar ambas as ordens e
   continuidade exclusivamente em perfis descartáveis antes de contar jogabilidade.

## Resultado da rodada destacada

[GitHub Actions](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47327525863/job/145022416221): 4 caminhos de política em fixture, 2 arenas separadas, 1 endereço comum sintético, 0 montagens e 0 gravações. Inclui rejeição de ritual de outro mascote na mesma aventura, digest trocado, retorno divergente e conclusão de outra Liga. Regressões Kimono e lendários antigos passaram. Sem mudança no percentual de fases aceitas ou mapas jogáveis.

## Retorno comum: candidato avaliado em Ecruteak

[Rodada com os mapas oficiais fixados](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47327983318/job/145023998006).
Ecruteak é o original 84, MapID 1006, terreno 82×64 sem eventos. Os mapas de
R37, R38 e R42 também tiveram identidade, hash e tileset conferidos. No PBS autoral,
entre essas três rotas há somente R37 Norte ↔ Ecruteak Sul, com duas células secas
de passagem mútua na mesma borda. Não há aresta direta com R38/R42 nesse recorte.
O critério antecipado de terreno 3×3 desimpedido acessível a partir de duas rotas
autorais independentes produziu **0 candidatos**. Não foi escolhido piso nem
direção e nenhuma rota foi aberta. Isso não invalida Ecruteak como possibilidade
de design; significa que o retorno não pode ser deduzido deste terreno sozinho.

Para continuar sem adivinhar, revisar o mapa **composto** de Ecruteak (eventos
visíveis/invisíveis, acesso e capacidade de voltar ao fluxo normal), indicar o
piso/orientação livres com recibo, e aprovar o circuito de ambas as arenas
separadas. O comprovante durável da Liga ainda é um requisito independente para
a segunda ida. Não usar guarita, Hall ou NPC regional como substituto.
