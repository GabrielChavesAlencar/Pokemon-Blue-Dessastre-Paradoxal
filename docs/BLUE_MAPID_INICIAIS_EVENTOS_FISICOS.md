# MapID Windows: o inicial é escolhido no mapa, nunca no título

A seleção de **Novo Jogo** determina apenas a região da partida. Ao escolher uma região nova, o time começa vazio. O parceiro só entra por interação do jogador no prólogo da região. Não alterar partidas carregadas, seus times nem seus registros. Preservar o início com o laboratório de Oak em Kanto, e o fluxo nativo existente de Decades.

| Região | Ponto do evento | Estado da composição |
| --- | --- | --- |
| Kanto | Laboratório de Oak em Pallet | Já existe; manter. |
| Decades | Prólogo nativo da base | Já existe; manter. |
| Johto | Laboratório do Professor Elm em New Bark | Existe lógica de escolha e prévia autoral do laboratório separada; falta ligar a geometria e as portas verificadas ao pacote MapID. A cidade Map1002 não prova o interior. |
| Hoenn | Maleta de Birch na Rota 101, durante o resgate | A lógica de Poké Bolas já existe em BlueHoennPilot. Confirmar a cena e o caminho a pé no conjunto MapID, incluindo saída do ponto inicial. |
| Sinnoh | Maleta no Lago Verity, no roteiro Diamond/Pearl usado pelo projeto | O mapa 3005 é terreno montado; a cena e as três bolas físicas permanecem no contrato S14, sem eventos instalados ou coordenadas aprovadas. |

O adaptador de título não concede Pokémon. Só oferece início direto quando um provedor do instalador comprova separadamente mapa/evento originais, acesso desde o ponto inicial e estado compilado. As coordenadas precisam pertencer à região; o ponto aprovado é reavaliado antes de inicializar. O provedor não consulta dados de arquivo de jogo salvo. Até ligar os três prólogos reais, **este ramo de trabalho não substitui o instalador entregue**. O start simplificado, que escolhia Pokémon no título, não é a solução final.

Antes de publicar uma correção: Novo Jogo escolhe só a região; começa sem Pokémon; caminhar até o evento; recusar não concede; aceitar concede uma vez a escolha correta; repetir não concede; Salvar e Continuar preserva estado e parceiro. Separar prova de código, instalação e teste no motor. Não iniciar teste que exceda a autorização vigente.

Referências: [HeartGold/SoulSilver oficial](https://www.pokemon.com/us/pokemon-video-games/pokemon-heartgold-and-soulsilver-versions), [Omega Ruby/Alpha Sapphire oficial](https://www.pokemon.com/us/pokemon-video-games/pokemon-omega-ruby-and-pokemon-alpha-sapphire), [Guia oficial de Brilliant Diamond/Shining Pearl](https://diamondpearl.pokemon.com/en-gb/trainersguide/fundamentals/battling/), [Sinnoh S14](SINNOH_S14_TRES_INICIAIS_EVENTOS_FISICOS_ACEITE.md).
