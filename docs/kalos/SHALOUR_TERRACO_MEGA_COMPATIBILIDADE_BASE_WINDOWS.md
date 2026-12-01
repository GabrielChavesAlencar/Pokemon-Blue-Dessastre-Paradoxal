# Terraço da Torre: a incompatibilidade da Lucarionite na base Windows

O [trajeto anterior](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/46726199758) já chegou ao terraço. Esta prova separada usa o evento original 1801 de Korrina, com a vitória anterior do Conselho e o Rumble/vitória da líder previamente comprovados. Caminha fisicamente desde (12,15) ao evento (12,5), conversa sem e com o marcador descartável e retorna; são 18 passos em um único mapa descartável. A ficha da sucessora do terraço é Lucario 32 com Lucarionite e Mega Ring na mochila da treinadora, não a ficha da líder do ginásio.

A base fixa contém Mega Ring e Lucarionite, mas os vínculos reais das formas do Lucario são MEGAITE (forma 1) e MEGAITEZ (forma 2). A sonda consulta os métodos nativos em dois objetos separados, sem adicioná-los à equipe: Lucarionite não dá forma elegível; MEGAITE deixa o objeto elegível à forma 1, sem transformar. Assim o empréstimo definido pelo jogo original retorna nulo e a conversa não chega ao anel, duelo ou presente. Outra conversa confirma o mesmo bloqueio, sem alterações de inventário, equipe, flags ou contagem de Megas.

Não substitui pedra, ficha ou tabelas compartilhadas, não testa o Low Sweep da galeria e não concede anel, Mega, Lucario ou prontidão de campanha. Sem integração ou publicação.

Recibo: KALOS_WINDOWS_SHALOUR_MEGA_STOCK_NATIVE_OK:LUCARIONITE_REJECTED_MEGAITE_FORM_ELIGIBLE_NO_RING_OR_TRIAL.
