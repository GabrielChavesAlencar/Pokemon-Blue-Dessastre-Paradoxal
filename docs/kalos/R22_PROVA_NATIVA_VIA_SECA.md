# Rota 22: Pórtico ↔ margem seca com cascata interditada (QA isolado)

O [mesmo workflow de R17](../../.github/workflows/kalos-r17-native-dry.yml)
reutiliza a compilação Windows descartável do produto
`e53a9b9f2ec1b9c222133f79efc2a7e525b4cb75` e mantém as provas de
Posto ↔ Trilha Baixa e Dendemille ↔ Posto. A nova cópia não contém
scripts, mapas, IDs, sprites ou recibos que ativem Kalos na instalação.

A prova usa os mapas autorais de [rotas finais](../../scripts/regions/kalos_final_routes.py):
Pórtico das Rotas 21/22 (área externa de acesso à Estrada da Vitória) 23×17
e R22 33×25. Não há um elo direto entre R22 e a caverna. Os slots
temporários 300/301 foram recusados pela auditoria na
[primeira execução](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/46574467985)
antes de abrir o jogo. Nesta prova, 297/298 só entram em uma cópia própria
da base original `BlueFontes`, após confirmar novamente que ambos estão
ausentes do MapInfos e da pasta de origem. As provas de R17 mantêm os seus
mapas nas outras cópias, que nunca servem de entrada para esta. Nenhum desses
números é reservado na produção.
O verdadeiro doador Kanto role 5 deve devolver `SEALED_NO_NATIVE_WATERFALL_TAGS`,
manter pedras na bacia, corpo e crista e deixar a margem inferior acessível a pé.
Nenhuma arte candidata é lida, aprovada, publicada ou usada.

1. Tocar a saída leste do Pórtico (22,9); sem recibo válido a condição oficial bloqueia.
2. Com os requisitos prévios de Iceberg fornecidos somente como premissas QA,
   repetir o toque e chegar a R22 (1,14) via comando nativo.
3. Caminhar 25 passos até a margem (22,16). Sem tags nativas de cascata,
   sem ação de Waterfall e com bloqueio no motor, tentar entrar na pedra (22,15).
   O personagem precisa permanecer na margem. A geometria também mantém
   o alto da cascata desconectado da parte baixa.
4. Caminhar de volta, retirar a premissa QA e tocar a saída oeste de R22 (0,14);
   o retorno nativo deve chegar ao Pórtico (21,9) mesmo com a entrada fechada.

Recibo: `KALOS_R22_NATIVE_DRY_OK:2_TRANSFERS_1_DENIAL_CASCADE_SEALED`.
Passou localmente a construção/decodificação Marshal com o doador FRLG
real: os dois destinos/condição nativos, aviso `waterfall_post(false)`,
geometria e máscaras, sem beacon nem retorno da cascata.
O recibo exige a execução no Game.exe hospedado, não foi simulado localmente.
Não cobre as batalhas de Wulfric, a caverna, outros acessos, a subida com
Waterfall, save, Android, instalação ou publicação.
