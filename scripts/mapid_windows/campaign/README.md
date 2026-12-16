# Campanha no candidato MapID Windows

O perfil descartável de 15/12 tem 1.028 mapas, 379 referências e dois recibos. O jogo, os saves, os recursos gráficos e de áudio e os pacotes de origem são locais. Os arquivos em runtime registram os módulos Ruby desse perfil. Os JSONs descrevem os deltas, com hashes de entrada e saída. Não copie dados de um jogo para outro.

Na raiz do checkout, use Python 3.11+, Pillow, PYTHONPATH com a raiz e scripts/regions, e MAPID_WORK apontando para a pasta local de artefatos. Essa pasta inclui as fontes QA dos commits 22d48a9d e cdee73ff, os recibos, o executor ruby.py com a DLL local e o candidato em dot-windows-campaign-witness-20261215/candidate.

- Execute `python -m unittest discover -s tests -p test_mapid_windows_paldea_layout.py` para conferir as combinações aceitas de MapIDs.
- Execute `python -m scripts.mapid_windows.audit_regional_candidate CAMINHO_DO_CANDIDATO` para conferir uma pasta montada.
- Os construtores de Kitakami geram deltas para as revisões de entrada correspondentes. Aplicam-se em ordem de história, a partir do leste. Os testes Ruby usam personagens e resultados de batalha simulados.
- O construtor kofu/build.py exige a revisão de 1.025 mapas, a pasta dot-kofu-source-proof-20261215, os ZIPs 16919072549 e 16922514507 e o pacote de artes identificado no código. Recusa reutilizar uma pasta de saída. Use o modo rehearse de kofu/mount.py antes de mount. O modo rollback exige o estado exato após a montagem. Para um candidato já montado, execute apenas kofu/test.py mounted e a auditoria.
- O acesso externo a Kofu, a confirmação do áudio de exploração e a jogabilidade integral são pendências desse perfil. Nenhum comando desta pasta publica instalador.

## Continuidade da Máscara Verde e enseada

Com MAPID_WORK definido, execute `python -m scripts.mapid_windows.campaign.trip`. Os 58 eventos são lidos dos mapas reais e chamados em sequência em dois perfis. Verificam-se pisos, diálogos, posições, estado, retorno, captura e o bloqueio do Instituto Blueberry. O jogador, a bolsa e as respostas de combate são simulados. Esta verificação não inicia o Game.exe.

O comando `python -m scripts.mapid_windows.campaign.cove test` usa as funções do prólogo instalado e a implementação da Liga em cdee73ff. O modo install acrescenta o módulo ao candidato de 1.028 mapas com preimagem conferida. O modo rollback restaura o carregador anterior, antes de desfazer Kofu. A presença do módulo não certifica que a Liga esteja montada. Ele mantém o segundo encontro fechado até o provedor da Liga confirmar a vitória local, os oito ginásios e os cinco pagamentos.

O vínculo da primeira visita usa o 8028 existente e as páginas de edição A e B. O segundo encontro na mesma enseada exige o retorno ao ponto (11,58) de frente para o evento 6. A captura nativa da espécie oposta deixa a montaria original e suas habilidades intactas.

## Ligação da Província Oeste 1

A etapa west acrescenta o 8018 ao perfil com a enseada e habilita o caminho de Cortondo até Kofu. Na pasta dot-west-one-windows-20261216 dentro de MAPID_WORK, west.png, cortondo.png e cave.png são as imagens mapa.png de exteriores/22-paldea-west-area-1, exteriores/04-cortondo e cavernas/a06-herba-amarga-bombirdier na revisão e0634cac de docs/mapas-aprovados/paldea. O arquivo registry.json é qa/mapid_lab/extended_registry.json em cdee73ff. Os demais insumos são os pacotes locais conferidos na etapa de Kofu.

Execute `python -m scripts.mapid_windows.campaign.series west rehearse` na raiz. O modo install repete o ensaio, exige o perfil anterior e monta somente no candidato. O modo check examina o perfil já instalado. O modo rollback exige as pós-imagens exatas e restaura as pré-imagens. Sempre desfaça os lotes na ordem inversa. O plano west.json registra os 59 arquivos e suas assinaturas. A página de ponte usa desenho próprio em camada separada, sem alterar pixels das artes aprovadas.

## Titã de Asado

A etapa asado sucede west. Usa o ZIP local 16924293505 e a arte cavernas/a08-herba-acida-asado/mapa.png de e0634cac em dot-titans-windows-20261216/a08-herba-acida-asado.png. O construtor valida os eventos antigos e importa só os atores 3–7 e os pisos comprovados. A suíte confere as duas edições, os quatro períodos e a coincidência entre a distribuição de 37 pisos e a Pokédex. O registro de planeio é regional. Não instala uma licença global de movimento.

## Caminho das Lendas

A etapa legends sucede asado. Precisa das artes de e0634cac, com nomes e hashes em legends.py. Na pasta dot-titans-windows-20261216 ficam os arquivos mapa.png de cada setor, renomeados com o nome do diretório e extensão .png. As fontes de regras e geometria são da revisão 3029edc0. O gerador confere as 27 posições no candidato. O teste Ruby lê as posições montadas e verifica as sequências, os resultados simulados, a proteção contra avanço em derrota, o laboratório e o duelo com Arven. A entrada no norte da Província Oeste 1 percorre o gramado ao lado da estrada, sem atravessar a água. Permanecem sem ligação externa as duas áreas 8023 e 8036. Teste de marcha e de batalha no motor pendente.

### Área Zero

Depois de `legends`, use a etapa `zero` com o mesmo executor. O plano `zero.json` cobre 95 arquivos, com quatro entradas originais em `paldea/` e nove imagens locais identificadas pelo SHA-256 em `dot-zero-windows-20261216/`. A reversão antecede a de `legends`. No ensaio, a auditoria passou de 1.032 para 1.039 mapas, com 390 referências e dois recibos. Foram compilados quatro scripts e executadas 110 verificações com combates simulados, nas duas edições. Os quatro painéis obedecem à ordem, a derrota não concede vitória e o fim depende de chegar a Mesagoza e concluir a cena. Sem acesso exterior em 8050 até integrar a rota de entrada e os três arcos. Nenhum teste de jogo ou instalador neste lote.

### Acesso às estações

A etapa obrigatória `zero_paths` vem após `zero`. Reverter na ordem inversa. Na descida 8051 os quatro acessos às estações usam o botão de ação sobre a célula. Assim é possível cruzar o acesso sem ser transferido para outra estação. A saída e o laboratório continuam por contato. O teste estático confere 17 transferências e aproximação de 24 eventos, sem alterar posições ou os requisitos da história. Falta testar os controles no motor.
