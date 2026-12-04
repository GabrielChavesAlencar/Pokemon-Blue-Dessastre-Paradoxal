# A03d · Escolha real do primeiro parceiro em Cabo Poco

## Origem e limites

A [retrospectiva oficial](https://www.pokemon.com/uk/features/reminisce-on-pokemon-scarlet-and-violet-with-the-pokemon-tcg) situa o encontro com Nemona e os três parceiros em Cabo Poco. O [comunicado oficial em PT-BR](https://press.pokemon.com/pt-BR/POKEMON-SCARLET-AND-POKEMON-VIOLET-AVAILABLE-NOW-Explore-the-Paldea-Re) confirma que **Sprigatito, Fuecoco ou Quaxly** é escolhido antes da jornada, nas duas versões. O [percurso com as cenas](https://bulbapedia.bulbagarden.net/wiki/Walkthrough:Pok%C3%A9mon_Scarlet_and_Violet/Part_1) diferencia apresentação por Clavell fora da casa do jogador, escolha em frente à casa de Nemona e primeira luta na praia. Não confundir com a segunda luta de Nemona perto de Mesagoza, escolha de montaria, passagem da gruta ou mero desbloqueio de viagem.

O exterior de Cabo Poco **8000** contém fachada, pátio e praia e já foi percorrido no laboratório (47251389067). A casa do jogador **8027** permanece referenciada, sem interior materializado neste ramo. O pátio do nosso exterior é apenas candidato até autenticar o evento/o ator e o ponto físico exato. A [árvore fixada de Decades](https://github.com/HazyCrazy/Pokemon-Decades/tree/ff6091b23603b3298ad72a7584b02a51e1d01c0e/Graphics) não tem arquivo que identifique Clavell/Clive pelos aliases examinados entre 1.259 entradas de Characters e 809 de Trainers; uma arte genérica não é prova de identidade. Não se presume que a arte inexista sob outro nome ou fora dessa origem.

## Dado durável, produtor ainda não ligado

`paldea_a03_historical_first_partner.rb` é a interface de domínio desacoplada. Só o dono do futuro evento confirmado (Clavell, oferta inicial, exterior de Nemona, **8000**) pode armar a tentativa; o confirmador e a proposta de concessão devem pertencer ao mesmo quadro de evento nativo e à espécie da opção confirmada. Um cancelamento invalida aquele quadro, sem produzir histórico. A concessão preparada deve entrar na equipe inicial; ela não é executada por esse módulo. O par **concessão nativa + fato inicial** é retornado para a futura atomicidade do evento: em caso de cancelamento/falha não será válido gravar só um dos dois. Enquanto o commit real não existir, o módulo só produz uma proposta em memória; não escreve nem dá Pokémon.

O registro versão 1 usa espécie original, papel de origem e ID de mapa, com campos primitivos prontos para serialização. Os ensaios fazem ida/volta de **Marshal/JSON com objetos sintéticos**, sem acessar arquivos de save, controlar o jogo ou criar migração. Estado sem campo permanece desconhecido; campo corrompido não é aceito. O código não infere a escolha por ordem de equipe, PC, Pokédex, evolução, save legado ou versão Scarlet/Violet; o fato registrado não muda se o monstro tiver saído da equipe. Uma gravação concorrente só pode prosseguir após conferir o estado corrente autoritativo. Nenhuma exportação passa o estado para A04 por enquanto.

## Próxima prova necessária

Autenticar Clavell e confirmar a animação em campo dos parceiros, depois testar a posição e o evento de oferta no exterior original: cancelar; confirmar as três opções reais; preparar a concessão pelo motor; garantir atomicidade e reentrada; reler um estado descartável após trocar, evoluir ou deixar o inicial no PC. Só o evento legítimo, depois dessa prova, poderá produzir em jogo a informação que o A04 poderá consumir. Não abrir atalho para a praia, para o farol ou Mesagoza. A03 continua parcial; o teste da estrada e da luta A04o permanece inalterado.

## Rastreabilidade dos arquivos e prova executada

[CI leve 47379921288](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47379921288) executou 4 testes e 46 asserções sem falhas. Os três arquivos de seguidores são PNG RGBA de 256×256: bytes conferidos com o blob original e SHA-256. Eles ainda não foram posicionados, animados ou montados. A enfermeira exata de Paldea saiu da mesma busca e é uma entrada independente para estudar o balcão de cura de Los Platos; por si só não prova interação.

| Candidato | Blob Git | SHA-256 |
| --- | --- | --- |
| `Characters/NPC_SV_Nurse.png` | `48738162e9611f377cae56a40ca4d8cb76862a69` | `4366424b12c83383fcbb63eaaaf39e54332145d717c8006b4735fb87f27c97e6` |
| `Followers/FUECOCO.png` | `fe0b09b47de44885d5f4cc922ec27d4dcd1ab50f` | `2b97a44333e9c371fb39ac5547d06a593015067ced41287894d7a5fecd20d57a` |
| `Followers/QUAXLY.png` | `d8ed28a2d77675b661a26c86f1889339fcee4365` | `2ded83d33374f650c8b38df51d3e0cf50c67787534be445a92e26ba54a2f5720` |
| `Followers/SPRIGATITO.png` | `3aa88cf7cc99abad83437dee6ed3f0fd3f8c9fd1` | `7aa6d1669b52d3397e636c537aebdd782bc35473d704168f7ae42bdfeb0cbc2e` |

A leitura foi efêmera, sem copiar imagens para o repositório, distribuir arquivos ou inferir licença.
