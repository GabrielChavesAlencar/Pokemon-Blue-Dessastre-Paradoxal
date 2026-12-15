# Mochi Mayhem — epílogo opcional, contrato de fonte não montado

A [Pokémon Company](https://press.pokemon.com/pt-BR/Mythical-Pokemon-from-Kitakami-Discovered) confirma o evento pós-jogo, os dois finais das DLCs, a Fruta Pêsso Mítica e Peachy’s em Mossui. O original entrega o item por Mystery Gift; a adaptação MapID usa uma entrega local única, explícita e **offline**, após os pré-requisitos. Ela não abre conexões externas, não pede conta Nintendo e não adiciona o item no Novo Jogo, viajante, depuração ou slot de outra região.

A [pesquisa de cena da gravação original](https://www.youtube.com/watch?v=e2kTgJrkuNQ) e o [registro dos atos e combates no jogo](https://lewtwo.neocities.org/Footage/TimestampsSV) orientam esta sequência:
1. Entrega local da Fruta Pêsso Mítica; inspeção da decoração em Peachy’s, que consome o item; ligação de Arven.
2. Amigos e carta de Kieran em Cabo Poco; encontro para viajar em Mesagoza.
3. Chegada a Mossui, reencontro com Kieran e Carmine; procura do controle e desaparecimento de Nemona no Centro Comunitário.
4. Três multi-batalhas, jogador + Kieran contra Shige/Aya → Yukito/Hideko → Arven/Penny. A história não finge que são batalhas simples.
5. Nemona na Praça da Lealdade, seguida de Pecharunt, Lv.88, com HP ×2, Poison Puppeteer, Nasty Plot, Toxic, Malignant Chain e Shadow Ball. A captura acontece somente após derrota confirmada, numa Poké Bola escolhida do inventário.
6. Despedida em Mossui após a captura real. Só então a API de disponibilidade informa Nemona, Arven e Penny como convidados do League Club; as cenas de convidados continuam fora deste delta.

### Bloqueios preservados

- O [produtor do recibo da Academy Ace Tournament](ACADEMY_ACE_RECIBO_POS_JOGO.md) existe nesta branch como código; nenhum evento nativo ainda fornece o recibo nas heads base/DLC verificadas. Sem a inspeção e as rodadas assinadas, `PaldeaAcademyAceTournament.mochi_prerequisite?` continua retornando falso. A confirmação deve corresponder ao evento pós-jogo entregue pelo torneio, e não apenas aos créditos, a um aceite de convite, ao cadastro no balcão ou a uma vitória inventada. Uma fonte de comparação descreve a primeira participação; não codifiquei vitória obrigatória sem o evento nativo identificado.
- Exige o final base, recibos de DLC verdadeiros e estados finais efetivos de captura/despedida. O estado e os créditos de ambos os DLCs não são alterados.
- A lista de IDs por cena só limita a região legítima. Não há ID de evento, posição, colisão, interação, passagem, canção ou personagem publicado. Falta a preimagem física dos atores de Peachy’s, do controle/embaixo do teto do Centro Comunitário, dos combates e do retorno. O futuro adaptador deve assinar e conferir contexto antes e depois da ação.
- O donor possui `MYTHICALPECHABERRY` como KeyItem e sprite de Pecharunt, mas usa Levitate como habilidade padrão da espécie e **15%** em Malignant Chain. A [implementação de Gen 9 do Pokémon Showdown](https://dex.pokemonshowdown.com/moves/malignantchain) registra **50%**. O adaptador exige essa chance compilada, verifica Poison Puppeteer e usa apenas assets e rota de combate assinados. Não muda o golpe, o Dex ou as regras globais.
- As três multi-batalhas e Nemona esperam adaptadores nativos próprios com elencos, parceiros e áudio assinados. Não existe batalha automática alternativa. Não houve teste em jogo, Windows, Android ou publicação de instalador.
