# Hisui HS00 / HS01 — código-fonte do prólogo

Artes aprovadas em `c7eefadedcd445161c1564da1ab0c118b01aa52b`: sete zonas exteriores com 105 pontos, mais 36 plantas de 32 interiores. Ramo QA separado, sem edição da main, instaladores ou saves.

## Primeiro recorte programado

O código Ruby isolado recebe ações para despertar em Prelude Beach, encontrar Laventon e o Arc Phone, usar o campo de prática, entrar em Jubilife pelo portão costeiro, visitar o Wallflower, descansar no alojamento e então conhecer Cyllene e escolher Rowlet, Cyndaquil ou Oshawott com Laventon no Galaxy Hall. Empréstimo inicial de 50 bolas, reposição de 10 só após esgotar o saldo, uma fuga do último alvo, devolução das bolas e descarte das capturas do treino. O inicial definitivo é uma escolha única, posterior ao treino. Eventos fora de ordem são rejeitados e a expedição continua fechada.

O preflight fixa os hashes de Jubilife, alojamento (I01) e Galaxy Hall 1F (I02): 3 vínculos, 9 camadas, 12 marcadores em limites e 7 referências gráficas secas. O marcador nominal da praia está na água e não é spawn. Pontos gráficos não provam colisão, entrada, retorno ou transição.

## Provas e próximo passo

- Ruby na nuvem: 7 testes de fonte / 163 verificações sem falhas.
- Python na nuvem: arquivos arquivados e coordenadas gráficas passaram; ativação de motor recusada com código 2.
- Workflow `Hisui HS01 - source QA`: apenas testes de fonte e preflight visual, não executa Game.exe.
- [Registro central](../MAPIDS_REGISTRO_CENTRAL.md): Hisui ainda não tem faixa verificada. Antes de alocar, cotejar o índice MapInfos, dados físicos, transferências, switches, reservas e recibos da base descartável. Depois provar Praia → Campo → Portão, alojamento e Galaxy Hall em cópia do motor, com retorno e save sintético, antes de ativar a história. Nada libera a primeira expedição neste recorte.

Referências: [história oficial](https://legends.arceus.pokemon.com/en-gb/story/) · [prólogo](https://bulbapedia.bulbagarden.net/wiki/Walkthrough:Pok%C3%A9mon_Legends:_Arceus/Part_1) · [campo de prática](https://bulbapedia.bulbagarden.net/wiki/Jubilife_Village#Practice_field) · [Galaxy Hall](https://bulbapedia.bulbagarden.net/wiki/Galaxy_Hall).
