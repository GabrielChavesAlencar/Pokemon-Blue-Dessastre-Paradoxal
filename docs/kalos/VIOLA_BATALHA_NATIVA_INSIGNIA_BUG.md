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
correto, sem desligar ou alterar as regras compartilhadas. A própria
cena gráfica criada pelo motor recebe apenas entradas roteirizadas:
escolher Lutar/Thunderbolt, recusar trocas opcionais e exibir diálogos
pausados com a temporização nativa. O algoritmo real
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

Os [ensaios anteriores](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/46594433522)
confirmaram o elenco original e o efetivo, mas a cena sem visuais não
oferecia as rotinas que os plugins exigem: boneco de Substitute no
send-out e encerramento de fala no trigger legítimo de Intimidate.
Em vez de substituir métodos do DBK, este teste mantém integralmente
a cena que o produto criou, suas animações e seus métodos de troca de
sprites e fala. Só estende uma instância da batalha de Viola; continua
a não afirmar que o jogador validou a interface.

A sintaxe, o Marshal do evento com doador oficial Kanto role 7 e a
equivalência literal do PBS passaram localmente. O comprovante
`KALOS_VIOLA_NATIVE_BATTLE_OK:2_FOES_BUG_ONCE_TM83_REFUSED`
depende do Game.exe em Actions. Não testa o equilíbrio, interface,
Áudio, R04, seletores de campanha, Android, saves ou publicação.
