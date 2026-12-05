# UN03: fonte das equipes e dos eventos ainda não liberada

O inventário é limitado ao Decades fixado, aos contratos do projeto, nomes de arquivos e PBS de tipos/partidas/itens, além de nomes de áreas no PBS. Não executa o doador, não lê seus eventos nativos nesta rodada e não importa equipes ou artes. Um tipo rotulado B2W2, uma batalha genérica de Battle Mode ou um nome parecido não prova o desafio de White BW1.

## O insumo que falta para cada passagem

- **Cilan, Chili e Cress:** referência verificável da primeira batalha de Striaton em BW1, por líder: equipe, níveis, movimentos e versão. Para gráficos, arquivo original identificado e condição de uso/crédito daquele arquivo; não trocar pelas folhas B2W2.
- **Running Shoes (Rota 2):** posição/autor do evento, pré-condições, entrega/ativação e comportamento em reentrada, vindos de referência BW1 ou de adaptação explicitamente documentada.
- **Cut:** prova do evento de entrega e da barreira regional. Uma definição de HM/TM que ensina CUT no catálogo não prova a entrega de Unova ou o vínculo com a Trio.
- **Dream Mist / C-Gear:** prova da ordem de resgate e retorno, do responsável pelo recebimento/entrega e da condição para entregar só uma vez. Não precisa copiar os diálogos, distribuir ZIPs ou habilitar rede.
- **Aceite geral:** origem da Juniper BW1 e termos dos retratos/overworlds de Bianca e Cheren permanecem na [matriz UN01](UN01_RECONCILIACAO_ACEITE.md), separados da simulação e do perfil descartável. Não abrir UN03 enquanto esses requisitos e a integração forem pendentes.

Se uma referência concreta for fornecida, começar pela identificação da versão, origem e pelo evento de verdade esperado; continuar somente o recorte elegível. Não rodar novamente Windows ou estática só porque não veio nova evidência.

## Referências BW1 reconciliadas (05/12/2026 UTC)

O resultado negativo do Decades continua válido para arquivos doadores. O [guia oficial de Pokémon Black e White, pp. 66–75](https://www.scribd.com/doc/122913737/Pokemon-Black-and-Pokemon-White-Official-Game-Guide-pdf) permite separar a mecânica do jogo de origem dos arquivos eventualmente importáveis. Nenhuma arte, mapa, diálogo ou script foi retirado do guia.

- **Running Shoes (pp. 66–67):** na chegada de Accumula à Rota 2, a mãe liga pelo Xtransceiver e entrega os tênis. A recriação usa texto próprio e a habilidade nativa de correr; não importa o aparelho de comunicação nem força o modo de corrida. Para quem já corre, mantém a capacidade e registra só o reconhecimento local do evento. A posição (18,31), um passo ao norte da chegada no desenho autoral, é de QA, não uma coordenada de BW1.
- **Striaton (pp. 69–70):** Lillipup nível 12 para os três líderes; Chili usa Pansear, Cress usa Panpour e Cilan usa Pansage, nível 14. O guia destaca Work Up no Lillipup e, respectivamente, Incinerate, Water Gun e Vine Whip nos parceiros. É referência de composição e golpes destacados, **não** ficha completa de quatro golpes nem aceite de arte. Bianca da Rota 2, Cheren opcional da Escola de Treinadores e Cheren da Rota 3 são eventos distintos; não remapear o contrato do CH02 para a escola.
- **Cut, Dream Mist e C-Gear (pp. 71–75):** após a Trio, Fennel encaminha o jogador ao laboratório, entrega HM01 Cut e pede Dream Mist. O acesso inicial ao Dreamyard e a área além da árvore são distintos. Após o episódio de Munna no Dreamyard, voltar a Fennel para receber C-Gear. A sequência de referência situa a ida à Rota 3 após essa entrega; ela é referência de adaptação, não uma nova flag no G01 nem um recurso de rede. Preservar a regra regional para uso de Cut.
- **Ainda bloqueado:** licença/crédito por arquivo, Juniper BW1, inventário completo de golpes e liberação formal de UN01/UN02. Não montar Striaton, ginásio, Dreamyard ou Castelo de N.

### Recorte de QA: tênis da Rota 2

Primeiro validar a regra Ruby em fonte. Depois, no perfil descartável de 216 mapas, acoplar um único evento de toque em (18,31) apenas à Rota 2 de teste, sem registrar novo ID, mudar soleiras ou substituir as portas. Provar no Windows: bloqueio antes de N permanece; cruzar do Accumula e acionar o evento; retornar e cruzar de novo sem nova entrega; reabrir save descartável, conferir a corrida, o progresso anterior e a não repetição. Incluir perfil que já podia correr e configurações de corrida intactas. Android/JoiPlay requer gate próprio depois da prova nativa; não presumir equivalência de entrada ou de salvamento. Nenhuma etapa exige save pessoal.

## Aceite por encontro, em fonte

O guia oficial BW1, pp. 67, 69 e 70, sustenta nove variantes de equipes (três por encontro): Bianca da Rota 2 tem Lillipup nível 6 e o inicial em desvantagem nível 7; o Cheren da Escola tem Purrloin e o inicial em vantagem, ambos nível 8; o líder do primeiro ginásio tem Lillipup nível 12 e o macaco em vantagem nível 14. A tabela registra só os golpes destacados na p. 70, não inventa slots faltantes. A luta da Escola é uma referência separada, não substitui Cheren da Rota 3 no CH02. Sem PBS, mudança de contrato partilhado, montagem, balanceamento do Blue ou prova nativa de batalhas novas.

## Golpes BW1: dados fixados e limites

Conferidos IDs de treinador 11–13 (Striaton), 287–289 (Escola), 498–500 (Bianca Rota 2). São IDs do cartucho de referência, **não MapIDs**. Cruzamos a [extração de Pokémon Data](https://github.com/Scotts-Thoughts/pokemon-data/blob/96107bb60fc031b699602483ce67fe201443af1d/trainers/black_white.js) com os IDs numéricos do [PokeFeur vanilla White e Black em inglês](https://github.com/JonatanUHC/PokeFeur/blob/012259145f9f29fb33d64ecc218dff1c966bb1fd/bw_vanilla_data.js); os 18 Pokémon das nove variantes coincidiram em espécie, nível e golpes ocupados. Não guardamos extrações completas nem redistribuímos arquivos doadores. Os líderes têm dois golpes por Pokémon nessas tabelas, não quatro; fontes que completam a lista com golpes adicionais não são utilizadas. Os rivais têm três por Pokémon. Itens do treinador e item equipado são campos separados; não alteram economia ou balanceamento de Blue. A batalha da Escola continua separada do Cheren Rota 3 do plano regional; nenhum bloqueio novo foi aplicado. Sem PBS ativo, arte, abertura de mapa ou validação no motor. Próximo recorte elegível após o workflow verde: preparar Bianca na Rota 2 em QA, isolada antes de habilitar qualquer mapa novo, e checar os IDs dos golpes na base do motor; direitos de sprites e integração continuam separados.
