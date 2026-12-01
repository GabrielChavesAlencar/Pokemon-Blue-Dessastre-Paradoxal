# W07 · Validação experimental do MapID Lab no Windows

| Controle | Rodada hospedada | O que foi comprovado |
|---|---|---|
| Matriz nativa de diagnóstico | 46696931125 | Três pares de execuções legadas e estendidas no mesmo tipo de runner. Mesmo motor e mesmo trecho sintético, incluindo transferência e recarregamento. |
| Launcher isolado | 46701737706 | Instalação, perfil e save exclusivos do Lab. Recusa de caminho misturado, junção externa e substituição por argumentos ou ambiente. |
| Abertura normal com ID alto | 46742342364 | Logo original, menu e Continue reais. A posição (12,16) do mapa 1000 foi reaberta com a versão do disco, não a cópia serializada nem o mapa legado 032. O save de teste não mudou. |

Medianas legado → estendido: abertura do teste 4,107 s → 4,090 s; transferência 517,8 ms → 520,4 ms; memória de abertura 379,8 MiB → 379,4 MiB; recarregamento 41,5 ms → 42,2 ms. A matriz mede um trecho sintético instrumentado, não o tempo de abertura normal ou desempenho de todo o jogo.

A auditoria W07 verifica os ZIPs de recibo exatos, recalcula as medianas, roda a suíte Linux e exige exercícios reais em Windows. Não inclui dados de jogo, backups, saves reais, instaladores de produção nem prova no Android.
