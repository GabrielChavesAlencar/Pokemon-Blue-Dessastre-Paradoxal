# Galar B01c | Rota 1 ↔ Wedgehurst, ligação destacada

Segundo dos três pares de abertura. O primeiro, Postwick ↔ Rota 1, tem [prova nativa isolada](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47312063105). Este lote não o altera ou liga automaticamente. A base de Rota 1 e Wedgehurst tem [prova de terreno selado](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47310352585).

- Em cópias separadas, abrir exclusivamente os tiles de chão (17,0) de Rota 1 e (16,29) de Wedgehurst com o piso Kanto 490. O alinhamento candidato permanece `7011,North,17,7001,South,16` (X da chegada em Wedgehurst = X da saída da Rota 1 − 1).
- O teste leve simula a ida `[7011,17,1] → [7011,17,0] → [7001,16,29] → [7001,16,28]` e a volta exatamente inversa. Os dois mapas não recebem warp, eventos de história ou encontros. Verificação negativa recusa desalinhamento, ID ocupado, alteração no mapa de origem, terceiro mapa e tentativa de ativar a ligação em produção.
- Preservados sete outros bloqueios: Postwick (floresta e norte), Rota 1 sul, Rota 2 (norte de Wedgehurst), fachada da estação, retorno à rua e embarque no hall. A ponte continua no caminho seco.
- `python qa/mapid_lab/galar_b01c_route01_wedgehurst_seam.py <Lab Kanto imutável> <nova pasta destacada>` escreve apenas os dois mapas, rascunho de conexão fora de PBS e recibo. O grafo, índice, paleta, main e cadastro permanecem intocados.

## Prova nativa preparada, sem disparo

Quando o coordenador liberar o único slot pesado: criar a branch `qa/mapid-galar-campaign-b01c-route01-wedgehurst-native` a partir da revisão estática verde e copiar `docs/galar/qa/B01C_R01_WEDGEHURST_WINDOWS_DRAFT.yml` para `.github/workflows/mapid-lab-galar-route01-wedgehurst-native.yml` naquela branch. A receita fica fora da diretoria de workflows até essa decisão.

A sonda espera **108 movimentos, duas travessias, três bloqueios** (fachada da estação, Rota 2 e Rota 1 sul) e zero saves. Usa mapa original autenticado e base Kanto pré-compilada, injeta só uma linha temporária no grafo do runner, exige seu retorno byte a byte e a preservação de todos os mapas/dados alheios. Não prova a campanha, estação/trens ativos nem abertura na versão integrada. O par Wedgehurst ↔ estação permanece outro lote.
