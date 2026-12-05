# A04aa · Itinerário fechado de Mesagoza para a Academia

## O que ficou provado no Windows

[A04z, execução 47487691178](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47487691178/job/145573034734),
commit `db1fa42cb78a103f6fc2e20bcf577e5a8da2d2e8`: após compilação do Kanto e
montagem descartável do duelo, o marcador `MAPID_PALDEA_A04Z_MESAGOZA_SOUTH_NATIVE_WIN_LOSS_ROUNDTRIP_OK`
registrou vitória real com Fuecoco e derrota real com Quaxly sem blackout,
quatro transferências físicas por toque (duas idas/voltas), seis recusas nos
limites fechados e zero saves. Somente o recibo foi enviado; o mapa não foi publicado.
A04g já comprovava subida/descida, mas com cidade isolada e fachada fechada.

## Próxima prova: fronteira cidade–Academia

Em memória, revalidei o mesmo índice original (221 registros), as duas paletas
autenticadas (Outside e Museum interior), as reservas de **8002** e **8031** e os
hashes dos RXDATA do A04y. A chegada A04z em Mesagoza `(26,42), norte` tem
**33 passos para o norte** até a fachada `(26,9)`, cruzando seis tiles da escadaria
`y=17..12`; outros **33** fazem a volta. Separadamente, no saguão,
`(15,22) → (15,9)` e volta somam **26** passos. Total: **92 passos estáticos**.
Não existe o passo que cruza a porta entre mapas. Os quatro caps externos da
cidade, a porta `8002 (26,8)` / `8031 (15,23)` e as seis escadas decorativas
internas continuam sólidos. Nenhum ator, evento, save ou instalador é alterado.

## Critérios que ainda bloqueiam o avanço

- **A04:** testar, quando o controlador liberar Windows descartável, continuidade
  do confronto A04z, chegada pelo sul → praça → escadaria → porta → saguão → retorno
  físico controlado. Confirmar as cores/colisões de ambas as paletas na montagem;
  trava fria, direções corretas na saída, sem travar em visita/retorno, sem
  guardar save real, sem abrir oeste/leste. A cura isolada já passou, mas o
  respawn real em ponto seguro ainda não foi provado. Loja/fábrica e LP não
  podem ser inventados para fechar a etapa.
- **A05:** não iniciar a Caça automaticamente ao entrar no saguão. Antes, autenticar
  a sequência escolar, poses e ativos de seus donos (em especial Clavell, sem
  substituto genérico), cenas/condições do original e dados de save em perfil
  descartável. Os três arcos podem liberar em paralelo *após* o disparo
  confirmado, sem exigir Katy. Para oeste/leste, provar ida e volta nativa aos
  limites reservados **8013/8014** após esse estado real, mantendo outras rotas
  fechadas; não criar viagem ou voo que ignore os gates.

Este recorte é preparação de teste, sem nova reserva, escrita de mapa ou ativação;
Paldea continua em **12/88** terrenos-fonte e **2/20** fases aceitas.
