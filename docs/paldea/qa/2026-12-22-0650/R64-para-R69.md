# Paldea QA: R64 → R69, pacote direto

Bancada, não aplicado. Verificar os 109 pins no clone antes de qualquer gravação; 71 confirmados com cópia local idêntica. Nenhum pin de aparelho foi verificado nesta bancada.

## Payload na ordem de transporte (boot por último)

- Data/blue-paldea-integrated-qa/PaldeaOpenPortoSouthQuay8007QA.rb: 8fadb55434329d10ec6be9606825c273d579e288b8dbd2bfbd288af8e1b0ec81
- Data/blue-paldea-integrated-qa/PaldeaGroundItemsR67ExtQA.rb: b7aefbf1f8fcf9de85ed6db73ca149c5518a38ab44a1810709351f49a0252864
- Data/blue-paldea-integrated-qa/PaldeaRouteTrainerR68PalomaQA.rb: aca95ce223f2e6d320fcc8151f0838fadf2dc3a69673233a380b698b1554740b
- Data/blue-paldea-integrated-qa/PaldeaOpenPocoPathEastField8028QA.rb: 271cbe471240350fdf9e2b920e2b123f34b896d3c4c2233f3c7ff68d6fd44c2b
- Data/kalos-android-boot.rb: 1ad3c3d89b1b8ef860cd18084491ac8358d61c5224abc6e0b4c784132c2b7bb1

## Reversão

rollback.r64-boot.rb contém o boot R64 byte a byte (f66d1a2d933df6e17e52ee8b3ff3220a8b144a412db48857ae1cc41d2b448b85). Só restaurar quando o boot ativo for o R69 esperado. Não apagar arquivo pré-existente; somente novos módulos criados nesta operação e ainda idênticos ao pacote.

## Exclusões

- Loader intermediário R65 não é carregado pelo boot final e não vai no payload nem no preflight.
- Módulos preexistentes da R64 ficam intactos para reversão.
- Medali já presente não é reenviado. Mapas, gráficos e dados são pins de leitura, não payload.
- 133 treinadores e 63 fichas/62 elegíveis previstos. Nenhum save no conteúdo. Não houve teste no POCO.
