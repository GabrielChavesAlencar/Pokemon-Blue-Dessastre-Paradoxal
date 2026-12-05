# A03o · Uma única cena física por vez, com rollback

O ensaio nativo da [casa 8027](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47508015820)
comprovou 106 passos e quatro toques no chão. Não comprovou diálogo. A03o
acrescenta ao [A03n](A03N_PROLOGO_FISICO_CENAS_QA.md) um controlador para armar
**apenas a próxima página de ação** na sessão descartável. O jogador tem de
estar fisicamente diante do evento certo, sem outro intérprete, pelo
caminho original da casa. O método nativo de Action à frente seleciona
o evento; o controlador não chama o diálogo do NPC diretamente.

A operação verifica o intérprete proprietário, o mapa, o evento, a direção,
a única chave de sessão e as portas frias. Somente depois de voltar à página
fria original e confirmar que os dados protegidos não mudaram é que a ordem
efêmera avança. Se a página não abrir, outro evento estiver executando,
o diálogo falhar ou houver uma mutação não prevista, não avança. O
`ensure` remove só a chave do próprio evento e devolve sua página fria.
Apenas um intérprete pertencente a esse evento pode receber o encerramento
nativo de limpeza. Uma mudança detectada na equipe, região, dinheiro,
bag, badge, ponto de cura, mapa ou flags inutiliza a sessão de QA.

Os seis trechos do motor usados foram lidos no Decades fixado
`ff6091b23603b3298ad72a7584b02a51e1d01c0e` e têm SHA-256 auditados. O
pré-teste Linux verifica pin/assinaturas, condições de oclusão de página,
ordem e rollback com um dublê de portas, não um Game.exe real. O código
não é carregado por um perfil ativo. Antes de correr no Windows, o
bootstrap terá de autenticar as seis seções do runtime, carregar os mapas
isolados do A03n, provar os charsets provisórios e dirigir o botão para
encerrar o diálogo. A primeira cena real (Mãe na cozinha; Action, sem
efeitos) é o alvo mínimo. A mesa Action, Clavell, a concessão física e a
prova de dono/retorno não são declaradas prontas. Nenhum menu novo,
inicial, save, owner, checkpoint, ligação ou produção alterados.
