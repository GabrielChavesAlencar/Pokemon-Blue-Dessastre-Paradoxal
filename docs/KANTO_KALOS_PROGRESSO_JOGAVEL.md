# Kanto e Kalos: progresso até 100% jogável

Acompanhamento no modelo de Hoenn: progresso técnico, cobertura de mapas e jogabilidade são medidas diferentes. A barra **jogável comprovada** mede a fração dos marcos oficiais que já passaram pelo aceite integral. Não estima horas de trabalho, tamanho da região nem quanto um jogador já consegue explorar.

| Região | Jogável comprovado | Falta até 100% | Situação |
| --- | ---: | ---: | --- |
| Kanto | **6,25%** (1/16) | **93,75%** | A etapa 01 é a única integralmente aceita na Barra 2. O lote atual do roadmap é K06 Celadon/Rocket; o Game Corner está em checagem. |
| Kalos | **0%** (0/32) | **100%** | KA00 e KA01 concluídas tecnicamente (2/32 = 6,25% técnico). KA02 em auditoria, sem integração de mapas jogáveis. |

Ponto de partida de 28/11/2026. Kanto já tem conteúdo publicado: 182 de 207 mapas do escopo (87,92% em cobertura, não em jogabilidade). Kanto tem ainda 16/16 **núcleos técnicos** históricos, que não são o aceite integral das 16 etapas nem as 15 entregas K00–K14. Sevii permanece fora desse escopo. Kalos ainda não tem denominador validado para quantidade de mapas; não estimar essa porcentagem.

## Como pontuar e atualizar

1. Fixe os denominadores: Kanto usa as **16 etapas da Barra 2** listadas em [KANTO_ETAPAS.md](KANTO_ETAPAS.md); Kalos usa **KA00–KA31**, os 32 marcos do [roadmap](KALOS_ROADMAP_CODEX_100_JOGAVEL_WINDOWS_ANDROID.md). O escopo não encolhe para elevar a barra. Sublote e fase oficial não são a mesma coisa.
2. Calcule **jogável comprovado = etapas integralmente aceitas ÷ total × 100** e **falta = 100 − jogável comprovado**. Exiba até duas casas decimais. Cada etapa oficial vale o mesmo nesta contagem e entra uma única vez; não há crédito parcial na barra estrita. Registre os avanços técnicos e as publicações separadamente.
3. Uma etapa entra quando todos os critérios do seu roteiro estiverem comprovados. Para lotes jogáveis, isso inclui o fluxo real pertinente, saves e regressão em Windows e Android/JoiPlay, conforme exigido, e publicações na mesma revisão funcional. CI estrutural, batalhas simuladas, planejamento ou lançamento com QA pendente não são aceite integral. Adiar os testes manuais não impede desenvolvimento e não aumenta a barra. Só marque 100% com os aceites finais de campanha e pós-jogo nas duas plataformas.
4. Ao concluir fase ou sublote relevante, atualize [a ficha conjunta](../data/regions/kanto-kalos-progresso-jogavel.json) com fase, estado, PR/revisão, provas por plataforma e pendências. Se houver regressão confirmada que invalide um aceite, retire-o da barra e deixe a evidência e o histórico. Em cada aviso de conclusão, informe a região, a fase, o percentual atual e o percentual que falta. Quando tiver terminado só a parte técnica, diga que a barra jogável ficou igual.

Referências: [Hoenn — QA em 12 fases](HOENN_QA_PROGRESSO_12_FASES.md), [Kanto — entrega sincronizada](KANTO_ROADMAP_PUBLICACAO_WINDOWS_ANDROID.md), [censo de 182 mapas de Kanto](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/46178720402), [KA00](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/pull/406), [KA01](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/pull/408) e [registro de MapIDs](MAPIDS_REGISTRO_CENTRAL.md).
