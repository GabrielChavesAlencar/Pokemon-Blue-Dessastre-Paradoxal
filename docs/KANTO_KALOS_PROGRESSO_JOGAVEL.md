# Kanto e Kalos: programação e testes

Duas barras, no modelo de Hoenn. A primeira mostra entregas de engenharia; a segunda exige o aceite completo. Nenhuma estima o tempo de desenvolvimento nem a proporção do jogo que dá para explorar.

| Região | Programada | Programada e testada | Falta para o aceite completo |
| --- | ---: | ---: | ---: |
| Kanto | **100% dos núcleos previstos** (16/16) | **6,25%** (1/16) | **93,75%** |
| Kalos | **6,25%** (2/32) | **0%** (0/32) | **100%** |

**Kanto:** os 16 núcleos funcionais da Barra 1 estão implementados; isso não significa que todas as áreas e subentregas estejam prontas. O Game Corner, no lote K06, ainda está em validação e integração. Só a etapa 01 tem aceite integral na Barra 2. Cobertura à parte: 182 de 207 mapas do escopo (87,92%); Sevii não entra.

**Kalos:** KA00 (base reproduzível) e KA01 (fonte e direitos, com preparação técnica) estão concluídas. Elas contam como entregas de engenharia, não como mapas jogáveis. KA02 segue em auditoria. Ainda não há denominador validado de mapas.

Ponto de partida de 28/11/2026. A [ficha conjunta](../data/regions/kanto-kalos-progresso-jogavel.json) guarda os números atualizados e suas evidências.

## Como pontuar e atualizar

1. Fixe os denominadores: Kanto usa as **16 etapas oficiais** de [KANTO_ETAPAS.md](KANTO_ETAPAS.md), com o núcleo técnico na primeira barra e o aceite integral na segunda. Kalos usa **KA00–KA31**, os 32 marcos do [roadmap](KALOS_ROADMAP_CODEX_100_JOGAVEL_WINDOWS_ANDROID.md). Não reduza o denominador para aumentar nenhuma barra nem equipare sublote a fase oficial.
2. **Programada** = etapas cujo núcleo técnico ou entrega de engenharia prevista está concluída ÷ total × 100. Exige entrega verificável no repositório ou recibo técnico; anúncio, promessa ou trabalho iniciado não pontuam. Para Kalos, os primeiros marcos são entregas técnicas e de origem, não implementação de campanha.
3. **Programada e testada** = etapas integralmente aceitas ÷ total × 100, sempre dentro das etapas já programadas. Para lotes jogáveis, exige fluxo real, saves e regressões pertinentes, Windows e Android/JoiPlay conforme o roteiro e as publicações na mesma revisão funcional. CI estrutural, combate simulado ou lançamento com QA pendente não contam como aceite integral. Adiar QA manual não bloqueia desenvolvimento e não aumenta essa barra. **Falta para 100% = 100 − programada e testada**.
4. Ao concluir fase ou sublote relevante, atualize a ficha com fase, estado, PR/revisão, evidências por plataforma e pendências. Em cada aviso de conclusão, informe as duas barras da região e quanto falta para o aceite completo; se alguma não mudou, diga. Retire um aceite invalidado por regressão confirmada e preserve seu histórico.

Referências: [Hoenn — QA em 12 fases](HOENN_QA_PROGRESSO_12_FASES.md), [Kanto — entrega sincronizada](KANTO_ROADMAP_PUBLICACAO_WINDOWS_ANDROID.md), [censo de mapas de Kanto](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/46178720402), [KA00](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/pull/406), [KA01](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/pull/408) e [registro de MapIDs](MAPIDS_REGISTRO_CENTRAL.md).
