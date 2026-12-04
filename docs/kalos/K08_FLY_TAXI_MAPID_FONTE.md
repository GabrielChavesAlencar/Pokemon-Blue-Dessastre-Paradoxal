# Kalos · descritores MapID altos de Fly e táxi (auditoria de fonte)

[GitHub Actions 47319550906](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47319550906) · [revisão testada](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/commit/e7450cec04e13e3b28771c2ed25421f469843987)

Os dois validadores diziam aceitar bindings calculados da autoria, mas recusavam todos os números acima de 999. O CI passou ao gerador de descritores os [ID e papéis reais do inventário MapID fixado](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/b6315916340adb316231dd5329596bcc50d4bfe5/qa/mapid_lab/kalos_lab_candidate.json), usando os geradores da geometria já existente neste ramo, sem binários nem link de campanha. Resultado:

| Uso | IDs e posição de chegada aceitos no perfil MapID |
| --- | --- |
| Fly · Shalour | mapa **5140**, **(26,7)**, visita no Centro **5034** pelo evento de enfermeira |
| Fly · Coumarine Alta | mapa **5037**, **(23,9)**, visita no Centro **5038** pelo evento de enfermeira |
| Táxi Lumiose Sul → Norte | **5099 → 5097**, **(21,27)** |
| Táxi Lumiose Norte → Sul | **5097 → 5099**, **(21,1)** |

**Correção:** aceita somente esses conjuntos/descritores exatos no formato alto; não aceita mapa alternativo, coordenadas mudadas ou conjunto misto. Não se adicionaram destinos, nem criaram marcadores de prontidão ou bindings de instalação. Perfis legados formados só por IDs baixos conservam sua regra original. Nas visitas altas, a enfermeira precisa ser o evento correto do Centro. O táxi alto exige o ponto correspondente; cenário, ficha, energia e trajeto são reconferidos após o diálogo e antes de cobrar/transferir. Os testes de cancelamento, contato errado, alteração do descritor e apagão durante a confirmação não cobraram tarifa.

A prova gera descritores Ruby a partir de fonte e metadados, simula apenas os objetos necessários e proíbe qualquer tentativa de transferência no ensaio. Fly segue exigindo sua prontidão, política opt-in, PLANT, a MO registrada, Pokémons aptos, visita e mapa externo nativo. Táxi segue dependendo da energia e do ponto certo. Nenhuma viagem, instalação, batalha, save ou ativação de mapa comprovada.
