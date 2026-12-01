# Pós-Viola: de Santalune ao Laboratório do Professor Sycamore

A Rota 4 (Caminho dos Jardins), a Avenida Sul de Lumiose e a recepção do
Laboratório já possuem geometria autoral no
[`kalos_post_viola.py`](../../scripts/regions/kalos_post_viola.py).
O script [`KalosPostViola.rb`](../../scripts/regions/KalosPostViola.rb)
exige a insígnia **BUG de Kalos** só na ida Santalune → Rota 4. Nem a
carta nem uma insígnia de outra região satisfazem o portão. O retorno
dispensa a insígnia e a abertura não monta o norte de Lumiose, a Rota 5,
a Torre, a batalha do Professor ou a segunda escolha de parceiro.

`.github/workflows/kalos-r04-lumiose-native.yml` é um workflow dedicado.
Ele remonta no runner Windows hospedado a mesma versão publicada,
fixada por SHA e sem enviar jogo ou conteúdo de terceiros. Não repete
a bateria de QA de R17/provas anteriores. Reusa a fonte dos doadores
Kanto já instalados (donos 5 e 7, incluindo gráficos, passabilidade,
priority, terrain tags e autotiles) e o observador de batalha nativa
de Viola já provado neste produto. A saída testa um ramo em uma cópia
privada; os catorze aliases temporários exigem base, índice e arquivos
físicos coerentes. O original e seus mapas são protegidos por hash.

## Prova

- A montagem estrutural leu os 14 mapas autorais e confirmou 26
  transições recíprocas (duas direções de treze ligações), sem IDs
  definitivos. Os doadores originais produzem 274 passos planejados e
  8 travessias no percurso deste ensaio.
- O único posicionamento de QA é na praça de Santalune. A carta já
  entregue e um Pokémon de teste satisfazem a parte anterior da
  jornada. Nenhum código de teste injeta a insígnia nem grava que a
  líder foi vencida. Primeiro tenta a saída por caminhada e recebe
  a negativa. Depois segue a pé ao ginásio, dispara o evento real,
  derrota os dois oponentes genuínos e recebe a insígnia pelo motor.
- Na mesma sessão, o portão abre. A prova caminha e retorna por R04,
  Avenida Sul e Laboratório, falando com Dexio e a recepção. Tenta
  acionar o evento já escrito do Professor, que não pode conceder
  batalha/recompensa sem seu próprio ciclo de prontidão, e testa
  colisão física dos limites ao norte de Lumiose e a Rota 5. Encontros
  aleatórios ficam desativados para isolar o percurso.
- O marcador esperado no Game.exe é
  `KALOS_R04_LUMIOSE_NATIVE_OK:VIOLA_BUG_8_TRANSFERS_LAB_FUTURE_GATES_CLOSED`.
  Até o Actions passar, os resultados locais são apenas estruturais.
  Não confirma redeploy, campanha integrada de usuário, rebalanceamento
  da equipe da líder, MT Infestation, combate contra Sycamore, Android,
  saves, viagem regional ou publicação. Nenhuma mudança de produção.
