# B01e | prova nativa do sinal de Leon e escolha no pátio (parada)

O [workflow YAML](B01E_STARTER_SCRATCH_WINDOWS_DRAFT.yml) **não** está em .github/workflows. Não ativar antes da vez exclusiva de Windows. Ele fixa o último contato/retorno de Leon (47331329398), o artefato emitido e seu hash apenas como evidência de regressão. **O conteúdo do recibo externo não é passado ao Game.exe e nunca libera a entrega.**

Três processos Game.exe e perfis descartáveis independentes, com Kanto/Decades compilados uma vez:
- Negativo: colocar o avatar no pátio sem efetuar o encontro. A ação detecta Leon, mas não abre o menu ou concede Pokémon.
- Time cheio: seis membros em memória, 172 passos e quatro travessias reais, novo contato frontal em Wedgehurst e retorno real. A ação de pátio não abre menu, não substitui ninguém, não registra a espécie no Pokédex nem envia ao PC.
- Concessão: novo perfil, novo encontro em Wedgehurst e retorno físico. A ação em Postwick abre janela normal do Essentials; ver a janela, enviar seta para baixo e confirmação física ao processo próprio, depois confirmar novamente. Exigir Scorbunny nível 5, Tackle/Growl, um novo membro, somente o registro esperado de Pokédex e zero segunda concessão ao repetir a ação.

O processo Windows pode receber teclas apenas com foco da janela Game.exe do próprio Job e teclas liberadas; a prova para se o foco divergir. Os assets stock dos três Pokémon e Leon são comparados antes/depois aos blobs fixos de Decades. Sem save, batalha de Hop, estação, portão da Weald, publicação ou instalação; restaura o índice/grafo e cópias dos mapas antes de publicar somente o recibo de prova. A rodada leve atual faz apenas checagens sintáticas; o funcionamento dos menus no engine ainda não foi demonstrado.
