# K14 · Diantha, Hall regional e AZ: prova de fonte independente

[GitHub Actions 47318238869](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47318238869) · [revisão testada](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/commit/f83e6c287bd6a13b0482bf7bf1f7af7c84f00406)

- A arena de Diantha depende das quatro vitórias na mesma tentativa. O teste confirma recusa com pedra/formas incompatíveis ou Mega desligada e derrota encerrando a tentativa. Uma vitória antiga sem equipe registrada não abre o Hall até uma revanche válida. O teste aciona a checagem real de Catálogo/Mega com dados modelados; não força uma forma nem verifica Mega Evolução no motor.
- **Correção:** Hall e AZ compartilham o ID de evento **5401**, mas só aceitam o respectivo objeto de autoria diante do jogador: balcão **(11,9)** e pátio **(13,7)**, com nomes próprios. Durante as confirmações estado, contato e tentativa precisam se manter. Se o time vencedor muda durante a confirmação, o balcão não arquiva outra equipe. O time original é copiado por campo e não compartilha os nomes mutáveis com o registro da tentativa.
- Uma ficha que não pode ser lida não é sobrescrita. Tentativa duplicada não cria outro Hall. Perder para AZ mantém a equipe arquivada e permite tentar de novo; vitória abre apenas o memorial local e não concede Liga global.

A entrada, as vitórias da Elite, o motor e os contatos são modelados em testes independentes. O workflow não monta o Hall, não executa Game.exe, não confirma acesso à Liga desde R18, não decide o clímax X/Y e não significa que a campanha inteira foi terminada no jogo.
