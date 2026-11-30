# KA26 — catálogos regionais pt-BR de Kalos

Os catálogos de Rota 13–Lumiose e Rota 14–Anistar ficam separados dos eventos, seguindo o padrão do catálogo pt-BR e do complemento regional de Kanto. A chave de cada entrada é o texto original exato de uma mensagem, não um nome de mapa ou um ID de evento.

## Uso isolado

A assinatura pública permanece `plan_isolated(project, manifest, fragments)`. `project` aponta para a raiz do repositório; `fragments` contém os bytes dos Ruby preparados para aquela composição, indexados pelo nome do fragmento. O manifesto continua a exigir `schema: 1`, `region: "KALOS"`, `installable: false`, `runtime_auto_enabled: false` e `files`, um dicionário de nome de fragmento para SHA-256 hexadecimal de seus bytes.

Sem o campo `locale_catalogs`, o comportamento continua restrito ao cruzamento de falas de R13 com os fragmentos que estiverem disponíveis, inclusive subconjuntos. R14–Anistar não é selecionado por padrão. Para optar por ele, acrescente ao manifesto desta composição isolada:

```json
{
  "locale_catalogs": ["pt-br-r14-anistar"]
}
```

Este trecho mostra só o campo novo, não um manifesto completo. A lista deve ser não vazia, sem repetição. Os únicos valores são `pt-br-r13-lumiose` e `pt-br-r14-anistar`; podem ser selecionados de forma independente ou juntos. São identificadores fixos, não caminhos. A seleção explícita requer o conjunto completo de fontes de cada catálogo selecionado:

| Identificador | Fragmentos Ruby obrigatórios |
| --- | --- |
| `pt-br-r13-lumiose` | `KalosRoute13Fly.rb`, `KalosPowerPlant.rb`, `KalosPowerGenerator.rb`, `KalosLumioseNorth.rb` |
| `pt-br-r14-anistar` | `KalosLaverreTrail.rb`, `KalosLaverreServices.rb`, `KalosLaverreGym.rb`, `KalosBallFactory.rb`, `KalosAutumnRoutes.rb`, `KalosLostHotel.rb`, `KalosDendemille.rb`, `KalosFrostCavern.rb`, `KalosRoute17Trail.rb`, `KalosAnistar.rb` |

Na seleção explícita, não há exportação parcial: referência desconhecida, caminho, symlink abaixo da raiz, fonte ausente, hash divergente, chave repetida dentro de JSON ou entre catálogos (inclusive se a tradução for igual), marcador alterado e chave sem literal direto de `pbMessage(_INTL("…"))` nas fontes do próprio catálogo causam erro. Um literal encontrado apenas fora do conjunto de fragmentos daquele catálogo não satisfaz o requisito. Controles e marcadores como `{1}` são conferidos pelo validador de tradução compartilhado.

O retorno é um dicionário em memória: vazio se não houver pares, ou `Data/blue-kalos-locale.dat` associado aos bytes dos pares ordenados por original no formato Marshal utilizado pelo BlueLocale. Nenhum arquivo é gravado por esta função. Este seletor não altera nenhum chamador ou manifesto existente, não carrega traduções no jogo e não modifica Ruby, mapas, saves, site ou catálogo global.

Na futura integração, incorporar o complemento somente em uma instalação Kalos comprovada, mantendo a prioridade da tradução base e das preferências do usuário. A escolha das falas não libera Rota 17–Anistar ou qualquer outro acesso.
