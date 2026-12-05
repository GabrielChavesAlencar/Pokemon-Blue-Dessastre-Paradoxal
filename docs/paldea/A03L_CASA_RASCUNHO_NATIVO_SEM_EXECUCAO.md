# A03l · Rascunho nativo chamável para a casa em 8027 ↔ 8000

O [A03k](A03K_APROXIMACOES_RECIPROCAS_CASA_8027.md) comprovou 106 passos
estáticos e quatro barreiras fechadas. No rascunho A03l, todo evento
continua frio em disco; cada Player Touch só fica autorizado durante
a respectiva perna do ensaio descartável, que restaura a barreira e
a chave efêmera antes da transferência pelo comando 201. São duas ações
na escada do mesmo mapa e duas entradas/saídas para Cabo Poco. Colisão
e fachada 1994 são preservadas nos bytes originais.

O bootstrap chama o mesmo observador de regravação legítima de
**Map300** de A04ab, com os mesmos hashes e os marcadores de pré-compilação
Kanto. O perfil do compilador e o do renderizador são descartáveis e
distintos. Depois de provar os 385 mapas do Kanto+Decades, monta apenas
8000/8027, nova cópia em memória do índice do scratch, e roteiro. Preserva
os 385 mapas e entradas, conexões, paletas e PBS, e não aceita arquivo de
save. O posicionado pelo bootstrap em 8027(9,6) é só uma semente para
conferir a caminhada; o dono resultante do início nativo de QA não muda.
Isso não atesta início oficial Paldea, fallback, checkpoint ou combate.

**Não executado no Windows.** O arquivo em
`qa/mapid_lab/paldea_a03l_player_home_native_workflow_draft.yml`
fica fora dos workflows ativos. Só o coordenador do slot pode copiá-lo
para `.github/workflows/mapid-lab-paldea-a03l-player-home-native.yml`
na branch exata `qa/mapid-paldea-a03l-player-home-native-draft`. O script admite só a
área de trabalho de QA e o runner Windows hospedado desse repositório.
Ao disparar, o teste só passa com o marcador do Game.exe depois de
106 passos, 4 transferências, 6 recusas frias e 0 saves. Linux verifica
o gerador, o encaixe do bootstrap e a sintaxe Ruby; não concede evidência
nativa nem reclassifica o estado da campanha.
