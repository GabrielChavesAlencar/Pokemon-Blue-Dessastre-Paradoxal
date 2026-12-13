# Unova BW1 — Rota 2 V2 e reconciliação dos 47 interiores

## Contagem

**1/125 montado; 1/125 confirmado no motor.** A [Rota 1 V5 no Game.exe](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/49168462410) comprovou 12 travessias, medidor, encontros e duas reaberturas em save descartável. Não foi publicada no jogo principal.

## Rota 2 V2 — análise de fonte, ainda não montada

- A geometria de 64×64 aponta MapID 4047. A base de QA de 32×34 é outra geometria. O PNG aprovado corresponde à assinatura `output_sha256.map` do JSON; nem a prancha nem a arte anterior substituem o PNG.
- Preservar Accumula 4005/evento 3, condição `BlueUnovaRoute2Passage.unlocked?` após N, retorno, tênis/evento 2 e Bianca/evento 3. Proteger também o retorno de Accumula à Rota 1 V5 quando os deltas forem combinados.
- O verificador de fonte compara dois cenários usando apenas os centros das células do polígono da trilha. Ignorando os desníveis, a trilha conecta (24,40) a (51,1); tratando as três bordas visuais como candidatas a salto só para sul, o percurso de Accumula para o norte fica interrompido, embora o caminho inverso exista. Isso identifica o que investigar, não prova que o mapa jogável deva ter esse bloqueio.
- O próximo passo é auditar o contorno e a altura dos acessos laterais para achar uma passagem em nível ou uma escada realmente conectada. Não tratar grama ou contornos decorativos como rota de retorno sem validar altura e colisão. Não liberar Striaton (4066) por abertura no desenho, nem ativar o bloco de Strength/atalho sem evento aprovado. (51,0) continua fechado.

## Reconciliação dos 47 interiores

O índice do arquivo fornece 47 PNGs e 46 geometrias visuais, sem atribuir MapIDs. A comparação com o registro central de QA encontrou 78 reservas Unova BW1, sem novos IDs individuais para os níveis/alas abaixo. As referências são **candidatas para conferência de dono**, não novas atribuições:

| Fichas | Local | Registro de referência / cuidado |
|---|---|---|
| 01 | Portaria Norte de Castelia | 4010 é a cidade, não o interior da portaria |
| 02–03 | Torre Celestial 4F e terraço | 4012 é o complexo; andares a conferir |
| 04 | Ginásio da Skyla | 4033, reserva do ginásio de Mistralton |
| 05–07 | Twist Mountain 3F a 1F | 4069 é o complexo; nenhuma atribuição por andar |
| 08 | Ginásio do Brycen | 4025, reserva do ginásio de Icirrus |
| 09–15 | Dragonspiral 1F a 7F | 4017 é o complexo, não sete IDs |
| 16–21 | Castelo Relic, 1F e B1F a B5F | 4046 é o complexo, sem atribuição por nível |
| 22 | Ginásio da Iris (White) | 4042, reserva do ginásio de Opelucid |
| 23 | Sala de Drayden | 4041 é a cidade; verificar a saída estimada e o dono da sala |
| 24 | Portões das Insígnias | Conferir no trecho de Rota 10 (4055)/Victory Road (4074); não vincular sem prova |
| 25–31 | Victory Road 1F a 7F | 4074 é o complexo; andares e exterior não são sete IDs provados |
| 32 | Recepção da Liga | 4045 é a Liga; verificar a saída estimada |
| 33–36 | Salas de Shauntal, Grimsley, Caitlin e Marshal | 4022 é a reserva da Elite, não quatro reservas individuais |
| 37–38 | Câmara sob a praça e arena de Alder | 4045 é referência da Liga; a arena não tem JSON de geometria |
| 39–47 | Andares e salas do Castelo de N | 4040 permanece reserva do complexo, sem ativar acesso ou encontro |

Nenhum MapID foi criado, alterado ou consumido nesta análise. Usar os brindes, diálogos, guardas e ligações da montagem de QA como referência; as fichas de arte por si só não os implementam.

### Alternativa lateral medida na arte V2

A proposta estática usa 21 células adicionais, medidas ao lado das bordas visuais na arte aprovada: flanco oeste no desnível baixo e flanco leste nos dois desníveis altos. Dá 82 passos ao norte e 72 de volta respeitando as bordas de mão única. A saída norte e Strength seguem fechados. Ainda exige encaixar os eventos de Accumula/Bianca/tênis e conferir o limite do atlas. Não conta como montagem.
