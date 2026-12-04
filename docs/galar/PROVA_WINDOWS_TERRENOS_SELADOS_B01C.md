# Galar | prova nativa estacionada para os três terrenos

**Não iniciada. A receita foi estacionada fora de `.github/workflows` para não disparar Actions.** Ativar somente quando o coordenador liberar o único slot Windows. Na branch `qa/mapid-galar-campaign-b01c-native-parked`, copiar `docs/galar/qa/B01C_TERRAIN_WINDOWS_DRAFT.yml` para `.github/workflows/mapid-lab-galar-opening-sealed-native.yml` em commit isolado. A condição valida a branch e o repositório. Não criar job pesado paralelo ao de Alola/Paldea.

| Mapa | Movimento esperado local no motor | Bloqueios |
|---|---|---:|
| Rota 1 (7011) | 64 passos no percurso de terra entre os limites norte/sul, ida e volta, sem grama | 2 |
| Wedgehurst (7001) | 124 passos, ponte, rua da estação, frente do Centro e do laboratório, limite norte e volta ao sul | 3 |
| Estação (7023) | 70 passos no vestíbulo, bilheteria, balcão, espera, catraca e volta | 4 |

O runner repete a receita já provada para o Postwick: Decades no commit oficial fixado e fonte/driver autenticados, recompõe 178 mapas Kanto em sandbox Windows e **compila antes de montar Galar**. Antes da caminhada verifica os 385 mapas da base, índice, catálogo, tiles/autotiles de Kanto usados e tabelas de conexão, metadados e encontros. Monta apenas os três `RPG::Map`, sem eventos e sem conexões, em um índice descartável. Depois compara hashes e todos os registros anteriores, confirma que os próprios mapas Galar estão byte a byte intactos e que não há save.

O jogo executado no runner usa seus movimentos nativos com depuração desabilitada durante a caminhada. Um posicionamento inicial por cenário serve só à prova: nenhum passo usa teleporte, nenhuma borda é desbloqueada e o teste **não atravessa de um mapa para outro**. Não atesta história, opção "Continuar", trânsito de trem, sistema Pokémon nem campanha. O artefato é só o recibo e não inclui saves, scripts executáveis, imagem, instalador ou dados do jogo.

Se falhar, ler o estágio e ajustar somente o trecho em causa. Não relaxar os hashes para passar, não alterar fontes globais, não abrir ports e não marcar B01c habilitado. O resultado, quando verde, é apenas validação nativa isolada das três áreas. A integração e a publicação permanecem fora deste escopo.
