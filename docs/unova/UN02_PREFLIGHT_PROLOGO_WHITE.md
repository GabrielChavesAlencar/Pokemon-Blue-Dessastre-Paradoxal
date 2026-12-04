# UN02 — pré-validação do prólogo White BW

Este recorte conecta o contrato histórico U07 ao piloto existente, sem editar os mapas. O teste só prova ordem e contratos em memória. Não dá iniciais, itens ou acesso no jogo. Não edita save, instalador, registro, campanha unificada ou outra região.

O percurso já tem terrenos para quarto, casa do protagonista, Nuvema, laboratório, Rota 1, Accumula e Centro Pokémon. A socialização na casa de Bianca faz parte da sequência, mas **não tem geometria ou acesso demonstrados no piloto nem uma reserva específica**. Não usar a casa do protagonista como substituta ou escolher outro MapID. O acesso à Rota 2 (4047) fica reservado para UN03; o Castelo de N (4040) segue desativado. O Canal original continua separado.

- **Programado neste recorte:** pré-validação de 13 eventos planejados, 11 com terreno já disponível como candidato e dois sem vínculo: casa de Bianca e passagem de Rota 2. Seis simulações dos três iniciais com vitórias/derrotas contra os rivais, perda e retry de N e idempotência de recompensas. São verificações do contrato U07 existente, não batalhas reais.
- **Motor:** nenhum novo teste. Só a evidência anterior dos sete mapas, 12 portas e agente de viagem em Nuvema 4002; não substitui as cenas.
- **Jogável:** nenhuma nova fase. Antes do primeiro teste nativo, confirmar origem e termos de uso dos atores no [fluxo direto da fonte](UN01_FONTES_RIVAIS_BW1.md), Juniper BW1, acesso/retorno da casa de Bianca e vínculos dos eventos (mapa, coordenada, ator, tiles passáveis e persistência). Rodar só em perfil descartável no Windows do GitHub e combinar a vaga antes, depois de ter um candidato. Nenhum teste manual pronto para o proprietário nesta rodada.
