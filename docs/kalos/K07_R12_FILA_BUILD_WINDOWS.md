# Kalos K07 · Fila do build-only Windows da Rota 12

**Só na fila.** Nenhum workflow Windows disparado por este registro. O instalador tem prioridade e ocupa a vaga única. Usar somente Windows hospedado descartável, sem `--play`, sem salvar e sem transferir nada para o jogador.

| Pin | Valor |
| --- | --- |
| Ramo autorizado do chamador | `refs/heads/qa/mapid-regional-travel-kalos` |
| Cabeça atual verificada (também receita do instalador) | `b6315916340adb316231dd5329596bcc50d4bfe5` |
| [Commit chamador destacado](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/commit/b936d8a024a11ecf492e74110c3a9cff5cda2047) | `b936d8a024a11ecf492e74110c3a9cff5cda2047` |
| [Workflow reutilizável](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/f1791eedbaf46598d2869359993c6a747f83707a/.github/workflows/kalos-r12-parent-build-only.yml) | `f1791eedbaf46598d2869359993c6a747f83707a` |
| Manifesto da árvore compilada do [job original](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47244814393/job/144745255073) | `399d194e9e66d12b1662dee6b5a911bdb338eedfa6945f06fdda86b9bf76e376` |
| Arquivo FRLG original fixado | `48883c8217bcd9e7fa1b9446bddaa9db5f9715a7ba73ac02785b6660769e2683` |
| Mesa nativo de compilação fixado | `da0f71d9181b672c1918f3c342f11118c687f6059a46b16502845160733cc388` |

O menor caminho é o coordenador conferir a cabeça do ramo de novo e fazer fast-forward **sem force**, do pai exato para o commit destacado. Não recriar, mesclar nem editar a mensagem desse commit: a condição deliberada da rodada usa tanto o pai exato do evento de push quanto a mensagem `Kalos R12: opt-in for isolated build-only audit`. O par de arquivos alterados é apenas `.github/workflows/mapid-r12-build-only-opt-in.yml` (novo) e a condição do job legado em `.github/workflows/mapid-qa-regional-kalos.yml`. O legado é pulado **nesse push exato**, já que disparava a antiga prova Windows em qualquer push no mesmo ramo; não se altera código do instalador, comportamento do workflow em outros pushes nem permissão de outros ramos. Se a cabeça tiver mudado, parar e revisar a colisão antes de qualquer atualização.

**Aceite:** localizar execução do chamador para o commit destacado, confirmar que o job legado não alocou Windows. O log do build-only precisa emitir `KALOS_R12_AUTHENTIC_PARENT_MANIFEST_OK` e `KALOS_R12_AUTHENTIC_EVENT_DELTA_AUDITED maps=4 ports=6 surf_plan_legs=2 parent_unchanged=1 gameplay=0 uploads=0`. Shalour 5140, R12 Oeste 5120, R12 Leste 5119 e Marina 5042 são IDs já cadastrados. A execução monta no runner, confere toda a árvore, extrai o doador controlado e remove o delta destacado. Não há artefato, install real de usuário, upload de arte ou jogo compilado, e o teste do motor exige autorização distinta.

`KALOS_R12_PARENT_PIN_MISMATCH no_export=1` é uma recusa real: diagnosticar reprodutibilidade do build limpo (o pai tem 990 mapas), **nunca** aceitar o SHA calculado no próprio runner como nova confiança, trocar pelo instalador recente de 991 mapas ou declarar a porta aberta. Se a política ou a revisão da origem negar o job, manter na fila com o motivo.

**Depois de aceite:** pedir ao coordenador autorização do próximo slot e escopo nativo, ainda em perfil descartável, usando a partir da própria receita o comportamento legítimo Torre/Insígnia/MO/Lapras. Acompanhar recusa antes da obtenção, Surf nativo nas duas margens, volta a Shalour e nenhum caminho por monotrilho como substituto. Não transportar runtime, save ou provedores falsos para o PC do jogador. O checklist completo está em [SHALOUR_R12_COUMARINE_PERFIL_DESCARTAVEL.md](SHALOUR_R12_COUMARINE_PERFIL_DESCARTAVEL.md).
