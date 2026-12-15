
# Kitakami: encontros terrestres ao caminhar em Apple Hills e Reveler's Road

Este recorte é um delta isolado de QA. Não inclui executável, instalador ou modificação de save. A topologia é a versão pós-final da Máscara Turquesa; não cria pontes, cortes, terrenos passáveis nem transições.

- Map8065: Apple Hills, exterior aprovado 44. A tabela é somente da pradaria terrestre comum. Applin continua fora deste recorte: no original, sua tabela está restrita ao pomar, e a correspondência física do polígono ainda não foi selada.
- Map8074: Reveler's Road, exterior aprovado 46. Só a pradaria comum, sem imitar substituições de bambuzal, lago/comporta, cratera, terreno rochoso ou encontros fixos.
- Os guardas e pousos entre Mossui, Loyalty Plaza, Wistful Fields e o Salão de Kitakami continuam inalterados. Os mapas vizinhos não são publicados neste delta.
- O ganho de níveis requer o recibo nativo de The Way Home, via a mesma fonte dos duelos de Kieran. Não inferir final a partir de insígnias, nível, edição, nem completar o ato de Teal Mask.
- A mesma tabela nativa de tiles mantém tamanho e comportamento de colisão. Troque somente o registro de cada mapa cujo `MapID`, arte e pré-imagem tenham sido autenticados; nunca copie o array inteiro sobre a instalação principal. Use o mesmo `BluePaldeaHabitat` e vincule os módulos uma vez ao plano composto.

Os pesos são relativos à família terrestre confirmada, preservados proporcionalmente para os Pokémon incluídos. Nenhum conjunto representa 100% das espécies originais da área. As referências e os limites da seleção estão no recibo. O teste de fixture comprova o código; não é jogo rodado no Windows ou no Android.
