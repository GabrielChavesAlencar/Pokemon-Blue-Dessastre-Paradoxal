# A03n · Prólogo físico de Paldea: seis páginas de contato frias

A [gravação de Violet](https://www.youtube.com/watch?v=dLwBy9JLR0c&t=198s)
e as [cenas da primeira visita](https://www.gamerguides.com/pokemon-scarlet-and-violet/guide/beginning-walkthrough/walkthrough/starting-a-new-game-in-scarlet-and-violet/)
mostram a sequência: mãe na cozinha, Clavell dentro da casa após a visita,
mochila/chapéu no quarto, apresentação dos três parceiros no exterior da
casa do jogador, recomendação/telefone da mãe do lado de fora, e **escolha
real em frente à casa de Nemona**, antes da primeira luta na praia. A futura
jornada não começa com seleção de Pokémon no título. O diálogo provisório
é adaptação própria e não copia falas originais.

O gerador acopla seis **páginas RPG Maker de interação Action** em memória
aos mapas 8027 e 8000 comprovados na A03l. Em disco não são salvos. As páginas
começam invisíveis, sem comandos, e não mudam as quatro portas de QA, o
terreno ou `MapInfos`. As posições são aproximações da geometria 2D já
autenticada, não coordenadas da câmera 3D. O esboço Ruby só aceita o evento
físico correto de uma sessão descartável, com sua pose e fase anterior; a
ordem fica em memória e recusa reentrada. Nenhum perfil ativo carrega este
arquivo. A futura etapa precisa testar no motor a interação da mesa
e o controlador que arma uma única cena temporária.

| Ação | Área no piloto | Altera em QA |
| --- | --- | --- |
| Mãe, Clavell, mochila/chapéu | 8027, cozinha/sala/quarto | Só diálogo e ordem efêmera |
| Clavell e Mãe | 8000, exterior da casa do jogador | Texto de apresentação/telefone, sem conceder objeto |
| Confirmar local da escolha | 8000, exterior da casa de Nemona | Indicação da futura escolha, sem listar nem conceder Pokémon |

Os charsets são **provisórios de Kanto**. Não houve comprovação pública de
licença/charset da mãe de Paldea ou de Clavell nas fontes pesquisadas;
créditos e fanart de outras obras não autorizam reutilização. Clavell
usa temporariamente `NPC_FRLG_Gentleman`, confirmado no pin Decades por
[A05d](A05D_SPRITES_KANTO_TEMPORARIOS_QA.md). A mãe usa `FRLG_Pilot_NPC 28`:
no arquivo autenticado FRLG SHA `48883c8217bcd9e7fa1b9446bddaa9db5f9715a7ba73ac02785b6660769e2683`,
o Map007 original (SHA `eb0012c373fed06426a1efcf27cb9a20099b224cb9f590f646affede3c86f6cd`)
contém evento 13 `Mom` em (7,4), e as quatro páginas usam `NPC 28`.
O PNG originário é 128×192 RGBA, SHA
`9ebe8327298629e8d32bde59f5956db29cc77c4b0ea3444e5898ab45fe85135d`.
A leitura de origem foi em memória; nenhum PNG é republicado por este ramo.

Faltam dramatizar Skwovet/campainha, a aparição dos parceiros ao redor
do jogador, as mudanças físicas do figurino e a concessão real e atômica
do inicial com os charsets autorizados, mais o começo de New Game do dono
Paldea compilado. Não selecionar por menu de título, não fabricar owner,
não converter esse diálogo em evento de progresso e não gravar save ou
alterar respawn. O teste Linux confere 6 ações/2 mapas/ordem, não executa
Game.exe. **13/88 candidatos numerados; 2/20 fases aceitas.**
