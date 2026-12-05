# A03m · Ponto local de recuperação candidato e portão de owner fechado

O [log Windows de A03l](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47508015820/job/145636628357)
mostra a entrada pelo lado de fora, retorno ao térreo em **8027 (26,24,
norte)** e caminhada de saída do ponto. Foram 106 passos, quatro toques,
seis recusas, duas componentes e nenhum save/owner alterado. O recibo
congela ID do upload, run/job, commit, SHA do artefato e marcador de log.
Isso não constitui prova de respawn:
o evento 404 colocou o jogador ali por travessia nativa, não por derrota.
A posição **(9,6)** no mesmo mapa foi a origem manual da inspeção, não um
checkpoint validado. **(26,25)** é a própria porta, não um ponto seguro.

A A03m volta a serializar o terreno puro 8027 e compara seu SHA com A03j,
reverifica a célula de aproximação e o cap à parte sob a paleta de Kanto,
prova um passo para longe da porta e recusa eventos no próprio ponto.
É um candidato para o **fallback local inicial** de um futuro perfil
verdadeiramente Paldea, não um retorno autorizado. O smoke A03l utilizou
207+178 mapas nativos já montados e duas entradas descartáveis na prova;
nenhuma identidade de gameplay ou regra de fallback foi alterada.

A [prova A04r](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47383173352/job/145216411563)
mostrou só o serviço de cura de Los Platos em **8001(27,11,N)**, com dois PP
repostos, sem gravar checkpoint. Não usar essa célula como destino antes
de visitar e aceitar a enfermeira de verdade: ela fica além do prólogo.
O teste anterior [A04ac](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47494254130)
falhou antes da derrota, pois o fixture era Kanto e há uma cadeia ativa de
wrappers. O ponto de Kanto (282,7,8,2) deve continuar funcionando para
Kanto legado, mas não é fallback para Paldea. Não remover nem desembrulhar
`pbStartOver`.

## Integração exigida para avançar, não habilitada

1. Empacotar e atestar o **mesmo binário/mapas** de uma build descartável:
   dono único por mapa, casa física com ida/volta e início autêntico;
   o recibo A03l e `MapInfos` de QA não servem como prova de instalação.
2. Ligar Paldea ao fluxo de pedido de título **antes da inicialização
   do mapa, só em New Game**, reconhecendo o perfil real compilado,
   quarto/mesa e a sequência mãe/Clavell/depois escolha física diante
   da casa de Nemona. Não ler 8000 ou 8027 como substituto de `initial`;
   Preservar a separação (initial,current) e não altere saves carregados
   nem inferir posse da região de visitantes, da equipe ou do arquivo.
3. Antes de liberar essa opção, provar o home fallback com o **mesmo
   conteúdo da campanha carregada** (nenhuma autoexecução/reentrada); um
   save normal sem contato em Centro só pode receber ponto local verificado.
   Se não houver retorno seguro, recusar oferta de início no preflight:
   o retorno silencioso atual do wrapper a `super` pode manter a origem
   estrangeira e não é estratégia de falha segura para Paldea.
4. Registrar o ponto do Centro **somente após** a ação nativa autenticada
   de aceitação da enfermeira, com mapa e pose validados. Em build realmente
   integrada, testemunhar duas derrotas reais descartáveis, antes/depois
   da visita, ambas pela cadeia intacta: BlueRegionalRespawn → Following
   Pokémon EX → Essentials. Provar recusa/terminal/sem autosave e preservar
   bag/equipe/progresso segundo as regras nativas. Validar visitante e
   Kanto em ensaios independentes, sem inventar owner nem reaproveitar save.

Este módulo não decide nada durante `Game.start_new`, não exporta ponto de
runtime e não pode gerar marcador de disponibilidade. Nos testes, inserir
uma suposta autorização de Paldea, trocar o pin, usar uma pose estrangeira
ou abrir metade da integração são falhas. Nenhuma mudança a script
compartilhado, build pública, conta ou save. **13/88 candidatos numerados;
2/20 fases aceitas.**
