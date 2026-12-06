# Paridade regional do MapID Android

O piloto de sete mapas prova o limite de IDs no JoiPlay. Sua instalação tem a base Decades e os mapas de laboratório; **não** contém as campanhas integradas de Kanto, Johto, Hoenn e Sinnoh. Abertura do piloto, validação do instalador e paridade regional são três aceites separados.

## Fontes que servem de referência

- [Instalador MapID Windows fixado](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/424a6226e14617e2dd89a07e9b03bf44ef75b9bf/scripts/mapid_windows/physical_prologue_release.py): verifica 991 IDs, 110 conexões, a adição exclusiva de Elm no 1074 e o provedor físico de Hoenn. Monta áudio regional antes da validação e verifica o resultado compilado. Reaproveitar apenas os contratos e as fontes autorizadas. Não copiar a pasta pronta, o executável do instalador, ou as etapas de Windows para o Android.
- [Atualizador Android estável fixado](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/11f8c81700e617dc778f5730cd1f686ac5196dfb/scripts/android/source_update.py): reconhece os nomes de mapas, mas o inventário gravável de Kanto termina no ID 999 de propósito. Não afrouxar a trava para reaproveitar esse canal no MapID.
- [Empacotador Android estável fixado](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/11f8c81700e617dc778f5730cd1f686ac5196dfb/scripts/android/package.py): o caminho multirregional verifica Kanto e Hoenn e suas cópias de scripts compilados; não certifica sozinho os cinco inícios nem a reindexação MapID. Não publicar o piloto sob o rótulo desse canal.

## Checagens independentes antes de anunciar paridade

1. **Fontes e MapIDs:** montar da fonte fixada, conferir titularidade de cada bloco no registro central, mapas canônicos, conexões e ausência de colisão com mapas legados ou com o piloto. Distinguir quantidade instalada de quantidade jogável.
2. **Cinco inícios:** Decades, Kanto, Johto, Hoenn e Sinnoh. Verificar o título, entrar na região escolhida e preservar escolha de visual/nome e inicial no local correto, não no menu. Não anunciar outras regiões só por terem uma reserva de IDs.
3. **Scripts compilados e áudio:** comparar os plugins exigidos por cada região com o equivalente carregado no JoiPlay. O piloto intencionalmente usa a lista de plugins vazia, então seu boot não comprova a ordem ou a compilação da versão integrada. Confirmar áudio regional no mapa, não apenas no título.
4. **Atualização e saves:** canal, cache, marcador de instalação e saves separados do Android estável. Verificar atualização incremental de uma revisão real para outra e recusa de arquivos com hash ou propriedade divergente; repetir preservando save descartável. A instalação repetida sem baixar de novo verifica somente o caso de mesma revisão.
5. **Entrega:** se houver uma prévia de laboratório antes da paridade, rotular explicitamente como tal. Só anunciar o instalador Android integrado quando todos os gates do escopo anunciado tiverem passado.
