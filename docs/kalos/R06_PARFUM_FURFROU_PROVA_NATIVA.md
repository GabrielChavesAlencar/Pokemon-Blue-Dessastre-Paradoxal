# Rota 6, jardim Parfum e Furfrou

O [ensaio anterior](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/46624147387)
confirmou a ida a Camphrier, a negativa da Rota 6 antes do guardião
de Shabboneau e o diálogo que prepara esse desvio. Este ensaio é outro
workflow, em uma nova cópia Windows hospedada e sem repetir Camphrier.
Nenhum arquivo, gate ou alias permanente do jogo é modificado.

A estrutura reaproveita os 20 mapas/38 transferências autorais
da fatia anterior. O novo trajeto só percorre três: bifurcação leste
da R07, R06 e o jardim de Parfum. A entrada do jardim dá no mesmo
ponto de retorno da R06. O grafo, os eventos nativos e as passabilidades
usam as paletas instaladas já verificadas.

O teste proposto percorre **176 passos** e **quatro transferências**,
começando pela bifurcação leste. Uma tentativa sem a conversa
do guardião deve ser negada. Em seguida o perfil isolado restaura
a pré-condição anterior comprovada (insígnia, escolha do parceiro e
conversa do castelo), não inventa o desfecho do quebra-cabeça.
Caminha até os cinco NPCs reais do jardim, aciona dez interações
e verifica o estado do jogo depois de cada uma:

1. O mordomo recusa antes de Furfrou e as pegadas erradas não avançam.
2. Shauna assume o posto oeste, então as pegadas leste avançam
   a primeira etapa. A escolha opcional de Cut não entra no teste.
3. Shauna assume o posto leste, então as pegadas oeste encerram
   a segunda etapa. A direção errada continua incapaz de avançar.
4. O mordomo registra uma única vez `palace_flute_loan`. A entrega
   é **uma flag de história**, não um item na Bolsa; a Bolsa inteira
   deve ser idêntica antes/depois. Nova interação usa o diálogo de
   já emprestada e não modifica o estado.
5. Depois do retorno pela R06, a ponte oeste continua fisicamente
   bloqueada (tile 809 com máscara 15, colisão e posição inalterada).

Marcador esperado:
`KALOS_R06_PARFUM_NATIVE_OK:4_TRANSFERS_2_STAGE_FURFROU_FLUTE_FLAG_ONCE_BRIDGE_SEALED`.
A estrutura foi conferida localmente com o doador original. Só
o marcador final do Game.exe confirma a execução do cenário.
Não cobre o interior do palácio, Snorlax, R07 oeste, Cut,
instalador, Android, saves, release nem conteúdo de produção.
