# UN09 — provas de segurança antes da captura

4040 é só reserva no projeto e não foi integrado. Os três ensaios prévios isolados separam fonte, mapa com caminho e gatilho; nenhuma ativou lendário ou retorno pós-Liga.

- [Ubuntu 47725783215](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47725783215), `229ae61`: refs centrais 4022/4045/4040, duas escolhas previstas, nenhum portal ou mapa instalado.
- Fonte `8f9ffc7`: [planta Kanto de 3.696 células](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47725871087), [inventário de N e Ghetsis](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47725871181) e [API real de captura/armazenamento](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47725871204). O motor distingue lançar Poké Bola, registrar o Pokémon e guardá-lo no time/Box; resultado de batalha isolado não é recibo de captura.
- [Windows 47726011250](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47726011250), `8d87d3a`: seis transferências nativas, chegou ao ponto vazio 4040/54/10 e saiu sem marcas, sem cena ou encontro, zero saves.
- [Windows 47726234413](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47726234413), `88e84e1`: mesma âncora nativa, fala neutra uma vez, bloqueio de região alheia e seis transferências. Nenhuma escolha/captura, 4040 não instalado no jogo, nenhum retorno para o segundo.

A próxima prova usa dois perfis descartáveis independentes: um para Reshiram e outro para Zekrom; cancelar, KO ou fuga não avançam, Box/time cheios bloqueiam, e a mesma captura precisa aparecer exatamente uma vez no armazenamento real. Mesmo ponto; sem segundo dragão até Elite 4 + Alder em UN10.

## Captura real em duas aventuras isoladas

[Windows 47727117552](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47727117552), `d1fe786` (job 146327846156): no ponto 4040/54/10, Reshiram foi ao time de uma aventura e Zekrom foi ao Box de outra. Em ambas: cancelar não fixa escolha, fuga e KO não avançam, armazenamento cheio bloqueia, a escolha permanece, resultado nativo 4 foi acompanhado pela **mesma instância**, gravada uma vez. O contador da Master Ball segue o jogo stock: a versão fixada define o item reutilizável (a primeira asserção, de consumo obrigatório, não se aplicava). Zero saves nessas duas sessões; Continue, N/Ghetsis e a volta do outro ainda não foram provados nesta rodada. Nenhum recurso do doador foi publicado.
