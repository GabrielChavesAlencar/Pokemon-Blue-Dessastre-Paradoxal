# Creche de Johto — proteção da saída (candidata isolada)

O construtor legado pode gerar o retorno nativo 201 para uma célula dentro das
dimensões da Rota 34 mas bloqueada pelo tileset. O patch reaproveita o verificador
existente de piso antes de montar a sala ou a saída. O chamador deverá fornecer
`route34_tilesets`: a coleção de tilesets da composição **externa** exata (não
apenas o tileset interno). Não extrapolar a compatibilidade para outro mapa ou build.

- Alvo exato: `scripts/regions/johto_authored_day_care.py`, fonte
  `45072d46681c3a55f53237a329f0972f327d19b2`, blob
  `e4e24fc8fb1e54c74cce0ef0173543932c0f702d`; validador existente
  `johto_national_park.py` blob `dba0ca07c369d1cb7c876672cc514d162592777b`.
- `qa/mapid_lab/johto_jv20_daycare_landing_guard.patch` é um patch **não aplicado**
  ao código de campanha. A CI de push aplica o patch em cópia descartável e testa máscaras 15 e 2 em
  geometria sintética, antes de comparar a sala de controle byte a byte. A prova
  separada 47798440103 já usou terreno nativo para máscara 15 e piso seco, sem o
  arquivo de patch. Para o patch, a prova nativa de máscara direcional é opcional
  a partir da fonte exata, que deixou de devolver o link direto esperado na
  tentativa 47799660299. Nenhum espelho ou fonte alternativa é usado.
- Os pontos/IDs de controle são de teste; não reservam MapIDs nem definem uma
  porta real. Nenhuma instalação, mapa, evento, autorização de integração ou
  execução no motor faz parte desta entrega.
