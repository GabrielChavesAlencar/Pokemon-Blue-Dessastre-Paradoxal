# K08 · Gerador, sala de comando e transmissão: prova de fonte

[GitHub Actions 47314400162](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47314400162) · [revisão testada](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/commit/da3aa58dbf54f16d7ef3753d5579e063f9695a67)

- As seis variantes distintas da galeria abrem a sala de comando uma vez. A vitória contra o Administrador é exigida antes de enfrentar Aliana. Vencer todos os confrontos deixa a transmissão desligada até a confirmação no console **2703 em (13,6)**. O código recusa cancelar, perder, tocar um objeto semelhante ou sair de frente do console enquanto confirma.
- **Correção:** uma luta da Usina que dispara exceção não apaga regras de outro evento, mesmo que ele reuse o objeto de regras ou passe a usar outro contexto. O recibo da luta exige o mesmo mapa, ator, jogador e contexto, além dos pré-requisitos que continuam válidos após a luta. Não há crédito de Aliana se a vitória anterior deixou de estar presente.
- A confirmação legítima permite que a regra da Avenida Norte leia a transmissão. A bolsa cheia não desfaz a transmissão; voltar ao console permite receber **dois** Full Restores, com um único recibo e sem repetir ao reentrar na UI.

A entrada da Usina e o Passe são pré-requisitos já tratados na rodada anterior; aqui entram como estado de teste. O teste usa as funções de progressão reais com resultados de batalha, contato do console e bolsa modelados. Não é uma nova validação nativa de batalhas, instalação ou Lumiose; a travessia, o táxi, os quizzes e VOLTAGE continuam fora desta prova.

## Trava dos dois confrontos decisivos

A [regressão Linux 47526472051](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47526472051/job/145694013635) vincula o Administrador (evento 2701 em 9,13) e Aliana (2702 em 15,10) às páginas originais da sala de comando 5156 e ao objeto que o jogador está encarando. A galeria reutiliza esses números, mas não esses contatos. O console #2703 não pode chamar os combates, e nem uma cópia da página na Torre Prisma serve. A mesma página e o mesmo ator devem continuar presentes quando o combate devolve uma vitória; derrota, substituição do evento e Aliana antes do Administrador não geram recibo.

O teste modela o retorno da batalha para provar o encadeamento do código: mesmo com as duas vitórias, Lumiose Norte e Torre Prisma permanecem fechadas até a confirmação presencial no console original. Se o registro de Aliana for retirado, os dois voltam a ficar fechados mesmo com a marca de transmissão ainda gravada. Nenhuma ligação foi remontada, nenhum ID foi criado, e a travessia real integrada continua dependente do pai autenticado de Kalos.
