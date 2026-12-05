# A04ac · Los Platos: prova do ponto de retorno, estacionada

O [A04ab passou](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47493210425/job/145590398192)
(duas caminhadas de 92 passos, quatro toques na porta, seis recusas e nenhum save).
Isso não verifica respawn nem a escola. Este passo não repete a Academia: no
[mesmo corredor nativo A04r](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47383173352),
primeiro confirma o combate real, ida/volta e escolha da curadora autêntica. Só
quando a recusa e a aceitação tiverem sido observadas no mesmo perfil, o próprio
teste chama o método original de registro no piso já conferido **8001 (27,11, N)**.
A curadora #201 em (27,10) continua idêntica, sem registro automático.

O roteiro sai por **16 passos + o Player Touch verdadeiro** `8001 (21,1)→(21,0)`
para **8012 (36,27, N)**. Desmaiar temporariamente o Fuecoco e zerar os PP de um golpe
nessa cópia é só preparação explícita do caso: não existe segundo oponente,
derrota real com blackout nem regra inventada. A seguir, chamar o fluxo original
`pbStartOver` do Decades fixado. O próprio motor deve registrar **um** blackout,
curar HP e PP, retornar a (27,11) olhando para o balcão e permitir dois passos
sem ativação automática. Registro de volta, time, bolsa, dinheiro e dados de
região são conferidos; a pasta descartável deve permanecer vazia.

Os dois scripts do motor, `Overworld` e `Overworld_MapTransitionAnims`, passam
por hashes exatos do Decades rev `ff6091b23603b3298ad72a7584b02a51e1d01c0e`,
além do dono e assinatura dos métodos no perfil. **Não é prova da política
regional do jogo:** quando presente, o teste identifica o wrapper
`BlueRegionalRespawn::NativeCheckpoints` e invoca exclusivamente sua
implementação original no ensaio. Não altera a classe, não injeta um estado
Paldea falso e não liga fallback regional antigo. A implementação de produção
ainda não inclui Paldea e só deverá registrar o ponto a partir de uma curadora
autorizada em uma campanha integrada; casos de checkpoints estrangeiros,
visita versus jornada e saves descartáveis de continuação permanecem pendentes.
Oeste/leste e a Caça ao Tesouro continuam fechados (A05 separado).

**Para executar quando a vaga Windows estiver livre:** no ramo
`qa/mapid-paldea-a04ac-los-platos-stock-respawn`, copiar `qa/mapid_lab/paldea_a04ac_los_platos_respawn_native_workflow_draft.yml`
para `.github/workflows/mapid-lab-paldea-a04ac-respawn-native.yml`.
O driver inclui `--los-platos-stock-respawn-only` apenas para este runner
hospedado do repositório. Exigir `MAPID_PALDEA_A04AC_LOS_PLATOS_STOCK_RESPAWN_OK`
e subir só o JSON, sem pacote, Codex, PC ou saves reais. Até passar no motor,
não usar a palavra “validado” para respawn. Nenhuma reserva nova, **12/88**
terrenos-fonte e **2/20** fases aceitas permanecem.
