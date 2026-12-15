# MapID: um único atlas local (código de QA)

A visualização usa o MapID físico e a região ativa concordando no verificador `BlueMapIDLocalFly.owner/current_region`. Não usa faixas numéricas, última região visitada, coordenadas de outra região, ícones de saves antigos ou fallback para o atlas 0. Uma travessia autorizada pelo Agente invalida a sessão aberta; na próxima abertura aparece unicamente o atlas local.

- Mapa terrestre: apenas a própria região; não permite mudar pelo seletor ou pelas bordas do atlas.
- Habitat do Pokémon na Pokédex: mantém as entradas, índices, vistos/capturados e formas. A lista e os pontos são filtrados por MapID proprietário e pelo atlas local; os registros globais ficam intactos. Na falta de atlas, a aba explica sem mostrar imagem de outra região.
- Habitat Dex: mostra só áreas locais; abrir um mapa externo ou sem posição verificável é recusado.
- Fly: aplica `visible` e `selection` do verificador separado ao ARM, não altera insígnias, HM, capacidade do Pokémon, execução de viagem ou seus destinos permitidos.

O ensaio do donor confirma o arquivo Beatha do motor como registro existente. Kalos, Johto etc. são exercitados com fixtures de código, não declarados instalados. Um mapa com arte/posição ausente deve ser completado com originais verificados, não com coordenadas ou arquivos inventados. Nenhuma atualização no instalador. Para incorporar futuramente no candidato QA, carregar o verificador Fly (que expõe as duas funções de proprietário) + `HabitatMap.rb` atualizado + `RegionAtlas.rb` depois dos plugins ARM/Pokédex/Blue, e chamar `BlueMapIDRegionalAtlas.install` uma vez. Nenhuma inicialização ou pacote Android/Windows/teste em dispositivo ocorreu neste branch.
