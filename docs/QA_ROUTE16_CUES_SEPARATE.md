# QA: trilha original da Rota 16, sem instalar nem abrir mapas

| Mapa de origem | Trilha FRLG | Estado |
|---|---|---|
| 136, Rota 16 | MUS_ROUTE3, faixa 32 | Reutilizar OGG v6 autenticado |
| 137, portaria norte 1F | MUS_PEWTER, faixa 15 | Converter somente o MP3 original, validando blob e OGG |
| 138, casa do Fly | MUS_CELADON, faixa 40 | Reutilizar OGG do pacote autenticado de Celadon e Erika |

A autorização deste estágio cobre apenas a preparação. O pacote tem uma única faixa nova e não modifica MapID, mapa, eventos, música de batalha, inicialização, saves ou o pacote anterior. A portaria 2F, Snorlax e Ciclovia não são parte deste escopo. Não há presunção de silêncio nesses mapas ainda não conectados.

Depois de gerar a prova real do compositor de Rota 16, executar `qa/android_route16_audio/validate.py` em uma cópia descartável, informando os hashes externos confiáveis dos dois recibos; nunca tomar um hash do próprio diretório corrente como autorização. O validador exige o índice nativo anterior e atualizado, os corpos novos, a conexão física, os três mapas novos desocupados, e os três OGG no layout esperado da cópia. A saída é só um manifesto de BGM: conectar pelo ponto de overworld utilizado no pacote principal em outro passo, sem substituir nenhum resolver de batalhas.

**Teste a frio e ida/volta.** Usar cópia descartável após autorização. Iniciar sem música anterior e entrar em Celadon, confirmar 40; atravessar a borda oeste a pé, confirmar 32; entrar na portaria 1F, confirmar 15; voltar, confirmar 32; usar a passagem original e ir à casa do Fly, confirmar 40. Sair da casa, confirmar 32 e atravessar de volta para Celadon, confirmar 40. Reabrir uma sessão de QA com ponto de entrada na portaria e outro na casa para confirmar que a música começa a frio, não é herdada. Registrar nome da faixa resolvida e ouvir a faixa de cada local. Verificar uma batalha normal e sua vitória sem regressão e que uma preferência explícita de silêncio continua funcionando. Não usar o save real.
