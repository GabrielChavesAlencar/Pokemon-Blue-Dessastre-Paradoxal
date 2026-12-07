# UN11 — recibos do pós-jogo White BW1

**Estado: 12 de 12 fases aceitas no motor Windows em QA.** As provas abaixo executaram o motor no Windows em perfis descartáveis. Nenhum save pessoal, MapID global, instalação, publicação ou integração da campanha principal foi alterado.

| Prova | GitHub Actions | Evidência |
|---|---|---|
| Looker e seis sábios | [47746812338](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47746812338) · `7088b0b` | Seis recompensas distintas e únicas, conclusão depois da sexta, HM05 na Route 18 e File A frio. TM01 stock intacta. |
| Surf e Waterfall | [47745750283](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47745750283) · `0653967` | Embarque e desembarque nas duas rotas, subida e descida stock. Permissões locais isoladas em QA. |
| Circuito leste White | [47746542327](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47746542327) · `aa2677a` | 13 pares, 26 passagens, 834 passos, dois bloqueios antes da permissão. |
| Undella Bay e Abyssal | [47747254659](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47747254659) · `330a0d5` e [47749720140](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47749720140) · `5bae7e0` | Dive, retorno e visita submersa única em 4070, mesmo slot ao reabrir. Não é o labirinto completo. |
| Lendários e Volcarona | [47747570303](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47747570303) · `57f32c6` | Seis capturas opcionais e Volcarona separado, pré-requisito de Landorus, Surf real e save frio. |
| Thundurus ambulante | [47748882763](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47748882763) · `1110e15` | Ganchos nativos de roaming entre Mistralton e Route 7, captura única e File A hash igual; não toda a malha de tempestades. |
| Royal Unova e Subway | [47749247310](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47749247310) · `47baeaf` | Um passeio na terça-feira, primeira série simples com 7 vitórias, recompensas únicas e reabertura. Não todas as linhas e dias. |
| Revanches adicionais da Liga | [47750568629](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47750568629) · `0dd2e40` | Duas tentativas novas, 10 vitórias reais, 23 passagens, sem duplicar recompensas; selo original e os dois dragões preservados, inclusive no File A reaberto. |

Restrições verificadas: somente White/Black **BW1**; nenhum lendário de distribuição ativado; Tornadus apareceu apenas como fixture de importação, não encontro selvagem do White. A prova dos sábios não mudou os eventos/portas de Nuvema na cópia QA nem revalidou um agente integrado de 990 mapas. Os 207 mapas stock nos fixtures permaneceram iguais. As análises não afirmam aprovação estética ou compatibilidade Android/JoiPlay.

## Último aceite e auditoria

[Windows 47750568629](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47750568629), revisão `0dd2e40`, job 146402197108, em 07/12/2026: `UNOVA_UN11_TWO_DISTINCT_NATIVE_LEAGUE_ENCORES_NO_EXTRA_REWARD_OK`. As duas revanches foram independentes da primeira vitória de Alder: dez vitórias reais, 23 transferências e bloqueio de prêmios duplicados. O save descartável reabriu com hash inalterado, selo original de Alder e Reshiram/Zekrom intactos.

A auditoria de `c6fdfac…d4045bc` encontrou **27 commits e 53 caminhos**, limitados a QA, documentação e workflows de Unova. Nenhuma mudança à `main`, a instaladores, ao site, a saves pessoais, a outras regiões ou ao registro central de MapIDs. Zero testes pessoais pendentes para este aceite. Não equivale a integração da campanha, lançamento, verificação de Android/JoiPlay ou revisão visual.
