# MapID QA: Fly limitado à região atual

Este módulo isolado não altera o Agente Regional, não converte saves e não
é instalado pelo workflow. O bloqueio atua só no Fly; os nomes ou tipos
de mapa, mapas de habitats e Pokédex não têm autoridade para liberar viagem.

O bootstrap confiável deve montar um JSON limitado e assinado por SHA-256:
- `owners`: pares `[map_id, "REGION"]`, usando os MapIDs realmente presentes e
  selados nas fontes regionais do instalador. Para o legado, usar apenas IDs
  positivamente atestados; não presumir a região por nomes/MapID ranges.
- `spots`: pares `["REGION", [map_id, x, y]]` de destinos Fly nativos,
  derivados dos pontos reais compilados e autorizados para aquela instalação.
  Não autorizar NPCs, espécies, mapas ou coordenadas vindas da imagem da região.

O filtro `visible(point)` exige região do save e dono do mapa físico
atual concordantes, mesmo dono para destino, coordenadas nativas e mapa
visitado. O fallback v21.1 mantém o filtro nativo de visibilidade de pontos.
Se ARM substituir os métodos de seleção, usar `visible` nos pontos exibidos,
`invalidate` ao iniciar, e `selection(point)` só depois da confirmação nativa.
O carregamento da autoridade segue separado da visualização: `owner(map_id)`
e `current_region` podem ser usados pelos outros componentes.

No uso final, exige autenticação temporária exata, origem física atual
e histórico de viagens inalterado, além dos verificadores existentes de
insígnia/HM/equipe/companheiro e do ponto nativo. Continue/Novo Jogo apagam
somente a autorização temporária de Fly, sem tocar nos dados do jogador.
O menu normal e o campo de Fly seguem a mesma regra; nenhuma permissão muda
a combinação de equipe, HM ou insígnia da região. Uma rejeição não mexe
em destino, mapa, inventário, estado ou contador de viagem.

Do ponto de vista de integração, o método privado `pbFlyToNewLocation` é
o último commit de efeito em Pokémon Essentials 21.1
[pino do motor](https://github.com/Maruno17/pokemon-essentials/blob/ea7b5d56d2436591160983c4e641a2ceee2d875a/Data/Scripts/012_Overworld/004_Overworld_FieldMoves.rb).
O Guard não contorna `pbCanFly?` nem substitui a implementação existente de
viagem. O boot no MapID real e a extração completa dos proprietários e
destinos selados continuam necessários; fixtures não são gameplay.
