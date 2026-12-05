# A04ad · Quem pode registrar o ponto de retorno de Paldea?

**Somente contrato de fonte.** A [execução descartável A04ac](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47494254130/job/145593684287)
chegou ao balcão, mas recusou a assinatura de `pbStartOver` **antes** de
chamar o blackout. Não observou nem um retorno nem defeito no save.
Não se deve contornar esse resultado chamando alias, `super_method` ou
a rotina stock por fora do fluxo normal.

A ordem real esperada vem dos arquivos do piloto Kanto: o `Compiler.main`
de Blue instala `BlueRegionalRespawn::NativeCheckpoints` depois que
os plugins carregam. O [Following Pokémon EX no Decades fixado](https://github.com/HazyCrazy/Pokemon-Decades/blob/ff6091b23603b3298ad72a7584b02a51e1d01c0e/Plugins/Following%20Pokemon%20EX/New%20Event%20Type/Misc.rb)
envolve o blackout para manter seu estado de seguidores e delega ao Essentials.
A verificação de região também precisa ficar ativa. O piloto Kanto cria
`current=KANTO`; seu caminho nativo não reconhece o mapa 8001 como um
centro Kanto nem considera Paldea proprietário. Pelas condições de fonte,
um checkpoint estrangeiro sem dono Kanto cairia no Centro de Viridian,
**282 (7,8,S)** nesse remapeamento (fonte 11), não em Los Platos.
Essa é a previsão derivada do código; não uma execução observada no A04ac.

| Origem | Requisito futuro no motor |
|---|---|
| Save anterior de Kanto | Preservar o ponto e o retorno nativos aprovados em Kanto, inclusive quando o save legado ainda não tem dono anotado; não reclassificar ou regravar o save. Não tocar no fallback Kanto 282. |
| Nova jornada em Paldea | Prova de início regional do motor, `initial/current=PALDEA` genuínos e bundle montado com dono conhecido. Um nome no portal, mapa reservado, spawn de teste ou bandeira avulsa não autoriza. |
| Visitante/viagem | Confirmar a transferência regional pelo evento dono e o novo `current` do motor. Preservar separadamente o ponto anterior estrangeiro; não herdar prev. checkpoint apenas por possuir itens ou aparecer dentro do mapa. |
| Curadora de Los Platos | **8001 (27,11,N)** é o piso do jogador, não o balcão. Evento **201** no balcão **(27,10)**, tile vermelho **1430**, sprite `NPC_SV_Nurse` e intérprete dono com Action real, aceitação da cura e prova da compilação. Recusar/atravessar não registra. Deve ser possível sair pelo piso (27,12) sem retrigger. |
| Antes de registrar neste mapa | Manter um registro Paldea previamente provado e ainda válido; senão usar apenas fallback Paldea autenticado e aprovado no perfil certo. **Não existe fallback de Paldea aprovado atualmente.** Sem ponto seguro, bloquear a promoção/região; não inventar um destino externo ou acionar o Centro em área inacessível. |

A propriedade, os dados compilados do Centro, o índice/mapa instalado,
sprites e caminhos ainda precisam ser integrados de verdade. Quando existir
uma build Paldea com dono, o próximo ensaio de motor deve acionar a cadeia
completa num perfil descartável e mapear o comportamento com Kanto legado,
partida Paldea, visitante recém-chegado, recusa, aceite, ponto de volta
inacessível e fallback real. Verificar mapa/posição/direção, cura exatamente
uma vez, seguidores e ausência de saves; só então discutir publicação.
Não substituir a guarda existente, não liberar sul/oeste/leste por esta métrica
e manter A05a como contrato separado.

Os testes Linux abaixo classificam **hipóteses** e conferem as reservas atuais,
não criam checkpoints nem autorizam execução. No registro atual Paldea está
`planned`; não há implementação regional nesta rodada. **12/88** terrenos-fonte,
**2/20** fases aceitas.
