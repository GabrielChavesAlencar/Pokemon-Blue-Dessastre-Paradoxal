# Instruções do projeto

- Ao concluir e verificar alterações solicitadas pelo usuário, publique os commits na branch `main` de `GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal`. Esta é uma preferência explícita do usuário; não deixe trabalho concluído apenas na pasta local.
- Antes de publicar, confira a versão atual da main e preserve alterações remotas. Use avanço normal; não faça force push.
- Mantenha `game/`, saves, binários do jogo e backups locais fora do Git, conforme `.gitignore`. Publique os scripts próprios que reproduzem as alterações locais do jogo.
- Informe o commit publicado e o resultado das verificações. Se a publicação falhar, explique o bloqueio em vez de afirmar que o GitHub foi atualizado.

- Os sprites autorais de Dessastre Paradoxal podem ser publicados em `site/assets/`; o pacote contém apenas arte do autor normalizada, sem arquivos originais do fangame.

- Para tarefas de teste, aceitação ou correção de jogabilidade de Kanto, seguir `docs/KANTO_CODEX_TESTES_E2E.md` e `docs/KANTO_ETAPAS.md`. Testes estruturais/headless não comprovam gameplay E2E; sem sessão Windows gráfica ou Android disponível, registrar o bloqueio e não elevar a Barra 2 sem evidências reais.

- Para implementar trilhas de Kanto solicitadas por chat, seguir `docs/KANTO_PLANO_APLICAR_MUSICAS.md` por fases; conferir `data/kanto-music.json`, preservar IDs do piloto e preferências de Decades. Não confundir plano/publicação de MP3 com áudio aplicado/testado no `Game.exe`.

- Para qualquer mudança perceptível de Kanto (inclusive correção de bug, conteúdo, menus, áudio e instalação), seguir obrigatoriamente [docs/KANTO_ROADMAP_PUBLICACAO_WINDOWS_ANDROID.md](docs/KANTO_ROADMAP_PUBLICACAO_WINDOWS_ANDROID.md): um lote jogável por vez, CI pertinente aprovada, merge na main e publicação comprovada de Blue-Story.exe e Android multirregional na mesma revisão funcional antes de iniciar conteúdo novo. Falha ou ausência de uma das releases bloqueia o próximo lote; corrigir a entrega atual. Distinguir publicação de QA física e não elevar a Barra 2 sem evidências. K00 (instalação/migração e Cerulean nas duas plataformas) é a prioridade inicial; documentação sem efeito no jogo não exige novo par.

- **MapIDs de todas as regiões:** antes de responder dúvidas, planejar, importar, alocar, renumerar, remover ou reutilizar IDs de mapas, toda IA e colaborador deve consultar [docs/MAPIDS_REGISTRO_CENTRAL.md](docs/MAPIDS_REGISTRO_CENTRAL.md). É o ponto de entrada único; use manifestos/CI como evidência, não trate reserva ou plano como ocupação e atualize o registro no mesmo PR de qualquer mudança de MapID. Antes de criar mapas ou reservar IDs, aplique a regra de casas de NPC do registro central em todas as regiões. Informe e bloqueie conflito em vez de presumir vaga.

- **Progresso jogável de Kanto e Kalos:** siga [a métrica por fase](docs/KANTO_KALOS_PROGRESSO_JOGAVEL.md). Ao concluir uma fase, atualize o registro com o aceite, a evidência e a revisão. No aviso de conclusão, informe o percentual jogável comprovado e quanto falta para 100%; se a conclusão foi apenas técnica, diga que a barra jogável não mudou.
