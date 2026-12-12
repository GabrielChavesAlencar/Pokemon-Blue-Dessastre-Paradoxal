# G02: auditoria de fonte da Rota 2 V3 (Map7012)
 
**Só pré-montagem.** Sem Map7012 ativo, `Game.exe`, instalador, encontros ou eventos de campanha. A Rota 2 V3 e Wedgehurst V1 vêm do arquivo aprovado em `afba0a498a201e47988aae85801aac0c7731a019`. O registro reserva exclusivamente `7012 / galar:swsh:route_02`; `7025 / galar:swsh:professor_magnolia_home` é outra reserva e sua porta permanece selada.

| Lado | Ação | Piso de chegada da volta |
| --- | --- | --- |
| Wedgehurst 7001 | Em (54,5), olhar leste para o cap sólido (55,5) | (54,5), olhar oeste |
| Rota 2 7012 | Em (8,40), olhar sul para o cap selado (8,41) | (8,40), olhar norte |

O par atravessa um limiar de borda pintada, não uma emenda cardinal: o lado leste de Wedgehurst não coincide com o lado sul da rota. As duas páginas RGSS estão em um blueprint fora de `Data`, com `trigger=0` (Action), transferência 201 e verificação de chegada depois do comando. Sem o futuro binder `BlueGalarG02Route2Access`, a condição é fechada. Nem o binder nem as páginas foram ativados.

A planta aprovada mede 52×42. Uma janela amostral de 8×8 no centro de cada tile identifica estrada, ponte e a grama Kanto 391 sem copiar valores de colisão: 351 centros secos conectados à chegada. O teste encontra 30/33/36 passos às três testemunhas sobre a ponte e 62 nos dois sentidos entre a chegada e a frente de Magnolia (42,12). O novo ponto de pátio (40,21) fica a 51 passos; (42,21) era uma âncora anterior sobre a borda pintada, não está no caminho autenticado. “Seco” aqui exclui água; a união amostrada pode incluir grama de encontro desativada e não é prova de altura, prioridade, largura de passo ou passagem do motor. A margem noroeste (3,5) e ilha (12,9) continuam isoladas e sem ligação de história, Surf ou bicicleta. O antigo blob `68d1dd13347880db5517ac38e9c11e92ae2bd160` marca (15,18) como G e (35,16) como P, mas ambos são água na V3: não converter aquelas linhas em colisão.

## O que pode ser reaproveitado sem substituir a arte

- A fachada de Magnolia vem exatamente de `Outside.png` autorizado: retângulo (0,5344,160,5472), em (1280,242) no quadro em 32 px. Os 19.448 pixels opacos coincidem. A porta gráfica permanece em (42,11), não em um novo ponto de chegada.
- O recorte original de Kanto 391 é autenticado sem modificar a fonte, e o plano declara seis máscaras de grama. O matcher inclui apenas centros visuais onde há cobertura suficiente e não publica encontros.
- O registro visual anuncia 56 árvores, mas a silhueta repetida de uma árvore isolada só sustenta 53 candidatos de âncora sob correspondência tolerante à oclusão; os três restantes não ganham posição por palpite. Nem mesmo os 53 são uma prescrição automática de passagem.
- **Sem reconstrução íntegra ainda.** Faltam a receita das pinceladas/material do terreno e da ponte/escadas com oclusão e a lista das 56 instâncias. O PNG aprovado é usado para comparação e nunca recheado em tiles. Sem fonte íntegra, não há `Map7012.rxdata`, papel de tileset inventado nem arte substituta.

Para concluir após recuperar as camadas/receita: marcar blocos de passagem/oclusão da ponte e escadas no próprio mapa, checar a máscara de árvores/props contra cada etapa, validar o cap de Magnolia separadamente, vincular as transferências ao requisito real da campanha e provar ida/volta no Windows descartável sem abrir a margem noroeste. Até lá, manter mapa e duas saídas fechados.