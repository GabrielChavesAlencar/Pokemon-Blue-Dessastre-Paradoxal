# A04m: leitura do GameData restaurado para a luta de Nemona

O [workflow Windows](../../.github/workflows/mapid-lab-paldea-nemona-roster-native.yml)
passou na [rodada 47334667399](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47334667399),
job `145046886997`, com
`MAPID_PALDEA_A04M_NEMONA_NATIVE_RESTORED_ROSTERS_OK` e recibo
`15841722078`: **4 espécies, 3 times e 6 slots**. O teste faz uma compilação separada de Kanto/Decades já usada nos outros
testes de QA. A preparação original do projeto baixa e verifica os
dois insumos fixos de restauração (Essentials v21.1 e Gen 9 v3.3.3)
uma vez no runner. O ensaio não usa pacote extra nem aceita Decades
cru. Exige os dois hashes e o estado de restauração do runner.

Depois da compilação inicial, abre o motor somente para **ler** o
GameData, sem montar mapa de Paldea, iniciar partida, criar Pokémon,
treinador, batalha ou save. A prova verifica os quatro Pokémon-base,
habilidades normais/ocultas e os seis slots dos três times:

| Pokémon | Habilidade normal esperada na luta | Oculta, não usada |
| --- | --- | --- |
| Quaxly | Torrent, slot 0 | Moxie |
| Sprigatito | Overgrow, slot 0 | Protean |
| Fuecoco | Blaze, slot 0 | Unaware |
| Pawmi | Static, slot 0 | Iron Fist |

Pawmi também tem Natural Cure na segunda posição normal. Os golpes da
[referência original](A04H_NEMONA_SEGUNDA_LUTA_FONTE.md) precisam
constar da tabela compilada e ter PP utilizável. Isso verifica os
IDs da equipe explícita, não impõe a lista de golpes por nível a um
treinador roteirizado. A prova verifica o tipo Electric e a presença
do identificador [`PALDEAN_SV_NEMONA`](A04I_NEMONA_PROCEDENCIA_E_POSES.md)
no compilado, sem substituir tabela, espécie ou retrato. Não observa
a ativação de Tera nem resultados da luta.

O ensaio preserva as somas de todos os arquivos de Data e PBS após a
compilação (inclui os 385 mapas existentes). O recibo sai apenas do
perfil descartável do runner. Não toca em arquivos do usuário, serviços,
portais ou saves. O uso do [GameData v21.1](https://github.com/Maruno17/pokemon-essentials/blob/v21.1/Data/Scripts/010_Data/002_PBS%20data/008_Species.rb)
mantém a distinção entre habilidades normais e ocultas.

A leitura confirma os dados realmente compilados: Torrent, Overgrow,
Blaze e Static no slot 0, habilidades ocultas esperadas, IDs de golpes
válidos e o tipo de treinador nativo. Não comprova batalha, ativação
Terastal, licença para redistribuir arte ou entrada em Mesagoza.
A04 ainda depende da cena, dos resultados de vitória e derrota com
revisita, do corredor e dos serviços.
