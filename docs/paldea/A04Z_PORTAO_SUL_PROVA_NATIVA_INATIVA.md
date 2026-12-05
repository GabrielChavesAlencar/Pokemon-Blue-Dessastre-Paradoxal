# A04z · Prova nativa do portão sul (rascunho de QA, inativa)

Fixture restrita ao branch `qa/mapid-paldea-a04z-south-gate-proof`, ao runner Windows hospedado do repositório e a um perfil descartável. O YAML Windows está em `qa/mapid_lab/paldea_a04z_mesagoza_south_native_workflow_draft.yml`, **fora de .github/workflows**. O push roda somente revisão leve fonte/Ruby/Python. Nenhuma alteração promove Paldea, mapa do instalador, site, Android, save real ou produção.

A montagem inicial conserva os dois RXDATA e o rival A04n, redigindo apenas um evento extra de QA em cada mapa (evento 301 no cap sul). Cada evento tem página fria inerte e cap fisicamente bloqueado. A página quente mantém a autorização separada do interruptor D temporário: só atende a um Player Touch real, no dono certo, na coordenada exata e olhando para o sentido esperado, durante a única perna autorizada pelo comprovante volátil do confronto. Usa o comando nativo 201 dentro de uma condição, nunca salto direto do jogador. O arquivo permanece selado antes/depois, nem uma abertura de cap é gravada. Contenção no retorno: retirar a flag temporária, repor o bloqueio e confirmar que uma terceira tentativa continua negada. Oeste, leste e Academia ficam fechados.

A prova espera partida legítima de Fuecoco com vitória ou Quaxly com derrota real sem blackout, um rival por caso, Pawmi com Tera Elétrico, revisita sem dobrar duelo, duas travessias físicas por caso e nenhum save. Exige carteira, alforje, time e respawn inalterados pelas travessias, e toda a base de mapas compilados preservada. O gatilho A04n continua habilitado somente no contexto aprovado dos testes nativos da história, sem substituir o resultado. O ramo nativo nunca substitui o instalador nem autoriza liberar uma passagem em produção.

| Perna | Gatilho físico | Chegada afastada do cap |
| --- | --- | --- |
| 8012 → 8002 | (28,1) a norte para (28,0) | (26,42), norte |
| 8002 → 8012 | (26,42) a sul para (26,43) | (28,1), sul |

**Quando a vaga Windows ficar livre:** o controlador deve copiar o rascunho para `.github/workflows/mapid-lab-paldea-a04z-mesagoza-south-native.yml` no branch exclusivo, verificar conclusão do run específico e exigir o marcador `MAPID_PALDEA_A04Z_MESAGOZA_SOUTH_NATIVE_WIN_LOSS_ROUNDTRIP_OK`, receipt com decisões [1,2], 4 transferências e 0 saves/links instalados. Não copiar para main. Até então não há confirmação de motor e A04 continua incompleta.

Os testes de fonte verificam os pares fechados de A04y, a página fria, a condição com destino exato na quente, ausência de eventos substituídos, mapas imutáveis, e o formato do comprovante. O relógio, as ações de direção e o verdadeiro comando de movimento só podem ser confirmados pela rodada Windows.
