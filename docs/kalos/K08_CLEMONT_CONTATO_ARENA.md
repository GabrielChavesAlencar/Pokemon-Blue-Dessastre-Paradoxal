# K08 · Clemont e a MT24 no contato original

O script antes aceitava a chamada de Clemont em qualquer contato depois das quatro estações e da energia. A rodada de fonte [47520533668](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47520533668/job/145675672687), na revisão `ae04e6d2befe8c9dca5a7cc6541001eae28bf9d7`, vincula o evento #2901 à arena autoral 5153, nome `KALOS_LEADER_CLEMONT`, posição (10,4), página original e ao mesmo objeto que o jogador está encarando. Aliases baixos já usados pelo QA destacado continuam exigindo a mesma página; na faixa estendida só a arena reservada é aceita. A Usina mantém sua própria autoridade 5156/#2703.

- A energia e as quatro estações continuam pré-requisitos; mesmo número de evento na Torre não basta. Clonar os mesmos campos na sala do quiz, trocar a página pelo console da Usina ou substituir o objeto durante a fala não inicia a luta.
- Contato e estado reais são reconfirmados depois da fala e do retorno da batalha. Só uma vitória no contexto correto grava a Insígnia Voltage, local sem tocar no array nativo. Mudança de contato antes da entrega não concede MT24 à distância; o jogador pode voltar e pegar a MT original uma vez, sem revanche.
- Também passaram os contratos da ordem de acesso à Usina, galeria/Admin/Aliana, console (9 testes e 61 verificações) e os dois destinos de Fly e do táxi. O fixture antigo do console agora representa a página 5156/#2703 já exigida pelo script. Nenhum guard anterior foi relaxado.

A [demonstração Windows anterior](TORRE_PRISMA_CLEMONT_WINDOWS_QA.md) é de uma revisão histórica e não foi repetida. Essa rodada não monta portas nem declara a arena instalada ou a campanha integrada. Não altera pins, mapas, outras regiões ou saves.
