# HS37 — Base Windows candidata para Hisui

A [rodada Windows 46568351717](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/46568351717) já preparou um jogo em pasta vazia pela receita Blue-Story, com 600 mapas físicos e indexados. É uma referência melhor para **reproduzir a montagem descartável**, não um censo aproveitável para atribuir MapIDs. A cópia histórica não montou Johto e Sinnoh e não cobriu todas as referências dinâmicas. O instalador Blue-Story.exe não é Game.exe; não basta ter o instalador ou a camada parcial de Unova.

Os scanners históricos também não são uma prova de 9500–9999: o analisador nativo contém padrões de 1–3 dígitos e o scanner de Ruby marca o resultado como parcial. Não interpretar uma ausência nesses relatórios como ID livre. A próxima evidência útil é um censo novo da cópia completa, com conferência independente de referências de quatro dígitos e dos casos dinâmicos. Nenhum save pessoal faz parte da cópia.

O selo da cópia passa a amarrar também os arquivos reais de `Data`, `PBS`, `Plugins` e `Scripts` ao censo, incluindo eventos comuns e plugins compilados. Isso impede reaproveitar o mesmo recibo quando arquivos que carregam referências de mapa mudam, mesmo que Game.exe, MapInfos e os mapas continuem idênticos. Inventário histórico parcial continua sem autorizar nenhuma reserva.

Nenhuma execução, download de build, atribuição de MapID ou teste. O PR #504 continua pré-requisito para montar os três mapas iniciais.
