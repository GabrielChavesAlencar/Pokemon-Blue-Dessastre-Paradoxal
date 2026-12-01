# Blue-Story: compilação PBS e migração RMXP são etapas diferentes

A prova estrutural fixa de 677 mapas preserva os 600 arquivos originais.
O diagnóstico nativo do run [46579648592](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/46579648592)
mostrou que, após a composição, **o compilador completo** regravou 240 mapas
originais, 6 de Johto, System e Tilesets. Há mudanças estruturais em páginas
e comandos de eventos. Não se trata de IDs duplicados nem só de codificação.

A prova isolada dos três quartos compila PBS no Game.exe, mantém a verificação
oficial e omite exclusivamente a migração de eventos RMXP. Exige marcador
inédito do escopo, correspondência binária dos 677 mapas, dos índices e dos
arquivos de eventos comuns/sistema antes e depois. O hook só existe na cópia
descartável; não altera nem aprova a receita do instalador.

Separadamente, para liberar o instalador, decidir e validar a política para
migração de eventos, incluindo diferenças de páginas, referências a mapas,
switches e compatibilidade com o fluxo de instalação. Não promover o recibo
dos três quartos como prova de campanha, de migração ou como release.
