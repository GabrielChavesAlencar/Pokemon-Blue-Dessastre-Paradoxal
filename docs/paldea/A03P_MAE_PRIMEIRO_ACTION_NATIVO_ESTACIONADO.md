# A03p · Primeiro Action da mãe, rascunho Windows estacionado

O alvo é **somente** a mãe na cozinha, evento 451 na Casa do Jogador
8027. Emprega o mesmo bootstrap Map300/385 mapas autenticados de A03l.
Preserva mapa/índice, eventos de escadas 401–403 e o exterior de Cabo Poco.
Verifica os bytes instalados de `FRLG_Pilot_NPC 28.png` pelo SHA do PNG da
mãe de Pallet já autenticado; é um substituto visual, não o sprite oficial
de Paldea. Nenhum Clavell, recepção externa, inicial, objeto ou outro
contato aparece ou pode ser ativado nesse primeiro ensaio.

Começa da posição de inspeção 8027(9,6), nunca do título como Paldea.
Confere 20 passos na parte de cima, recusa da escada fria, um Player Touch
e comando 201 já exercitados por A03l para o térreo, segunda recusa fria,
e 9 passos para 8027(22,9), virando para o norte. Uma ação em página fria
deve falhar antes e depois. Só o evento esperado ganha a chave efêmera
C enquanto o intérprete nativo a executa, e o controlador de A03o
a retira e restaura a página ao terminar. A sessão rejeita replay e a
segunda cena mesmo depois do primeiro contato.

O probe confere o SHA da seção `Messages` do runtime Decades, seis
seções de Action, e as localizações de origem em runtime antes de instalar
a instrumentação. O fechamento automatizado emite um **único Use** somente
na consulta de botão do `pbMessageDisplay` original linha 641, depois que
o texto inteiro aparece, sem pular letra, pausar, selecionar menu ou enviar
Back. A janela e a autorização ficam escopadas ao intérprete, mapa e pose
da mãe. A cena termina com a mesma equipe, bolsa, dinheiro, progressão,
flags, checkpoint e nenhum save.

**Windows ainda não disparado.** Quando o coordenador liberar o slot,
copiar `qa/mapid_lab/paldea_a03p_first_mom_native_workflow_draft.yml` para
`.github/workflows/mapid-lab-paldea-a03p-first-mom-native.yml` na branch
`qa/mapid-paldea-a03p-first-mom-native-draft`. A chamada explicita `--first-mom` e uma
receita excluída de produção. O marcador nativo só vale com 29 passos,
1 escada, 2 recusas, exatamente 1 diálogo/Use e zero mutações ou saves.
O Linux confere o delta de página, nonce, rollback e limite do botão em
dublês; não roda Game.exe nem concede início regional, dono ou retorno de
Paldea.
