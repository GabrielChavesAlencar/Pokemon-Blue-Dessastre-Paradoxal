# HS20 — Portas do prólogo e primeira luta de Volo

## Programado na branch de QA

- **Alojamento e Galaxy Hall:** duas portas de ida e volta, quatro sentidos. O alojamento só abre pela vila depois do Wallflower, e o Galaxy Hall só abre depois do descanso. As voltas não exigem progresso adicional. As duas caminhadas externas continuam no mapa de Jubilife, sem teleporte.
- **Chegada de verdade:** agendar a transferência não fecha a etapa. A sessão confere a base, as duas pontas, o evento, a posição do personagem e o destino confirmado. O pouso precisa ser seguro e estar fora da célula que dispara a volta. No alojamento, apenas o recibo de chegada alimenta a etapa do prólogo.
- **Volo:** depois do inicial permanente, somente o evento revisado do portão pode chamar a luta contra o Togepi nível 5. Vitória confirmada pelo motor gera o fato que libera a expedição. Derrota ou cancelamento deixam a revanche disponível. O acampamento só fecha a etapa com sua própria chegada confirmada. O Volo do pós-jogo não é alterado.

## A ligar na base de QA

O anfitrião precisa fornecer dois pares de portas com ID, coordenadas, direção e bytes do mapa; posição atual; evento real; prova de piso seguro; e o mesmo recibo de chegada do alojamento usado pelo HS19. A batalha precisa do evento de Volo, treinador, espécie e gráficos ligados à base. Este código não atribui MapIDs, não cria evento em mapa nem abre o menu de seleção regional. Sem os recibos, todas as portas continuam fechadas.

128/130 etapas têm referência visual aprovada (98,5%); 66/68 perfis externos têm zonas no atlas (97,1%). Nesta rodada: dois pares e uma luta programados; 0/130 etapas ligadas ao motor, nenhum teste novo, campanha não liberada.
