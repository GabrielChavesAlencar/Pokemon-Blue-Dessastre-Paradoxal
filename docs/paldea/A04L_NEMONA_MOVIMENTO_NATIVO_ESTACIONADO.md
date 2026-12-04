# A04l: a aproximação de Nemona no Game.exe

O [workflow Windows](../../.github/workflows/mapid-lab-paldea-nemona-motion-native.yml)
passou na [rodada 47331928953](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47331928953),
job `145037474515`, com marcador
`MAPID_PALDEA_A04L_NEMONA_NATIVE_APPROACH_CAP_LOCKED_OK 2,2,2`
e apenas o recibo `15837994796`. Não é a batalha da Nemona.
O teste usou o mapa **8012** com o portão sul ainda fechado e sem
Mesagoza, Los Platos, gruta ou demais saídas montadas.

O roteiro carrega o jogador uma vez no piso (28,1). Confere que caminhar
para norte não abre o cap (28,0). Depois, o jogador pisa em (28,2) e o
motor iniciou o Player Touch real. Nemona anda de (28,5) a (28,4)
e (28,3), usando o sprite exato e encarando o jogador; os dois ficam
frente a frente. O jogador volta um passo ao ponto inicial e tenta o
portão pela segunda vez. Confirmados **2 passos do jogador, 2 de Nemona
e 2 bloqueios**. Nenhum comando de batalha, transferência ou cena de
liberação do portão foi adicionado. Nenhum save, item ou prêmio.

Antes da montagem, a base Decades/Kanto é compilada e os quatro
objetos [autenticados](A04I_NEMONA_PROCEDENCIA_E_POSES.md) são lidos
por hash no checkout Decades fixado. As duas imagens stock no perfil também
precisam coincidir byte a byte na pasta descartável; não se copia arte
de outro local. O recibo confirmou os 385 mapas anteriores, índice,
grafo, paleta, dois sprites e isolamento dos saves. Nenhuma
compilação do perfil pessoal, pacote ou PC do usuário será usada.

**Equipe oficial:** segue sendo um bloqueio separado. O ensaio de
movimento não instala nem chama restauradores para tentar descobrir
habilidades ou golpes, porque a base Decades crua tem habilidades
diferentes. A preparação base de Windows já executa a restauração
oficial fixada quando monta a sessão inicial; não exige uma segunda
cópia de arquivo. O comprovante futuro deve observar as tabelas
realmente compiladas desse perfil, não o PBS cru, e o movimento não
depende do resultado dessa observação. Não usar pacote alternativo
como substituto. A04 não muda de fase.
