# Viola: classificação do líder e TM de Infestation (proposta, não aplicada)

## Classificação do lado oponente

O código do [produto de referência](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/tree/e53a9b9f2ec1b9c222133f79efc2a7e525b4cb75/scripts/battle_polish)
classifica os chefes por nome ou tipo. O identificador de Viola,
`BLUE_KALOS_VIOLA`, não é detectado nem por `BlueCampaign.boss?` nem
por `BlueStory.regional_first_boss?`. Portanto, mesmo utilizando o
grupo autoral inicial, o motor pode aplicar à líder o escalonamento
de treinador comum, evoluções e o ajuste de BST da dificuldade.
A falha do primeiro teste ocorreu na formação efetiva após o carregamento
nativo: ele não registrou as espécies efetivas, portanto não prova
exatamente qual substituição foi usada. A nova prova observa a formação
autoral inicial e a formação efetiva, mantendo as regras atuais
intactas. Um teste que deixa passar evoluções legítimas dentro das
duas famílias **não resolve** a classificação da líder.

Antes de integrar, decidir explicitamente se Viola deve preservar o
elenco autoral de primeiro combate, no mesmo contrato dos outros líderes.
Se sim, aprovar uma classificação estreita pelo tipo exato de Viola,
ou padronizar seu identificador com contrato e regressões de tipos/scripts.
Não mudar a política global a partir do nome "Viola". Ensaiar o primeiro
combate e a revanche em separado, e assegurar que o treinador comum
de Kalos e os chefes de outras regiões conservam os comportamentos.

## Item regional de Infestation

O ensaio nativo confirmou que o item compartilhado `:TM83` do produto
de referência ensina Bulldoze e não deve ser entregue como Infestation.
Proposta **não registrada e sem atribuição**: um item com chave regional
como `:BLUE_KALOS_TM_INFESTATION`, texto visível "TM83 • Kalos" e
`Move = INFESTATION`, produzido de fonte e adicionado apenas onde
tais chaves sejam autorizadas. Essa é uma proposta de identidade,
não uma mudança de PBS e não reserva item nem outro ID.

Verificar primeiro se existe outro item instalado e realmente compatível
com Infestation e se reutilizá-lo preserva o significado/receita.
Se for nova definição, exigir teste de inexistência do identificador em
todos os PBS Windows/Android e qualquer prévia ativa, tipo de máquina
e bolso corretos, ativo gráfico autorizado e hashes preservados dos
itens anteriores. A rotina regional só concede o item verificado uma vez,
mantém registro de prêmio separado da Insígnia e permite tentar novamente
após recusa. Testar nível novo/legado, inventário sem espaço, repetição,
compatibilidade da máquina e preservação de Bulldoze em outras regiões.
