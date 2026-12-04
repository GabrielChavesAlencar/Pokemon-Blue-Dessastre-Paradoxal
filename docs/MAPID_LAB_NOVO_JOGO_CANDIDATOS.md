# MapID Lab: abrir Novo Jogo em 5 regiões, sem fingir um avanço

**Escopo deste ramo:** três candidaturas externas, contrato isolado e API selada
por padrão. Não altera o modo de iniciar de Decades ou Kanto, os saves, a opção
nativa ou os NPCs. Não instala campanhas, não inicia processo no PC, não
escreve correspondentes legados e não distribui o jogo.

## O que falta no executável entregue

Na receita fixada em [b631591](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/b6315916340adb316231dd5329596bcc50d4bfe5/scripts/mapid_windows/runtime_prepare.py#L165-L175),
a instalação monta 990 mapas e registra chegadas de viagem. O
[título](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/b6315916340adb316231dd5329596bcc50d4bfe5/scripts/battle_polish/TitleKanto.rb#L519-L595)
lê outra política: Johto espera o pacote 600s; Hoenn a instalação 700–999 e os
respectivos PBS, não apenas o piloto; Sinnoh espera instalador 442–599 e
BlueSinnohSharedEvents. Kanto já recebe seu próprio gate MapID; Decades
usa o início nativo (9001). Alterar só o nome da opção não muda o spawn e
pode iniciar Decades silenciosamente; não fabricar recibos legados.

| Região | Candidato externo real (mapa, x, y, direção) | Agente verificado | Prova de viagem, não de Novo Jogo |
|---|---|---|---|
| Johto | New Bark (1002, 13, 35, 2) | (1002, 13, 36, 8) | [47191916158](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47191916158/job/144559431225) |
| Hoenn | Littleroot (2000, 10, 10, 2) | (2000, 10, 11, 8) | [47196260264](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47196260264/job/144575106346) |
| Sinnoh | Twinleaf (3002, 18, 18, 2) | (3002, 18, 19, 8) | [47204160820](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47204160820/job/144603615910): chegada e Continue em Twinleaf passaram; falhou depois na confirmação de gravação em Pallet |

A configuração de metadados de Hoenn conhece o interior 2004, mas não prova sua
saída/introdução em Novo Jogo. A casa Sinnoh 3001 não se confunde com Twinleaf.
A referência antiga de Johto (674) não pertence ao bloco 1000. Nenhum desses
interiores entra na candidatura. As três posições externas são alternativas
de laboratório, **não a abertura original**.

## Próxima implementação que exige integração própria

- Receitas MapID devem fornecer digest independente, revisão do runtime,
  hash do catálogo e hash da geometria/eventos compilados; conferir o mesmo
  mapa/identidade e o piso de chegada sem evento automático, com uma via real
  de entrada/saída, sem compilação/ativação pendente. Sem a prova, a opção
  continua indisponível, sem lançar piloto, baixar ZIP ou cair em outra região.
- Usar o mesmo gate no rótulo, na escolha e imediatamente antes de
  `BlueRegionStart.select_and_prepare` (depois de `SaveData.load_new_game_values`
  e antes do mapa), e aplicar coordenadas/orientação somente sob `Game.start_new`
  com restauração dos campos originais. Não tocar em `Game.load`. Se a prova
  mudar durante a seleção, encerrar a tentativa; não iniciar Decades.
- Provar o **Novo Jogo real no próprio menu** em perfil descartável para
  cada região: estado inicial e atual corretos, avatar visível e com passo físico,
  sem clonar time/itens-chave de viagem ou medalhas de outra região, escolha
  local disponível e entregue uma única vez com o trio correto, saída física e
  agente de retorno sem travar, salvar e Continuar na mesma aventura.
  Provar também Decades/Kanto inalterados; testar recibos adulterados, instalação
  parcial e opções bloqueadas. Não promover esse contrato estático a prova
  nativa/campanha jogável.
