# Batalha nativa de Viola e Insígnia Bug (QA Windows isolado)

O passo reutiliza o comprovante do mapa do Ginásio de Santalune e
monta o evento autoral 211, em (11,2), com os
[trainers originais da abertura](../../scripts/regions/kalos_opening_battle_data.py).
A inclusão separada de trainer PBS não gera tabela de encontros nem
precisa atribuir ID: os bytes produzidos pelo construtor completo
permanecem idênticos. Jogo principal, outros mapas e receita não mudam.
O motor compila TrainerTypes e Trainers com fontes existentes +
payload oficial autoral somente na instância descartável.

A ação física do NPC em (11,3) deve ser recusada sem o marcador
de prontidão. Com requisitos anteriores dados em memória e
um Pikachu de teste nível 100, o evento [real](../../scripts/regions/KalosOpeningBattle.rb)
deve iniciar TrainerBattle. O testemunho do carregador nativo exige
a identidade exata de Viola e Surskit 10 / Vivillon 12 antes da
progressão. A luta usa o nível Inicial do projeto; as alterações de
nível/evolução do motor continuam ativadas conforme a configuração
da campanha. Só são aceitas espécies vivas da família de cada rival
correto, sem desligar ou alterar as regras compartilhadas. A cena de depuração sem visuais do próprio Essentials
somente informa comandos: escolher Lutar/Thunderbolt. O algoritmo real
decide o acerto, dano, turnos, derrota e resultado; o recibo exige os
oponentes inicialmente vivos, ambos a zero HP ao final, ≥2 movimentos
registrados e decisão nativa 1. Não há substituto para TrainerBattle,
resultado sintético de vitória, alteração de HP do adversário ou
desvio Ctrl/debug. A condição de progresso deve conceder Bug uma vez.
Repetir a ação não pode repetir luta ou insígnia.

O [PBS da edição Decades fixada](https://github.com/HazyCrazy/Pokemon-Decades/blob/ff6091b23603b3298ad72a7584b02a51e1d01c0e/PBS/items.txt)
define TM83 como Bulldoze. O teste exige confirmação no registro
compilado da cópia, não só no texto. A rotina correta de Viola deve
recusá-la como prêmio de Infestation e não marcar o presente.
Não retargetar TM83 globalmente; uma solução futura precisa de um item
regional autorizado (ou instância compatível verificada). Não se declara
a TM pronta.

No [ensaio de referência](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/46592448708),
o carregador confirmou a equipe autoral; a equipe efetiva observada foi
Masquerain nível 70 (183 HP) e Vivillon nível 70 (199 HP), ainda com decisão
0 antes da luta. A cena de depuração falhou ao chamar a apresentação
do boneco de Substitute. Na [fonte DBK fixada](https://github.com/HazyCrazy/Pokemon-Decades/blob/ff6091b23603b3298ad72a7584b02a51e1d01c0e/Plugins/%5BDBK_009%5D%20Animated%20Pokemon%20System/%5B007%5D%20Substitute%20Doll.rb),
os dois métodos chamados só mexem em sprites e animação; o motor
mantém as chamadas de entrada, golpes, HP e resultado. O adaptador
headless ignora somente a apresentação do boneco que não existe nessa
cena; não intercepta efeitos ou TrainerBattle.

A sintaxe, o Marshal do evento com doador oficial Kanto role 7 e a
equivalência literal do PBS passaram localmente. O comprovante
`KALOS_VIOLA_NATIVE_BATTLE_OK:2_FOES_BUG_ONCE_TM83_REFUSED`
depende do Game.exe em Actions. Não testa o equilíbrio, interface,
Áudio, R04, seletores de campanha, Android, saves ou publicação.
