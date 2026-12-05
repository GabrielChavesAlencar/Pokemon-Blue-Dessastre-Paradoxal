# K05 · Grant: contato, vitória e entrega da MT

O [gerador](../../scripts/regions/kalos_cyllage.py) instala Grant no evento 905, em (12,3), dentro do [ginásio de Cyllage 5057](../../qa/kalos_campaign/k05_cyllage_mapid_slice.json). A regra agora só aceita a página ativa desse contato. Lugar errado ou mudança de mapa, ator, posição, estado regional ou página durante a conversa impede a batalha ou impede registrar uma vitória deslocada. O caminho de Rota 10 continua dependente de CLIFF local. Depois da vitória legítima, perda de espaço na Bolsa não remove a insígnia nem exige revanche; a MT39 legítima só entra uma vez.

O teste é de fonte: usa callbacks reais e modela os resultados do motor. Preserva a prova de Strength/Rota 10 existente; não confirma nova batalha, travessia ou mapa jogável. Nenhum novo ID ou publicação.
