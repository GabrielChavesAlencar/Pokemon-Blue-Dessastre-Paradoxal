# Paldea A03b: contrato de história de Inlet Grotto, só em fonte

A [Nintendo](https://www.nintendo.com/us/store/products/70010000053966/)
distingue Koraidon em Scarlet e Miraidon em Violet. A
[sequência do jogo lançado](https://bulbapedia.bulbagarden.net/wiki/Walkthrough:Pok%C3%A9mon_Scarlet_and_Violet/Part_2)
registra a descida de Poco Path, o sanduíche, as duas pedras, a retirada
do bando de Houndour e o resgate que termina na parte alta da falésia.
O [atlas de terreno](A03A_INLET_GROTTO_TERRENO.md) separa a boca baixa
e a saída alta; nenhum recorte do jogo ou ator oficial foi copiado.
Scarlet/Violet são as duas edições de referência, sem afirmar número
de revisão de cartucho ou detalhes de um patch.

| # | Evidência esperada na história original | Efeito no fixture de fonte |
| --- | --- | --- |
| 1 | Praia baixa de Poco Path: a criatura ferida aceita o sanduíche | Identifica a edição; nada abre. Ainda não prova uma chegada de jogador à praia. |
| 2 | Guia quebra a primeira pedra de Inlet Grotto | Libera exatamente 3 tiles da primeira barreira; câmara média alcançável. |
| 3 | Guia repele o bando de Houndour | Sem mudança de terreno ou encontro. Não é vitória ou captura do jogador. |
| 4 | Guia quebra a segunda pedra, na saída do túnel | Libera somente 3 tiles da segunda barreira; câmara alta alcançável. |
| 5 | Houndoom intercepta; a criatura salva o jogador | Sem vitória, EXP, captura, recompensa ou registro de vitória. |
| 6 | Nemona junto ao retorno na beira alta | O modelo marca elegibilidade; a saída física permanece selada e sem transferência. |

[Script](../../qa/mapid_lab/paldea_inlet_grotto_story.py) e
[especificação](../../qa/mapid_lab/paldea_inlet_grotto_story_spec.json)
são **somente fixture descartável em memória**. Cada prefixo precisa da
edição certa, fase, papel físico, resultado e hash do antecessor. Hashes
indicam integridade de um fixture, não assinatura nem prova de evento real.
Pulando fase, repetindo recibo, usando outra edição ou modificando o
resultado, o lote é recusado. Os caps de praia, retorno superior e poça
continuam fechados. Não há scripts inseridos no mapa, ator de rascunho,
batalha, partida alterada, teleporte ou save.

No perfil fonte com a paleta Kanto autorizada, a matriz 2 edições × 7
prefixos fechou os 14 ensaios em memória. O estado 0/1 preservou o
terreno fechado; o estado 2/3 removeu a primeira pedra; o estado 4–6
removeu ambas; somente o 6 marcou elegibilidade da saída alta, sem
abrir passagem. Os hashes da geometria foram idênticos entre as duas
edições; apenas a identidade de história e os recibos mudaram.

Para reproduzir sem escrever RXDATA:

```sh
PYTHONPATH=qa/mapid_lab python -c 'import json; from paldea_inlet_grotto_story import fixture_trace; print(json.dumps(fixture_trace("scarlet",4)))' > /tmp/paldea-a03-qa.json
python qa/mapid_lab/paldea_inlet_grotto_story.py --edition scarlet \
  --kanto-root /caminho/FRLG-autorizado --fixture-receipts /tmp/paldea-a03-qa.json
```

Falta trazer para o jogo real, em ordem: praia e chegada sem bypass,
cenas com os dois atores adequados quando houver fonte/arte aprovada,
gatilhos verificáveis pelo motor em vez dos recibos sintéticos, retorno
alto separado e chegada ao farol. Abertura com inicial e prova de Arven
também são tarefas de A03, fora deste lote. Não houve nova prova
Windows, nem alteração da A02, e **A03 não está concluída**.
