# Kalos: recompensa Toxic da Rota 14 (QA Windows independente)

Base de QA: `cc8a38aba1f9f7a46da89e3a585bed179fcdbceb`. Inventário compilado do Decades em `ff6091b23603b3298ad72a7584b02a51e1d01c0e`: `TM06` é a máquina de **Toxic**, de uso **TR** (5), consumível, bolso 9. O blob `Data/items.dat` `a95f40c9ae7e7b6616d2b2de181946a4f46fa42c` é lido e deve ficar inalterado.

A sonda leva o personagem do ponto seco original da entrada (17,27) até (21,5), em 26 passos, para acionar o evento original #3104 em (21,4). A ação em mapa descartável primeiro recusa sem a prontidão local, depois permite a entrega nativa após habilitar apenas o marcador daquele cenário e restaurar os checkpoints já testemunhados da usina e de Clemont. Exige uma unidade de `TM06`, apenas a flag original, diálogo de máquina e bolso corretos, repetição sem efeitos e retorno seco de 26 passos. Nenhum dos 124 tiles de água é modificado pela sonda de rota além da composição previamente verificada da paleta no ambiente descartável.

O teste não ensina Toxic nem modifica itens, política regional, outras mecânicas ou progresso do jogo real. Não monta treinadores, Trevor ou a Fábrica, nem usa Android ou saves pessoais. O resultado nativo pendente só será confirmado mediante o marcador exato:

`KALOS_WINDOWS_R14_TOXIC_NATIVE_OK:ORIGINAL_GIFT_COLD_DENIAL_STOCK_TOXIC_TR_ONCE_DRY_RETURN`
