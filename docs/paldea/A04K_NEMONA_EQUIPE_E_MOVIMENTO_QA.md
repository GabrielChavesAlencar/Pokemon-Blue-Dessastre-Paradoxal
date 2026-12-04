# A04k: movimento e equipe de Nemona, sem ligar o portão

O gerador devolve dois eventos RPG Maker **somente em memória** e
confere que o mapa `8012` manteve os mesmos bytes de terreno, metadados
e posições auditadas. O ator usa o sprite [já autenticado](A04I_NEMONA_PROCEDENCIA_E_POSES.md);
um marcador separado pode ser tocado em (28,2). As únicas ações
geradas são aproximar Nemona dois passos, esperar, virar o jogador para
ela e esperar. O compilador do jogo não recebeu o mapa. O trecho segue
os [comandos do motor v21.1](https://github.com/Maruno17/pokemon-essentials/blob/v21.1/Data/Scripts/003_Game%20processing/004_Interpreter_Commands.rb):
209 para movimento e 210 para aguardar. Não há transferência,
script de batalha, marca de missão, save, item ou condição mutável.
A repetição da cena precisa de bloqueio real antes de instalar.

A equipe mantém [os três casos de inicial](A04H_NEMONA_SEGUNDA_LUTA_FONTE.md),
os golpes, a habilidade por nome, nível, ausência de itens e Tera
Elétrico do Pawmi. Encontramos um bloqueio de compatibilidade:
o [PBS de origem de Decades](https://github.com/HazyCrazy/Pokemon-Decades/blob/ff6091b23603b3298ad72a7584b02a51e1d01c0e/PBS/pokemon_base_Gen_9_Pack.txt)
traz Moxie, Protean, Unaware e Iron Fist como habilidades comuns da
base modificada, não a seleção original de Quaxly, Sprigatito, Fuecoco
e Pawmi. Por isso o gerador mantém habilidades por nome e **não escreve
índice numérico nem PBS de produção**. O futuro teste nativo precisa ler
as definições realmente compiladas após a restauração oficial, conferir
cada habilidade e golpe e resolver o índice correto sem alterar a base
compartilhada.

A estrutura de recibo prevê uma batalha e pelo menos um turno real,
resultado binário nativo (vitória 1 ou derrota 2), sem blackout,
repetição, decisão artificial ou saves. Deve testemunhar a Tera do
Pawmi quando ele entrar; se a derrota vier antes, a ausência de Tera é
válida. O [motor v21.1](https://github.com/Maruno17/pokemon-essentials/blob/v21.1/Data/Scripts/011_Battle/001_Battle/001_Battle.rb)
define esses resultados. Os testes aceitam ambos os formatos e
recusam fuga, empate, recibo fora da sessão, troca da equipe e
porta aberta, mas **não executam combate nem emitem recibo real**.
Próxima prova: confirmar o perfil oficial compilado, observar os dois
resultados e testar a revisita. O portão continua fechado e A04 aberta.
