# HS37 — Base Windows candidata para Hisui

A [rodada Windows 46568351717](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/46568351717) já preparou um jogo em pasta vazia pela receita Blue-Story, com 600 mapas físicos e indexados. É uma referência melhor para **reproduzir a montagem descartável**, não um censo aproveitável para atribuir MapIDs. A cópia histórica não montou Johto e Sinnoh e não cobriu todas as referências dinâmicas. O instalador Blue-Story.exe não é Game.exe; não basta ter o instalador ou a camada parcial de Unova.

Os scanners históricos também não são uma prova de 9500–9999: o analisador nativo contém padrões de 1–3 dígitos e o scanner de Ruby marca o resultado como parcial. Não interpretar uma ausência nesses relatórios como ID livre. A próxima evidência útil é um censo novo da cópia completa, com conferência independente de referências de quatro dígitos e dos casos dinâmicos. Nenhum save pessoal faz parte da cópia.

O selo da cópia passa a amarrar também os arquivos reais de `Data`, `PBS`, `Plugins` e `Scripts` ao censo, incluindo eventos comuns e plugins compilados. Isso impede reaproveitar o mesmo recibo quando arquivos que carregam referências de mapa mudam, mesmo que Game.exe, MapInfos e os mapas continuem idênticos. Inventário histórico parcial continua sem autorizar nenhuma reserva.

Nenhuma execução, download de build, atribuição de MapID ou teste. O PR #504 continua pré-requisito para montar os três mapas iniciais.

## Nova evidência — 17/12/2026

A [rodada 50118198918](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/50118198918) montou outra cópia descartável sem abrir Game.exe. Encontrou **600 mapas com arquivo e índice**, sem ocorrência estática de 9500–9999 nos grupos lidos. A receita ainda pulou Johto e Sinnoh, e o scanner dessa rodada não leu toda a árvore de plugins nem resolveu referências indiretas. O resultado permanece **parcial**. O artefato 17147581276 contém o relatório, não os arquivos da instalação.

Foram localizados os três arquivos que a rodada não tinha:

| Fonte | O que foi confirmado |
| --- | --- |
| `Johto_Offline_Fase12_Auditoria_Integracao_Privado.zip` | O SHA-256 bate com `ORIGINAL_BUNDLE_SHA256` na receita fixada em `7cf2d5afd1c8556bac451689b32853f6e8525710`. Isso prova a origem do pacote histórico, não sua compatibilidade com os índices e tilesets do jogo atual. |
| `Sinnoh Maps.zip` e `Ultimate Gen 4 Overworlds Pack.zip` | Os dois SHA-256 batem com o catálogo da mesma revisão. São fontes separadas, não um overlay compartilhado já montado. |

A próxima montagem deve usar uma cópia isolada com acesso privado autorizado aos insumos. Não publicar os ZIPs. Para emitir novo censo, conferir o recibo de instalação de cada região contra MapInfos e os arquivos físicos. Se alguma camada estiver ausente ou incompatível, parar a validação de cobertura em vez de considerar o resultado parcial uma aprovação. Registrar separadamente referências diretas, indiretas resolvidas e casos dinâmicos que permanecerem sem prova. Não abrir Game.exe nem atribuir IDs nesta conferência.
