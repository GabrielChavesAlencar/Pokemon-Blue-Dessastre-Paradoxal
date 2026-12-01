# Rota 17: portão leste de Dendemille no motor (QA isolado)

A prova original [Posto ↔ Trilha Baixa](./R17_PROVA_NATIVA_TRILHA_SECA.md)
passou no [runner 46571345045](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/46571345045).
Esta ampliação reutiliza a mesma compilação descartável do produto
`e53a9b9f2ec1b9c222133f79efc2a7e525b4cb75` e mantém o teste anterior.
Nenhum arquivo de jogo, ID, registro central ou receita de distribuição muda.

A segunda cópia usa a praça autoral de Dendemille (35×25) e as posições
exatas do construtor: praça (33,17) → toque (34,17) → posto (1,13);
posto (1,13) → toque (0,13) → praça (33,17). Fachadas mantêm os slots
originais observados no mapa Pallet do doador Kanto role 5; acessos fora do
escopo (R15, Centro, Casa de Golpes) permanecem fechados na cópia.
A posição temporária 299 só é usada se ausente do índice e da pasta da
**mesma base verificada**, nunca como reserva de produção. As posições
297/298 continuam sendo Posto e Trilha. A entrada leste do Posto, a
geometria da trilha e os arquivos da primeira prova permanecem intactos.

O comando nativo 111 usa a condição real do evento de R17. A cena do jogo
processa o toque e deve impedir três tentativas (sem recibos, sem os
requisitos de Frost, depois das três vitórias mas sem resgate). Deve
transferir uma vez após preencher o estado exigido e permitir voltar
quando o portão fica fechado novamente. Os predicados reais de R17 e Frost
são executados; o estado anterior de Dendemille e os resultados de
batalha/resgate são preparados em memória, **não** jogados. Só o diálogo
modal de recusa é capturado, sem substituir o interpretador ou a transferência.
Recibos e perfil existem estritamente dentro da cópia do runner hospedado.

Aceite: `KALOS_R17_DENDEMILLE_GUARD_OK:3_DENIED_1_FORWARD_1_RETURN`.
Localmente passaram a serialização/decodificação dos dois mapas no tileset
real, verificação dos opcodes/argumentos RMXP, inspeção das máscaras e
sintaxe Python, Ruby e YAML. O aceite do motor requer o GitHub Actions.
Não cobre campanha nem testes Android, não monta a região, não testa saves,
não habilita montaria/neve/Anistar e não publica nenhum arquivo.
