# Kalos: abertura de 11 mapas em um só perfil Windows QA

O passo da CI usa o jogo criado, exclusivamente no runner hospedado, pela
receita anterior fixada em `e53a9b9f2ec1b9c222133f79efc2a7e525b4cb75`.
Não usa diretório pessoal nem transforma o resultado em instalador.
As verificações menores que já existiam continuam independentes.

- A montagem lê o índice físico e exclui suas entradas, todos os mapas do
  diretório Data (inclusive eventuais órfãos), a faixa protegida a partir
  de 442, os IDs 276–279 em análise e os aliases privados 297–299 das
  outras provas. Só cria 11 aliases na cópia temporária da receita
  exata. Não grava a numeração no registro e não aceita copiar esse
  overlay para outra base. A leitura de MapInfos precisa conservar
  integralmente cada entrada antiga; o runner também verifica pelos
  SHA-256 que nenhum dos mapas antigos foi regravado.
- A geometria autoral é a mesma do gerador existente. As duas paletas
  instaladas, seus oito autotiles, as tabelas de passabilidade, prioridade
  e terrain tags são verificadas por conteúdo. O caminho usa as vinte
  portas nativas planejadas para os onze mapas.
- A prova pretende caminhar do Quarto ao Centro Pokémon e ao Ginásio
  de Santalune, voltando à praça de Santalune: 282 passos regulares e
  18 transferências por toque na rota, sem reposicionamento após o
  spawn inicial. A conversa na praça precisa conceder Chespin e a
  carta; a passagem para a R02 deve negar a travessia até a entrega
  real para a mãe. O evento original do Centro cura o mesmo parceiro
  ferido e grava as coordenadas nativas de cura, que permanecem
  após sair do Centro/Ginásio. Só as respostas aos diálogos são
  automatizadas; não se injeta inicial, cura ou passe. Encontros
  aleatórios ficam desativados para isolar o percurso.

**Como ler o recibo:** o teste estrutural não é a prova de execução.
O marker `KALOS_OPENING_11_NATIVE_OK:STARTER_LETTER_CENTER_GYM_CONNECTED`
só aparece no fim do Game.exe. A prova não exercita batalha de Viola,
tela inicial, persistência, respawn após blackout, viagem entre regiões,
Android ou instalação oficial. O checkpoint conferido é o campo nativo
do Essentials em memória, não um registro regional de blackout.
Nenhum arquivo de teste é publicado ou transferido para a instalação.

Testes locais cobrem a geometria e as 20 ligações tipadas. Nenhuma contagem
de mapas legados é assumida: o hash e a inspeção do índice do runner são
as referências. Quando as imagens legítimas
dos dois papéis já estiverem disponíveis em uma pasta local autorizada,
`KALOS_AUTHOR_QA` também permite provar a estrutura contra os bytes dos
doadores, sem abrir o jogo.
