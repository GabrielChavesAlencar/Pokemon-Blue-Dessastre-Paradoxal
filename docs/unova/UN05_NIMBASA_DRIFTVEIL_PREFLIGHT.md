# UN05: Rota 4, Nimbasa e Driftveil

Ramo exclusivo de QA de Unova. O circuito verificável proposto segue Castelia → Rota 4 → Nimbasa → Rota 5 → ponte levadiça → Driftveil. Ginásios de Elesa e Clay são ramos funcionais; Cold Storage integra o roteiro de Plasma. Desert Resort e Relic Castle são desvios, não atalhos para furar o fluxo. Mantenha os MapIDs já registrados; não monte nova casa nem mude outras regiões.

O [roteiro de Black/White](https://bulbapedia.bulbagarden.net/wiki/Appendix:Black_and_White_walkthrough/Section_5) separa as lutas de Bianca e Cheren na transição de Castelia/Rota 4, a revelação de N na roda-gigante e a luta do parque. A [tabela local de Rota 4](https://www.serebii.net/pokearth/unova/route4.shtml) tem equipes variáveis para ambos conforme a escolha inicial. Elas exigem seu próprio cheque BW1, sem substituir pela equipe de Striaton/Rota 3 ou misturar Black 2/White 2.

Não é validação de mapa, acesso, batalha, resgate, montagem de perfil ou publicação. Próximo recorte: plantas autorais Kanto da Rota 4 e acesso/volta à entrada de Nimbasa; desenhar um trecho isolado, preservar a saída original até provar a condição e não declarar a campanha jogável.

[Ubuntu 47706112274](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47706112274), job 146260927925, `604d229`, confirmou onze referências, Bolt na posição 4 e Quake na posição 5. Castelo de N (4040) permanece reserva. No próximo rascunho o corredor arenoso usa apenas a folha Exterior Kanto fixada; nenhum mapa, encontro, batalha ou porta será montado em campanha.

## Equipes e ordem dos encontros: fonte BW1, sem montagem

O [roteiro de Castelia](https://bulbapedia.bulbagarden.net/wiki/Appendix:Black_and_White_walkthrough/Section_4) coloca a Bianca na guarita norte de Castelia após Burgh. O [roteiro da Rota 4](https://bulbapedia.bulbagarden.net/wiki/Appendix:Black_and_White_walkthrough/Section_5) coloca Cheren no deserto em seguida e Juniper no lado da chegada a Nimbasa. A [tabela local de Rota 4](https://www.serebii.net/pokearth/unova/route4.shtml) agrupa os dois encontros, mas isso não autoriza trocar os lugares. Sem MapID extra, a guarita poderá ficar como área funcional no próprio 4010; o primeiro marco sul do rascunho da Rota 4 não é o evento Bianca.

Bianca usa Herdier e Munna Nv. 18 com macaco elemental Nv. 18 e inicial mais fraco Nv. 20, todo o time fêmea e sem itens. Cheren usa Pidove, Liepard e macaco Nv. 20 com inicial mais forte Nv. 22 e Sitrus Berry, todos machos. O contrato registra ataques/habilidades nas seis variações. Item de Juniper e roda-gigante não foram ainda testados no motor. A regra de acesso da fangame por vitórias é uma proposta isolada de QA, não extração de script original.

[Ubuntu 47706216074](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47706216074), job 146261255109, `1c2e5fd`: rascunho 42×40, 1.680 células, ida/volta e solo arenoso na folha Exterior Kanto fixada. Os dois tiles da areia vieram da busca na folha inteira, não de contagem de uso numa cidade Kanto. Nimbasa e o deserto lateral permanecem fechados. No ensaio nativo separado Bianca fica na zona funcional da guarita de Castelia, sem alocar um mapa para a guarita.

## Nimbasa: posições funcionais sem eventos ainda

No [roteiro BW1 de Nimbasa](https://bulbapedia.bulbagarden.net/wiki/Appendix:Black_and_White_walkthrough/Section_5), o resgate do Day-Care Man antecede a bicicleta; Bianca segue para o Musical; N revela o cargo na roda-gigante e enfrenta o jogador ao sair. Nesta planta são marcos inertes: entrada sul, ponto do resgate, Musical, parque e fachada do ginásio. O caminho norte da Rota 4 é apenas uma proposta em memória; a saída para a Rota 5 permanece fechada, sem mapas extras ou prédios sem função. Não promete roda-gigante, bicicleta, batalha ou campanha jogável.

As [equipes de Nimbasa por versão](https://www.serebii.net/pokearth/unova/nimbasacity.shtml) e do [ginásio no BW1](https://www.serebii.net/blackwhite/gyms.shtml) foram separadas: Plasma tem Watchog/Trubbish Nv. 18; N no parque tem Sandile/Darumaka/Scraggy/Sigilyph Nv. 22; Elesa tem dois Emolga Nv. 25 e Zebstrika Nv. 27. Elesa BW1 usa montanha-russa e chaves, não o ginásio de passarela do BW2. A bicicleta e a máquina de Volt Switch precisam de auditoria de catálogo antes de montagem. O Musical é preservado como ramo próprio, sem supor que impeça o encontro de N. Nada disso é teste de motor.

O [ginásio de Nimbasa no BW1](https://bulbapedia.bulbagarden.net/wiki/Nimbasa_Gym#Pok%C3%A9mon_Black_and_White) usa plataformas separadas, carrinhos desviados por chaves, treinadores e um atalho após Elesa. A planta autoral usa cinco plataformas Kanto e dois desvios propostos; não é uma reprodução da quantidade ou da geometria original. Todas as plataformas precisam oferecer caminho reversível mesmo sem as marcas; nenhuma saída especial, rota veicular ou batalha instalada nesta fonte.

[Ubuntu 47706601427](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47706601427), job 146262455132, `8b66250`: exterior de Nimbasa 46×38 com 1.748 células conferidas; cinco passos até o ponto do resgate, parque, Musical e ginásio com volta, Rota 5 fechada e nenhum evento montado.

[Ubuntu 47706708899](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47706708899), job 146262795056, `ff7a686`: bicicleta e Ultra Ball originais identificadas. Volt Switch aparece em TM43/TM048, mas os dois são consumíveis no motor fixado (FieldUse 5); Bulldoze aparece em TM83/TM028 e também são consumíveis. Os IDs TM72/TM072 e TM78/TM078 são outros golpes no catálogo. Use aliases locais reutilizáveis em QA para as recompensas BW1, se necessário; não substitua itens existentes. Nenhum item foi concedido nesse teste.

## Driftveil: fontes BW1 para a ordem do capítulo

- [Rota 5 e ponte](https://bulbapedia.bulbagarden.net/wiki/Appendix:Black_and_White_walkthrough/Section_6): batalha local de Cheren, apresentação de Alder, dupla dos dois pré-escolares, depois Elesa pede a abertura da ponte. Não reutilizar a dupla de Wellspring; ainda precisamos identificar e testar esse parceiro local.
- [Cold Storage](https://bulbapedia.bulbagarden.net/wiki/Cold_Storage): contêiner de Zinzolin e gelo BW1, não o PWT do BW2. Apenas o prédio funcional; nenhuma casa de NPC sem função.
- [Clay BW1](https://www.serebii.net/blackwhite/gyms.shtml): Krokorok 29 com Intimidate, Palpitoad 29 com Swift Swim, Excadrill 31 com Sand Rush, todos machos sem item. O ginásio usa elevadores e vigas. A insígnia Quake vem na vitória, mas a TM de Bulldoze chega no contato posterior perto de Chargestone Cave. Preserve a entrega separada; o catálogo stock não oferece uma TM reutilizável com esse golpe, apenas TRs. Nenhum elevador, batalha, insígnia ou item montado por esse teste de fonte.

[Windows 47706760279](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47706760279), job 146262953827, `b4aaddd`: as três equipes da Bianca foram construídas e a variante Snivy realmente perdeu e venceu em revanche; duas travessias físicas na passagem norte de Castelia e retorno sem marcas, Nimbasa/deserto fechados. Efeitos de Castelia preparados nesse contexto. Rodadas de preparação anteriores não substituem esta confirmação.

[Ubuntu 47706837885](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47706837885), job 146263202166, `4870f2a`: 1.672 células de cinco plataformas Kanto e dois desvios em fonte. Não há carrinho funcionando nem Elesa no motor nesse resultado.
