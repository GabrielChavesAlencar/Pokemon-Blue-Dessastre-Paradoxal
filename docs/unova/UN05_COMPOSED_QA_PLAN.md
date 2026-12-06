# UN05 — portões de aceite composto

Esta fase trata **Black/White 1** e reserva a campanha, a publicação e 4040. Os ensaios isolados documentados em [UN05](UN05_NIMBASA_DRIFTVEIL_PREFLIGHT.md) não garantem que os estados passam corretamente de uma cena à outra. Marque a fase como aceita no Windows apenas quando os agrupamentos abaixo testarem a passagem real desses estados. O perfil normal de 990 mapas, as outras regiões, os sete mapas do piloto e os saves pessoais não entram na escrita dos ensaios.

| Parte | Sessão descartável | Verificação de continuidade |
| --- | --- | --- |
| A | Gatilho de Bianca no norte de Castelia → Cheren no deserto da Rota 4 → contato com Juniper → Nimbasa | Derrota não avança; dois rivais vencidos no mesmo estado; Ultra Balls uma vez e ida/volta pelo limite em coordenadas nativas. Sem liberar Desert Resort por engano. |
| B | Nimbasa: resgate do Day-Care Man → Bicicleta → revelação e luta contra N → carrinhos/4 treinadores → Elesa | Uma bicicleta; não reconta revelação e entrega; liga as marcas reais anteriores sem supor animação visual de roda-gigante. Bolt e esmeralda uma vez; TM QA reutilizável sem alterar TR original. Teste a recusa temporária na entrega sem exigir nova luta. |
| C | Cheren na Rota 5 → Alder → dupla contra Sarah e Billy → ponte → Driftveil | Um time rival real, outro como parceiro temporário; deixa de ser parceiro ao sair; não baixa antes da dupla. Colisão com a ponte levantada e ida/volta físicas quando baixada; conversar no destino é o que marca chegada. |
| D | Atribuição em Driftveil → Cold Storage → gelo → Zinzolin → quatro lutas do jogador → relato de Cheren e custódia → liberação por Ghetsis | A porta requer a missão e a chegada. Perder não conta. O jogador e Cheren têm contribuições separadas. A liberação ocorre do lado de Driftveil, não no gelo, e ainda não concede Quake. Retorno seguro. |
| E | Entrada de ginásio após a liberação → patamares e treinadores → Clay → saída → contato perto da Chargestone Cave | Checa acesso bloqueado antes da liberação. Os elevadores têm retornos independentes de marca. Quake e esmeralda uma vez na vitória; Bulldoze reaparece só no contato posterior, sem trocar TR stock e sem abrir a caverna antes de comprová-la. |

Montar apenas os MapIDs homologados e conferir suas referências no registro central. Não copiar um MapID de fonte nem criar casa de NPC sem função. Usar a folha Kanto fixada e somente placeholders Kanto autorais já aceitos enquanto faltarem sprites finais; não usar a paleta BLUE. Cenas de Musical/família e animação de roda-gigante não podem ser exibidas como prontas sem teste específico; trate as opcionais como inventário separado da prova principal, mantendo as funções necessárias ao roteiro.

Registre por parte as versões, decisões reais, negativas, transferências, ganhos regionais, integridade dos mapas stock e qualquer escrita descartável. Marshal não é prova de Continue do disco. Um fixture pode preparar **o início** de cada parte, mas não pode preencher artificialmente uma conquista interna dessa parte. Sem campanha pública, Android, instalador ou aprovação visual implícitos. Só depois dos portões é válido rever a contagem de 5/12 para 6/12.

## Resultados compostos confirmados

- **A — aprovada no Windows:** [47711895910](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47711895910), job 146279280080, `18cc530`, `UNOVA_UN05_COMPOSED_A_ROUTE4_NIMBASA_NATIVE_SCRATCH_OK`. Bianca e Cheren tiveram derrota e revanche reais `[2,1,2,1]` no mesmo estado regional; Juniper acrescentou 10 Ultra Balls uma vez; quatro travessias nativas e nenhum save. O ponto anterior de Castelia foi preparado, sem liberar Rota 5, Desert Resort ou campanha.
