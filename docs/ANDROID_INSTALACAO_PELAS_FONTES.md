# Instalar Pokémon Blue no Android pelas fontes originais

O ZIP inicial contém o atualizador e este guia. Ele não contém mapas,
gráficos, áudios, executáveis do jogo ou saves. O atualizador baixa a receita
publicada no GitHub do Blue e obtém os arquivos da base Decades, de Kanto e de
Hoenn das fontes já fixadas e verificadas pelo instalador do projeto.
O inventário de instalação de Hoenn registra caminhos, tamanhos e hashes.
Cada receita que acrescentar recursos deve atualizar esse inventário com os
registros da revisão original já auditada.

## Primeira instalação

1. Instale o JoiPlay e o RPG Maker Plugin. No Termux, instale Python, Git e
   libarchive para ter o comando bsdtar. Conceda ao Termux acesso ao
   armazenamento compartilhado com termux-setup-storage.
2. Extraia o ZIP em uma pasta nova no armazenamento compartilhado. Feche o
   JoiPlay e execute lá:

       python ATUALIZAR-ANDROID.py

   O próprio atualizador escolhe a receita oficial mais recente, baixa os
   arquivos necessários e prepara uma pasta terminada em -Compilar-Fontes.
3. Adicione ao JoiPlay somente o Game.exe indicado pelo atualizador para
   compilar. Abra-o uma vez e espere fechar. Execute o atualizador de novo.
   A pasta final Pokemon-Blue-Android é criada após a verificação. Adicione o
   Game.exe da pasta final ao JoiPlay e use esse atalho para jogar.

Na primeira instalação, o Termux precisa de Internet e espaço para baixar as
fontes e preparar a pasta de compilação. A compilação inicial no JoiPlay gera
os dados do motor.

## Atualizações seguintes

Com o JoiPlay fechado, execute o atualizador na pasta do instalador ou na
pasta final. Para exigir uma atualização sem copiar a instalação inteira:

    python ATUALIZAR-ANDROID.py --sem-copia

Numa revisão compatível, o atualizador verifica a instalação registrada e
troca somente os arquivos da atualização, com backup somente do que for
alterado. Não refaz a compilação integral para a correção de Vermilion.
Saves e mapas não entram nesse conjunto. Se o passo for interrompido, feche
o JoiPlay e rode novamente o mesmo comando. Uma pasta de compilação antiga
não é usada nem apagada pelo modo sem cópia.

O atualizador informa quando não há uma atualização compacta para a sua
versão. Nesse caso, ele não monta outra cópia automaticamente. A primeira
instalação, em pasta nova, continua com o procedimento acima.

Para indicar a pasta real usada no JoiPlay quando ela fica em outro local, use:

    python ATUALIZAR-ANDROID.py --sem-copia --game-dir "/caminho/da/pasta/do/jogo"

Depois que o atualizador confirmar a instalação, continue usando o atalho
do jogo que já estava cadastrado no JoiPlay.

Este fluxo cria um canal de instalação pela fonte. A edição 247 e as
instalações pelas receitas K05/K06 conservam seus atualizadores e seus
procedimentos de migração. Para começar pelo novo instalador, use uma pasta
nova. A verificação automatizada roda no Windows, e o teste em aparelho
JoiPlay continua adiado.
