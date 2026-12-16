# Campanha no candidato MapID Windows

O perfil descartável de 15/12 tem 1.028 mapas, 379 referências e dois recibos. O jogo, os saves, os recursos gráficos e de áudio e os pacotes de origem são locais. Os arquivos em runtime registram os módulos Ruby desse perfil. Os JSONs descrevem os deltas, com hashes de entrada e saída. Não copie dados de um jogo para outro.

Na raiz do checkout, use Python 3.11+, Pillow, PYTHONPATH com a raiz e scripts/regions, e MAPID_WORK apontando para a pasta local de artefatos. Essa pasta inclui as fontes QA dos commits 22d48a9d e cdee73ff, os recibos, o executor ruby.py com a DLL local e o candidato em dot-windows-campaign-witness-20261215/candidate.

- Execute `python -m unittest discover -s tests -p test_mapid_windows_paldea_layout.py` para conferir as combinações aceitas de MapIDs.
- Execute `python -m scripts.mapid_windows.audit_regional_candidate CAMINHO_DO_CANDIDATO` para conferir uma pasta montada.
- Os construtores de Kitakami geram deltas para as revisões de entrada correspondentes. Aplicam-se em ordem de história, a partir do leste. Os testes Ruby usam personagens e resultados de batalha simulados.
- O construtor kofu/build.py exige a revisão de 1.025 mapas, a pasta dot-kofu-source-proof-20261215, os ZIPs 16919072549 e 16922514507 e o pacote de artes identificado no código. Recusa reutilizar uma pasta de saída. Use o modo rehearse de kofu/mount.py antes de mount. O modo rollback exige o estado exato após a montagem. Para um candidato já montado, execute apenas kofu/test.py mounted e a auditoria.
- O acesso externo a Kofu, a confirmação do áudio de exploração e a jogabilidade integral são pendências desse perfil. Nenhum comando desta pasta publica instalador.
