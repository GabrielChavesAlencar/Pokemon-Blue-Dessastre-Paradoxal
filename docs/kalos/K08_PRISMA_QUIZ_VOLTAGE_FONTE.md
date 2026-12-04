# K08 · Prisma, quatro estações e Clemont: prova de fonte

[GitHub Actions 47314787871](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47314787871) · [revisão testada](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/commit/b25a317de83b7784adbaa35f7ad56aadaef01348)

- **Correção:** cada pergunta precisa do respectivo evento de Bonnie, conforme o gerador, e da vitória na estação anterior. O código reconfirma o contato exato, o estado regional, a energia e a sequência após o menu e após a batalha. Mudar de contato, retirar o pré-requisito ou reabrir o evento durante a interação não credita a estação.
- As **4** estações recorrem aos **12** oponentes existentes no PBS. As respostas do código foram preservadas. Nas oito escolhas incorretas, vencer a batalha não libera a estação seguinte, e repetir a mesma escolha incorreta não repete a luta. Resposta correta sem vitória também não libera nada.
- Com a energia apagada, nenhuma estação ou arena abre. Com as quatro vitórias corretas, a arena abre, mas VOLTAGE exige vencer Clemont. O recibo é local a Kalos e não muda as insígnias nativas. O teste confirma a TM24 para Thunderbolt uma vez, com recuperação após falta de espaço e sem revanche.

Contato, transmissão, retorno de batalha e bolsa são modelados em Ruby, com funções reais das regras e registro. A [prova nativa anterior](TORRE_PRISMA_CLEMONT_WINDOWS_QA.md) não foi reexecutada. A rodada não montou mapas, não atravessou Lumiose e não muda a quantidade de mapas jogáveis ou fases aceitas no motor.
