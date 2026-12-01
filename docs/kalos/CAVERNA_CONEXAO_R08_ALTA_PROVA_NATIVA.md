# Túnel sul da Caverna de Conexão e Rota 8 alta

A fase parte do [resultado nativo da ponte R07](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/46634125142).
Não instala nem incorpora a mudança de identidade de Snorlax ao
runtime compartilhado. Uma nova cópia Windows hospedada semeia
aquele progresso **só como pré-condição QA**, não luta de novo.

A fonte autoral `scripts/regions/kalos_connecting.py` acrescenta
o túnel sul de 29×19 e a encosta alta. No doador original de
Mt. Moon 1F (papel 36 no recibo Kanto) a paleta é `Caves`,
com chão 610 (máscara 0, tag 0, prioridade 0) e parede 513
(máscara 15, tag 4, prioridade 0). O ensaio confere o PNG,
os seis autotiles e as três tabelas nativas por SHA-256, depois
adapta apenas as formas originais de Kalos — sem copiar mapa,
áudio ou evento de Mt. Moon. O túnel tem 171 células secas
e exatamente duas portas.

O percurso planejado é **156 passos reais e quatro transferências**,
R07 oeste → Caverna de Conexão → R08 alta → Caverna → R07 oeste.
O letreiro oeste e o da encosta são os já escritos em
`KalosConnecting.rb`. A interação de cura com o cientista é
testada duas vezes: recusar não cura; aceitar cura o parceiro
ferido e não troca o checkpoint nativo estabelecido na montagem
do perfil descartável (não é prova de blackout). O litoral para
Ambrette não tem saída neste lote e a colisão precisa manter
as coordenadas. O portão de origem R07 fica preservado e a
futura prova do Château não recebe seus trainers nem seu marker.

Marcador esperado:
`KALOS_CONNECTING_NATIVE_OK:R07_CAVE_UPPER_R08_ROUNDTRIP_SCIENTIST_CHECKPOINT_PRESERVED`.
A montagem física com doador autêntico e os testes estruturais
passaram localmente; falta a execução do Game.exe. O ensaio não
atesta encontros selvagens, Castelo, caminho costeiro, outro
túnel, Android, saves, ID permanente, integração ou publicação.
