# Redesenhos aprovados de Unova · 10–11/12/2026

Foram incorporados **78 redesenhos** ao ramo `qa/mapid-unova-campaign-unified`: **18 rotas numeradas e 60 outros ambientes/setores**. O pacote reúne **161 arquivos de fonte** com plantas, medidas, referências e os verificadores das aprovações. O [catálogo](REDESENHOS_APROVADOS_202612.json) aponta cada ramo, revisão, MapID quando identificado e checagem original.

**O que passou:** todas as 78 aprovações têm ao menos uma checagem original de fonte bem-sucedida. Isso é separadamente da [campanha anterior de Unova](RELATORIO_CONSOLIDADO_UNOVA.md), que teve suas 12 fases validadas no Game.exe de QA. O teste da campanha anterior não cobre os novos desenhos.

**O que ainda não foi instalado:** as plantas e seus verificadores não são Map*.rxdata prontos. No lote importado não há binários de mapas, e várias plantas descrevem polígonos ou quadros, não camadas jogáveis com passabilidade e eventos. A importação não alterou nenhuma porta, instalação ou save e não liberou áreas no jogo. Não há pacote Android deste lote.

Para montar sem quebrar a campanha, a próxima etapa é converter uma primeira área na cópia de QA, usar tiles autorizados, preservar o MapID/roteiros/eventos existentes, comparar as entradas e passagens ao mapa anterior e provar as mesmas ligações no motor. Começar pela Rota 1, sem mover Nuvema `4002`, seu NPC de viagem ou os sete mapas já testados. Não usar uma reserva ou âncora visual como se fosse uma transferência aprovada. Áreas sem dono confirmado ou sem fonte reaproveitável ficam de fora do instalável até resolver esses pontos.
