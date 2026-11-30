# Loaded by the standalone Hoenn copy.

module BlueHoennPilot
  STARTERS = [:TREECKO, :TORCHIC, :MUDKIP].freeze
  BIKES = [:MACHBIKE, :ACROBIKE].freeze
  CYCLING_HURDLE_NAME = "HN7_CyclingCourseHurdle".freeze
  CYCLING_GATES = {
    [114, 18, 16] => [18, 17], [114, 19, 88] => [19, 89],
    [115, 14, 7] => [14, 7], [115, 14, 21] => [14, 21]
  }.freeze
  WILD_THEME = "BLUE_HOENN_Wild".freeze
  VICTORY_THEME = "BLUE_HOENN_WildVictory".freeze
  MARKER = "Data/blue-hoenn-pilot.txt".freeze

  def self.metadata
    return @metadata if @metadata
    lines = File.readlines(MARKER, chomp: true)
    version = lines.shift
    if version == "BLUE_HOENN_PILOT_V2"
      proof = BlueRegionStart.hoenn_ready_manifest unless File.file?("Hoenn pilot.json")
      raise "Manifesto compartilhado de Hoenn incompleto." unless proof && proof["schema"] == 2
      maps = proof["maps"].each_with_object({}) { |(source,dest), parsed| parsed[Integer(source,10)] = dest }
      return @metadata = [proof["start"][0,3], maps]
    end
    raise "Marcador do piloto de Hoenn inválido." unless version == "BLUE_HOENN_PILOT_V1"
    values = lines.flat_map { |line| line.split(",") }.map { |part| Integer(part, 10) }
    start = values.shift(3)
    maps = values.each_slice(2).to_h
    stage3 = [7, 8, 11, 12, 13, 14, 16, 17, 18, 19, 20, 101, 102, 103, 104, 105, 106, 156]
    stage4 = (stage3 + [21, 22, 23, 24, 25, 26, 27, 130, 131, 157]).sort
    stage5 = (stage4 + [28, 29, 30, 31, 32, 33, 34, 35, 36, 37,
                        38, 39, 40, 108, 111, 112, 159, 160, 161, 162]).sort
    stage6 = (stage5 + [41, 42, 43, 44, 45, 46, 47, 113, 114, 115]).sort
    stage7 = (stage6 + [53,54,55,56,57,58,59,60,61,62,63,117,118,120,121,122,123,
                        124,125,126,128,177,178,179,180,191,192]).sort
    stage8 = (stage7 + [48,49,50,51,52,64,65,66,67,68,69,70,71,72,73,74,75,
                        132,133,134,135,136,137,138,139]).sort
    stage9 = (stage8 + [76,77,78,79,80,81,82,141,144,
                        182,183,184,185,186,187,188,189,
                        206,207,208,209,210,211,212,213,215,216,217]).sort
    stage10 = (stage9 + (83..100).to_a + (146..155).to_a +
               (227..236).to_a + (238..248).to_a + (250..252).to_a +
               [255,258,259,260,261,262,263,266,322]).sort
    stage2 = [7, 8, 11, 12, 13, 14, 101, 102, 103]
    raise "Mapas do piloto de Hoenn inválidos." unless [stage2, stage3, stage4, stage5, stage6, stage7, stage8, stage9, stage10].include?(maps.keys.sort) &&
                                                         maps.values.uniq.length == maps.length &&
                                                         maps.values.all? { |id| (700..999).cover?(id) } &&
                                                         start == [maps.fetch(8), 25, 6]
    @metadata = [start, maps]
  end

  def self.verify_compilation
    GameData::Encounter.load
    GameData::MapMetadata.load
    GameData::Trainer.load
    _, maps = metadata
    route = maps.fetch(101)
    table = GameData::Encounter.get(route, 0)
    expected = [:ZIGZAGOON, :POOCHYENA, :WURMPLE]
    unless table && table.types.fetch(:Land, []).map { |slot| slot[1] }.sort == expected.sort
      raise "Tabela de encontros da Rota 101 não foi compilada."
    end
    maps.each_value do |id|
      unless pbRgssExists?(sprintf("Data/Map%03d.rxdata", id)) && GameData::MapMetadata.exists?(id)
        raise "Mapa ou metadados de Hoenn ausentes: #{id}"
      end
    end
    if maps[102] && ![[:YOUNGSTER, "Calvin"], [:BUGCATCHER, "Rick"],
                      [:YOUNGSTER, "Allen"], [:LASS, "Tiana"]].all? { |kind, name| GameData::Trainer.exists?(kind, name, 102) }
      raise "Treinadores da Rota 102 incompletos"
    end
    if maps[104] && maps[156]
      {104 => [:POOCHYENA, :MARILL, :WURMPLE, :TAILLOW, :WINGULL],
       156 => [:WURMPLE, :POOCHYENA, :SHROOMISH, :CASCOON, :SILCOON,
               :SLAKOTH, :TAILLOW]}.each do |source_id, species|
        encounter = GameData::Encounter.get(maps.fetch(source_id), 0)
        unless encounter && encounter.types.fetch(:Land, []).map { |slot| slot[1] }.sort == species.sort
          raise "Encontros da etapa 3 ausentes no mapa #{source_id}"
        end
      end
      expected_trainers = [
        [:YOUNGSTER, "Billy", 104], [:FISHERMAN, "Darian", 104],
        [:LADY, "Cindy", 104], [:RICHBOY, "Winston", 104],
        [:LASS, "Haley", 104], [:TWINS, "Gina & Mia", 104],
        [:FISHERMAN, "Ivan", 104], [:BUGCATCHER, "James", 156],
        [:BUGCATCHER, "Lyle", 156], [:BLUE_HOENN_AQUA, "Recruta", 304]
      ]
      unless expected_trainers.all? { |kind, name, ver| GameData::Trainer.exists?(kind, name, ver) }
        raise "Treinadores da Rota 104/Petalburg Woods ou Recruta Aqua incompletos"
      end
    end
    if maps[130] && maps[157] && maps[27]
      route116 = GameData::Encounter.get(maps.fetch(130), 0)
      tunnel = GameData::Encounter.get(maps.fetch(157), 0)
      expected_116 = [:NINCADA, :TAILLOW, :WHISMUR, :POOCHYENA, :ABRA, :SKITTY]
      unless route116 && route116.types.fetch(:Land, []).map { |slot| slot[1] }.sort == expected_116.sort
        raise "Tabela de grama da Rota 116 não compilada"
      end
      unless tunnel && tunnel.types.fetch(:Cave, []).map { |slot| slot[1] } == [:WHISMUR]
        raise "Encontros de Whismur em Rusturf Tunnel não compilados"
      end
      required = [
        [:YOUNGSTER, "Josh", 27], [:YOUNGSTER, "Tommy", 27],
        [:HIKER, "Marc", 27], [:YOUNGSTER, "Joey", 130],
        [:BUGCATCHER, "Jose", 130], [:LASS, "Karen", 130],
        [:LASS, "Janice", 130], [:YOUNGSTER, "Jerry", 130],
        [:RICHBOY, "Dawson", 130], [:LADY, "Sarah", 130],
        [:YOUNGSTER, "Johnson", 130], [:HIKER, "Clark", 130],
        [:HIKER, "Devan", 130], [:HIKER, "Mike", 157],
        [:BLUE_HOENN_ROXANNE, "Roxanne", 427],
        [:BLUE_HOENN_AQUA, "Recruta", 405]
      ]
      unless required.all? { |kind, name, ver| GameData::Trainer.exists?(kind, name, ver) }
        raise "Treinadores da Etapa 4 não compilados: Roxanne/Rusturf/Route116"
      end
    end
    if maps[28] && maps[32] && maps[159]
      expected_caves = {
        159 => [:MAKUHITA, :ZUBAT, :ABRA, :GEODUDE],
        160 => [:ARON, :ZUBAT, :ABRA, :MAKUHITA, :MAWILE, :SABLEYE],
        161 => [:ARON, :ZUBAT, :ABRA, :MAWILE, :SABLEYE],
        162 => [:MAKUHITA, :ZUBAT, :ABRA, :ARON]
      }
      expected_caves.each do |mid, species|
        encounters = GameData::Encounter.get(maps.fetch(mid), 0)
        unless encounters && encounters.types.fetch(:Cave, []).map { |slot| slot[1] }.sort == species.sort
          raise "Encontros de Granite Cave incompletos: #{mid}"
        end
      end
      encounters = [
        [:LASS, "Laura", 31], [:YOUNGSTER, "Takao", 31],
        [:FISHERMAN, "Brenden", 31], [:LASS, "Lilith", 31],
        [:YOUNGSTER, "Cristian", 31], [:LASS, "Jocelyn", 31],
        [:FISHERMAN, "Elliot", 108], [:FISHERMAN, "Ned", 108],
        [:BLUE_HOENN_BRAWLY, "Brawly", 531],
        [:BLUE_HOENN_AQUA, "Recruta", 539],
        [:BLUE_HOENN_AQUA, "Recruta", 540]
      ]
      unless encounters.all? { |kind, name, version| GameData::Trainer.exists?(kind, name, version) }
        raise "Treinadores ou Brawly/Museu de Slateport não compilados"
      end
    end
    if maps[113] && maps[41] && maps[47]
      route110 = GameData::Encounter.get(maps.fetch(113), 0)
      species = [:ELECTRIKE, :POOCHYENA, :GULPIN, :ODDISH, :WINGULL,
                 :PLUSLE, :MINUN]
      unless route110 && route110.types.fetch(:Land, []).map { |slot| slot[1] }.sort == species.sort
        raise "Tabela de encontros da Rota 110 não compilada"
      end
      expected = [
        [:BLUE_HOENN_WATTSON, "Wattson", 647],
        [:BLUE_HOENN_WALLY, "Wally", 641],
        [:YOUNGSTER, "Edward", 113], [:RICHBOY, "Edwin", 113],
        [:YOUNGSTER, "Joseph", 113], [:YOUNGSTER, "Timmy", 113],
        [:LASS, "Jaclyn", 113], [:FISHERMAN, "Dale", 113],
        [:YOUNGSTER, "Kaleb", 113], [:LASS, "Isabel", 113],
        [:YOUNGSTER, "Anthony", 114], [:LASS, "Abigail", 114],
        [:YOUNGSTER, "Benjamin", 114], [:LASS, "Jasmine", 114],
        [:YOUNGSTER, "Jacob", 114], [:LASS, "Alyssa", 114],
        [:LASS, "Vivian", 47], [:YOUNGSTER, "Kirk", 47],
        [:YOUNGSTER, "Ben", 47], [:BUGCATCHER, "Angelo", 47],
        [:YOUNGSTER, "Shawn", 47]
      ]
      unless expected.all? { |kind, name, ver| GameData::Trainer.exists?(kind, name, ver) }
        raise "Treinadores/Wattson/Wally da Etapa 6 não compilados"
      end
      ["May", "Brendan"].each do |name|
        [610, 611, 612].each do |ver|
          raise "Rival da Rota 110 não compilado: #{name}/#{ver}" unless GameData::Trainer.exists?(:RIVAL1, name, ver)
        end
      end
    end
    if maps[53] && maps[58] && maps[178]
      {
        117 => [:SANDSHREW,:TRAPINCH,:BALTOY,:CACNEA],
        121 => [:NUMEL,:MARILL],
        123 => [:SPINDA,:SLUGMA,:SKARMORY],
        125 => [:SWABLU,:LOTAD,:SEEDOT,:LOMBRE,:NUZLEAF,
                :SEVIPER,:ZANGOOSE,:SURSKIT],
        180 => [:NUMEL,:MACHOP,:SPOINK,:COMBUSKEN]
      }.each do |source_id, species|
        table = GameData::Encounter.get(maps.fetch(source_id),0)
        unless table && table.types.fetch(:Land,[]).map{|row|row[1]}.sort == species.sort
          raise "Encontros da Etapa 7 não compilados: #{source_id}"
        end
      end
      {
        177 => [:NUMEL,:GRIMER,:KOFFING,:MACHOP,:SLUGMA,:TORKOAL],
        191 => [:ZUBAT,:LUNATONE,:SOLROCK],
        192 => [:GOLBAT,:LUNATONE,:SOLROCK]
      }.each do |source_id,species|
        table=GameData::Encounter.get(maps.fetch(source_id),0)
        unless table && table.types.fetch(:Cave,[]).map{|row|row[1]}.sort == species.sort
          raise "Encontros Cave da Etapa 7 não compilados: #{source_id}"
        end
      end
      bosses=[
        [:BLUE_HOENN_FLANNERY,"Flannery",763],
        [:BLUE_HOENN_TABITHA,"Tabitha",778],
        [:BLUE_HOENN_MAXIE,"Maxie",779],
        [:BLUE_HOENN_MAGMA,"Recruta",780],
        [:BLUE_HOENN_MAGMA,"Recruta",781]
      ]
      unless bosses.all?{|kind,name,version|GameData::Trainer.exists?(kind,name,version)}
        raise "Chefe/treinadores Magma da Etapa 7 não compilados"
      end
    end
    if maps[64] && maps[69] && maps[137]
      {
        132=>[:ODDISH,:POOCHYENA,:MARILL,:ROSELIA,:ILLUMISE,:VOLBEAT,:SEEDOT,:SURSKIT],
        134=>[:ELECTRIKE,:ZIGZAGOON,:WINGULL,:LINOONE,:MANECTRIC,:KECLEON],
        135=>[:LINOONE,:ODDISH,:ZIGZAGOON,:TROPIUS,:KECLEON,:GROVYLE],
        138=>[:ODDISH,:MARILL,:MIGHTYENA,:POOCHYENA,:ABSOL,:KECLEON,:SEEDOT,:SURSKIT],
        139=>[:SHUPPET,:DUSKULL,:MIGHTYENA,:POOCHYENA,:ODDISH,:GLOOM,:WINGULL,:KECLEON]
      }.each do |source_id,species|
        table=GameData::Encounter.get(maps.fetch(source_id),0)
        unless table && table.types.fetch(:Land,[]).map{|row|row[1]}.sort==species.sort
          raise "Encontros Stage8 não compilados: #{source_id}"
        end
      end
      bosses=[
        [:BLUE_HOENN_NORMAN,"Norman",820],
        [:BLUE_HOENN_WINONA,"Winona",868],
        [:BLUE_HOENN_SHELLY,"Shelly",837]
      ]
      grunts=[851,852,853,854].map{|ver|[:BLUE_HOENN_AQUA,"Recruta",ver]}
      unless (bosses+grunts).all?{|kind,name,ver| GameData::Trainer.exists?(kind,name,ver)}
        raise "Norman/Winona/Shelly/Aqua do Weather Institute não compilados"
      end
      ["May","Brendan"].each do |name|
        [819,820,821,822,823,824].each do |ver|
          raise "Rival de Route119/Lilycove não compilado: #{name}/#{ver}" unless GameData::Trainer.exists?(:RIVAL1,name,ver)
        end
      end
    end
    if maps[196] && ![[:YOUNGSTER, "Ivo", 138], [:LASS, "Lia", 139],
                       [:YOUNGSTER, "Nilo", 139]].all? { |kind, name, version|
      GameData::Trainer.exists?(kind, name, version)
    }
      raise "Treinadores das Rotas 120 e 121 incompletos"
    end
    if maps[76] && maps[82] && maps[215]
      boss_rows=[
        [:BLUE_HOENN_TATE_LIZA,"Tate & Liza",982],
        [:BLUE_HOENN_MATT,"Matt",917],
        [:BLUE_HOENN_TABITHA,"Tabitha",988],
        [:BLUE_HOENN_MAXIE,"Maxie",989],
        [:BLUE_HOENN_MAXIE,"Maxie",992],
        [:BLUE_HOENN_TABITHA,"Tabitha",993]
      ]
      grunts=([920,921,922,923,950,951,952,953,954].map{|ver|[:BLUE_HOENN_AQUA,"Recruta",ver]}+
              [940,941,942,943,944,945,946,991,994].map{|ver|[:BLUE_HOENN_MAGMA,"Recruta",ver]})
      raise "Chefe ou recruta Stage9 não compilado" unless (boss_rows+grunts).all? do |kind,name,version|
        GameData::Trainer.exists?(kind,name,version)
      end
      %w[Maura Nate Preston Hannah Virgil Macey Blake Samantha Mark Leah
         Zander William Gabrielle Kayla Tasha Atsushi Cedric Valerie].each do |name|
        source_map=%w[Maura Nate Preston Hannah Virgil Macey Blake Samantha].include?(name) ? 82 :
                   %w[Mark Leah Zander].include?(name) ? 207 :
                   %w[William Gabrielle Kayla].include?(name) ? 208 :
                   name=="Tasha" ? 209 : name=="Atsushi" ? 210 : 211
        # The Python stage9 audit is authoritative for actual Blue type aliases.
        unless [:YOUNGSTER,:LASS].any?{|kind|GameData::Trainer.exists?(kind,name,source_map)}
          raise "Trainer Stage9 não compilado: #{name}/#{source_map}"
        end
      end
    end
    if maps[83] && maps[87] && maps[93]
      rows = [
        [:BLUE_HOENN_JUAN,"Juan",1087],
        [:BLUE_HOENN_ARCHIE,"Archie",1026],
        [:BLUE_HOENN_WALLY,"Wally",1025],
        [:BLUE_HOENN_ELITE,"Sidney",1094],
        [:BLUE_HOENN_ELITE,"Phoebe",1095],
        [:BLUE_HOENN_ELITE,"Glacia",1096],
        [:BLUE_HOENN_ELITE,"Drake",1097],
        [:BLUE_HOENN_CHAMPION,"Wallace",1098]
      ]
      raise "Chefes ou campeao Stage10 nao compilados" unless rows.all? do |kind,name,version|
        GameData::Trainer.exists?(kind,name,version)
      end
    end
    names = ["May", "Brendan"]
    unless names.all? { |name| [210, 211, 212].all? { |version|
             GameData::Trainer.exists?(:RIVAL1, name, version) } }
      raise "As seis variantes PBS do rival de Hoenn não foram compiladas"
    end
    connections = load_data("Data/map_connections.dat")
    links = [[maps.fetch(7), route], [maps.fetch(12), route]]
    [102, 103].each do |source_id|
      next unless maps[source_id]
      raise "Encontros ausentes na Rota #{source_id}" unless GameData::Encounter.exists?(maps[source_id], 0)
      links << [maps.fetch(12), maps.fetch(source_id)]
    end
    if maps[104] && maps[16]
      links.concat([[maps.fetch(102), maps.fetch(16)], [maps.fetch(16), maps.fetch(104)]])
    end
    if maps[21] && maps[130]
      links.concat([[maps.fetch(104), maps.fetch(21)], [maps.fetch(21), maps.fetch(130)]])
    end
    if maps[28] && maps[32]
      links.concat([[maps.fetch(28), maps.fetch(108)], [maps.fetch(32), maps.fetch(111)]])
    end
    if maps[41] && maps[113]
      links.concat([[maps.fetch(32), maps.fetch(113)], [maps.fetch(113), maps.fetch(41)]])
    end
    if maps[53] && maps[58] && maps[178]
      links.concat([[maps.fetch(41),maps.fetch(117)],
                    [maps.fetch(117),maps.fetch(121)],
                    [maps.fetch(123),maps.fetch(117)],
                    [maps.fetch(123),maps.fetch(53)],
                    [maps.fetch(125),maps.fetch(53)],
                    [maps.fetch(121),maps.fetch(58)],
                    [maps.fetch(123),maps.fetch(121)]])
    end
    if maps[64] && maps[69] && maps[137]
      links.concat([[maps.fetch(41),maps.fetch(132)],
                    [maps.fetch(132),maps.fetch(48)],
                    [maps.fetch(41),maps.fetch(134)],
                    [maps.fetch(134),maps.fetch(135)],
                    [maps.fetch(135),maps.fetch(64)],
                    [maps.fetch(64),maps.fetch(138)],
                    [maps.fetch(138),maps.fetch(139)],
                    [maps.fetch(139),maps.fetch(69)]])
    end
    if maps[76] && maps[141] && maps[144]
      links.concat([[maps.fetch(139),maps.fetch(141)],
                    [maps.fetch(69),maps.fetch(144)],
                    [maps.fetch(144),maps.fetch(76)]])
    end
    links.each do |first, second|
      unless connections.any? { |row| [row[0], row[3]].sort == [first, second].sort }
        raise "Conexão de Hoenn não compilada: #{first}/#{second}"
      end
    end
    true
  end

  def self.state
    region = $PokemonGlobal&.blue_regions
    return unless region && region["current"] == "HOENN"
    region["hoenn_pilot"] ||= {}
  end

  def self.localized(english, portuguese, *args)
    use_english=$PokemonSystem && $PokemonSystem.respond_to?(:blue_locale) &&
                $PokemonSystem.blue_locale=="en"
    _INTL(use_english ? english : portuguese,*args)
  end

  def self.choose_profile
    progress = state
    return unless progress && progress["profile_pending"]
    pbCharacterSelect
    $game_player.refresh_charset
    $game_player.transparent = false
    progress.delete("profile_pending")
  end

  def self.battle(trainer_type, name)
    progress = state
    return unless progress && !$player.party.empty?
    key = "route102_#{name}"
    if progress[key]
      pbMessage(_INTL("{1}: Boa sorte na jornada!", name))
      return
    end
    pbMessage(_INTL("{1}: Vamos batalhar?", name))
    progress[key] = true if TrainerBattle.start(trainer_type, name, 102)
  end

  def self.challenge_trainer(event, kind, name, version, double)
    progress = state
    return false unless progress && $player && !$player.party.empty?
    key = version == 102 ? "route102_#{name}" : "trainer_#{version}_#{kind}_#{name}"
    already_won = progress[key]
    original = [event.x, event.y]
    unless already_won
      pbNoticePlayer(event, true)
      version == 102 ? battle(kind, name) : battle_stage3(kind, name, version, double)
    end
    if progress[key]
      $game_self_switches[[event.map_id, event.id, "A"]] = true
      event.refresh
    end
    !!progress[key]
  ensure
    event.moveto(*original) if original && !already_won && [event.x, event.y] != original
  end

  def self.mart
    return unless state
    pbPokemonMart([:POKEBALL, :POTION, :ANTIDOTE, :PARALYZEHEAL])
  end

  def self.clock
    progress = state
    return unless progress && !progress["clock_set"]
    now = pbGetTimeNow
    pbMessage(_INTL("Você ajustou o relógio para {1}.", now.strftime("%H:%M")))
    progress["clock_set"] = true
  end

  def self.home_exit_allowed?
    progress = state
    return false unless progress && $game_map && $game_map.map_id == metadata[1][8]
    !!(progress["clock_set"] && progress["met_mother"])
  end

  def self.home_exit_blocked(x)
    return false unless state && $game_map && $game_map.map_id == metadata[1][8]
    return false unless $game_player && [10, 11].include?(x)
    pbMessage(localized(
      "Set the clock upstairs and talk to Mom before leaving home.",
      "Ajuste o relógio do quarto e fale com sua mãe antes de sair de casa."))
    # If the player stepped onto the threshold, return just one tile inside.
    $game_player.moveto(x, 10) if $game_player.x == x && $game_player.y == 11
    true
  end

  # Only active inside the separate Hoenn pilot. These flags are kept in the
  # regional save, never in a global switch shared by Kanto/Johto/Decades.
  RIVAL_VERSIONS = { TREECKO: 210, TORCHIC: 211, MUDKIP: 212 }.freeze
  RIVAL_COUNTER = { TREECKO: :TORCHIC, TORCHIC: :MUDKIP,
                    MUDKIP: :TREECKO }.freeze

  def self.starter
    flags = state
    return nil unless flags
    chosen = flags["starter"]
    symbol = chosen.to_sym if chosen.is_a?(String) || chosen.is_a?(Symbol)
    STARTERS.include?(symbol) ? symbol : nil
  end

  def self.mother
    flags = state
    return false unless flags
    if flags["pokedex_given"] && !flags["running_shoes_given"]
      unless $player && $player.respond_to?(:has_running_shoes=)
        pbMessage(_INTL("Mãe: Ainda não consigo entregar seus Tênis de Corrida."))
        return false
      end
      $player.has_running_shoes = true
      flags["running_shoes_given"] = true
      pbMessage(_INTL("Mãe: Você recebeu os Tênis de Corrida! Boa viagem por Hoenn!"))
      return true
    end
    if qa6_at_map?(8) && hoenn_hall_registered?(flags) && qa8_league_badges?
      return roaming_report(flags)
    end
    if !flags["clock_set"]
      pbMessage(_INTL("Mãe: Chegamos a Littleroot! Ajuste o relógio do quarto."))
    elsif flags["pokedex_given"]
      pbMessage(_INTL("Mãe: Cuide bem dos seus Pokémon e volte quando quiser!"))
    else
      pbMessage(_INTL("Mãe: O Professor Birch está perto da Rota 101."))
    end
    flags["met_mother"] = true
    true
  end

  ROAMING_EON = [:LATIAS, :LATIOS].freeze
  ROAMING_ROUTES = {
    113 => [132, 134], 132 => [113, 134], 134 => [113, 132, 135, 142],
    135 => [134, 138], 138 => [135, 139], 139 => [138, 142], 142 => [134, 139]
  }.freeze

  def self.roaming_report(flags)
    report = flags["eon_roamer"]
    if !report
      choice = pbMessage(_INTL("Mãe: A TV mostrou um Pokémon voando sobre Hoenn. Qual era a cor dele?"),
                         [_INTL("Vermelho"), _INTL("Azul"), _INTL("Responder depois")], -1)
      return false unless choice.between?(0, ROAMING_EON.length - 1)
      species = ROAMING_EON.fetch(choice)
      return false unless GameData::Species.exists?(species)
      name = GameData::Species.get(species).name
      return false unless pbConfirmMessage(_INTL("Mãe: Quer registrar {1} como o Pokémon do avistamento?", name))
      report = { "species" => species, "route" => ROAMING_ROUTES.keys.sample }
      flags["eon_roamer"] = report
    end
    name = GameData::Species.get(report.fetch("species")).name
    if report["caught"]
      pbMessage(_INTL("Mãe: Que bom que você encontrou {1}!", name))
    else
      area = pbGetMapNameFromId(metadata.last.fetch(report.fetch("route")))
      pbMessage(_INTL("Mãe: Viram {1} pela última vez em {2}. Ele muda de rota com frequência.", name, area))
    end
    true
  end
  private_class_method :roaming_report

  def self.eon_roamer
    flags = state
    return unless flags && hoenn_hall_registered?(flags) && qa8_league_badges?
    report = flags["eon_roamer"]
    return unless report && !report["caught"] && ROAMING_EON.include?(report["species"]) &&
                  ROAMING_ROUTES.key?(report["route"])
    report
  end

  def self.eon_route_entry(old_map)
    $game_temp.hoenn_roamer_encounter = nil
    report = eon_roamer
    return unless report && $game_map.map_id != old_map
    maps = metadata.last
    return if $game_map.map_id == maps[report["route"]] ||
              ROAMING_ROUTES.keys.none? { |route| maps[route] == $game_map.map_id }
    report["route"] = ROAMING_ROUTES.fetch(report["route"]).sample if rand(4).zero?
  end

  def self.choose_eon_encounter(encounter)
    $game_temp.hoenn_roamer_encounter = nil
    report = eon_roamer
    return unless encounter && report && qa6_at_map?(report["route"]) &&
                  !$PokemonGlobal.partner && !$PokemonGlobal.roamEncounter &&
                  !$game_temp.poke_radar_data && !pbBoxesFull? &&
                  GameData::EncounterType.try_get($game_temp.encounter_type)&.type == :land &&
                  rand(4).zero?
    $game_temp.hoenn_roamer_encounter = report["species"]
    $game_temp.force_single_battle = true
    encounter.replace([report["species"], 40])
  end

  def self.eon_pending_species?(species)
    return false unless $game_temp.respond_to?(:hoenn_roamer_encounter) &&
                        $game_temp.hoenn_roamer_encounter == species
    report = eon_roamer
    report && report["species"] == species && qa6_at_map?(report["route"])
  end

  def self.eon_wild_battle(pokemon, handled)
    return unless handled[0].nil? && eon_pending_species?(pokemon.species)
    report = eon_roamer
    $game_temp.hoenn_roamer_encounter = nil
    if pbBoxesFull?
      handled[0] = false
      return
    end
    context = { species: report["species"], condition: report["condition"] }
    setBattleRule("single", "roamerFlees", "canLose", "outcomeVar", -1)
    begin
      @eon_battle = context
      restore_eon_condition(pokemon)
      outcome = WildBattle.start_core(pokemon)
    ensure
      @eon_battle = nil
    end
    if outcome == 4
      report["caught"] = true
      report.delete("condition")
    else
      foe = context[:foe]
      report["condition"] = foe && !foe.fainted? ? [foe.hp, foe.totalhp, foe.status, foe.statusCount] : nil
      report["route"] = ROAMING_ROUTES.fetch(report["route"]).sample
      $player.heal_party if outcome == 2
    end
    EventHandlers.trigger(:on_wild_battle_end, pokemon.species, pokemon.level, outcome)
    handled[0] = outcome != 2 && outcome != 5
  end

  def self.eon_battle
    @eon_battle
  end

  def self.restore_eon_condition(foe)
    context = @eon_battle
    return unless context && foe.species == context[:species]
    context[:foe] = foe
    return unless context[:condition]
    hp, total, status, count = context[:condition]
    foe.hp = [(hp * foe.totalhp.to_f / total).round, 1].max
    foe.status = status
    foe.statusCount = count
  end

  def self.on_birch_route?
    $game_map && $game_map.map_id == metadata[1][101]
  end

  # The north border of Route 101 leads to Oldale. Keep the return to
  # Littleroot open while the rescue is active.
  def self.birch_exit_blocked?(destination_y)
    return false unless destination_y < 0
    region = $PokemonGlobal&.blue_regions
    return false unless region.is_a?(Hash) && region["current"] == "HOENN"
    flags = region["hoenn_pilot"]
    return false unless flags.is_a?(Hash) && flags["birch_rescue_active"]
    !flags["birch_rescued"] && !flags["met_birch"] && on_birch_route?
  end

  module StoryBorderGates
    def isPassableFromEdge?(x, y)
      return false if BlueHoennPilot.birch_exit_blocked?(y) || BlueHoennPilot.slateport_exit_blocked?(y)
      return false if BlueHoennPilot.aqua_sea_exit_blocked?(self, x, y)
      super
    end
  end

  def self.route_birch
    flags = state
    return false unless flags && on_birch_route?
    return false if flags["birch_rescued"] || flags["met_birch"]
    flags["birch_rescue_active"] = true
    return rescue_birch_battle if starter
    pbMessage(_INTL("Birch: Socorro! Um Zigzagoon me persegue! Escolha uma das três Poké Bolas na maleta logo ao norte!"))
    # The player must be able to STEP PAST the entrance trigger to reach
    # the three physical Poké Balls (row 16 in the pinned 20x20 route).
    true
  end

  # Kept for the three decorative lab balls in older copies of the pilot.
  # Only the three real ball EVENTS near Birch may award a starter.
  def self.choose_starter(species, rescue_birch: false)
    return false unless state && STARTERS.include?(species)
    if starter
      pbMessage(_INTL("Você já tem um Pokémon inicial."))
    else
      pbMessage(_INTL("Birch: A maleta está na Rota 101. Primeiro preciso de ajuda!"))
    end
    false
  end

  def self.choose_birch_ball(species)
    flags = state
    return false unless flags && STARTERS.include?(species) && on_birch_route?
    return rescue_birch_battle if starter && !flags["birch_rescued"] &&
                                  !flags["met_birch"] && flags["birch_rescue_active"]
    if starter
      pbMessage(_INTL("Você já escolheu seu Pokémon inicial."))
      return false
    end
    unless flags["birch_rescue_active"]
      pbMessage(_INTL("Há três Poké Bolas na maleta do Professor Birch."))
      return false
    end
    return false unless grant_birch_starter(flags, species)
    hide_starter_balls($game_map)
    rescue_birch_battle
  end

  def self.grant_birch_starter(flags, species)
    player = $player
    return false unless player && !flags.key?("starter") && !flags.frozen?
    return false if @birch_starter_in_progress
    if player.party_full?
      pbMessage(_INTL("Birch: Abra uma vaga na equipe para o Pokémon da maleta."))
      return false
    end

    @birch_starter_in_progress = true
    begin
      name = GameData::Species.get(species).name
      return false unless pbConfirmMessage(_INTL("Escolher {1} para ajudar Birch?", name))
      return false unless $player.equal?(player) && !player.party_full? && on_birch_route? &&
        state.equal?(flags) && flags["birch_rescue_active"] && !flags.key?("starter") && !flags.frozen?
      pokemon = Pokemon.new(species, 5)
      party = player.party
      before = party.length
      return false unless pbAddToPartySilent(pokemon) &&
        party.length == before + 1 && party.last.equal?(pokemon)
      flags["starter"] = species.to_s
      # Legacy saves already held lab balls. Only this new grant sets the flag.
      flags["balls_at_lab_pending"] = true
      committed = true
    ensure
      if !committed && pokemon && party && party.length == before + 1 && party.last.equal?(pokemon)
        party.pop
      end
      @birch_starter_in_progress = false
    end
  end
  private_class_method :grant_birch_starter

  def self.hide_starter_balls(map)
    return unless map && starter && !map.equal?(@hidden_starter_ball_map)
    return unless map.map_id == metadata[1][101]
    map.events.each_value do |event|
      event.erase if event.name.start_with?("HN_BirchBag_")
    end
    @hidden_starter_ball_map = map
  end

  def self.rescue_birch_battle
    flags = state
    return false unless flags && starter && flags["birch_rescue_active"] && on_birch_route?
    return false if @birch_battle_in_progress || flags["birch_rescued"] || flags["met_birch"]
    player = $player
    unless player && player.able_pokemon_count > 0
      pbMessage(_INTL("Birch: Traga um Pokémon em condições de batalhar para tentar o resgate."))
      return false
    end
    @birch_battle_in_progress = true
    begin
      setBattleRule("canLose", "cannotRun", "disablePokeballs")
      victory = WildBattle.start(:ZIGZAGOON, 2)
      return false unless $player.equal?(player) && state.equal?(flags)

      player.heal_party
      unless victory == true
        pbMessage(_INTL("Birch: Obrigado por tentar! Volte à entrada da rota quando estiver pronto para tentar de novo."))
        return false
      end
      flags["birch_rescued"] = true
      flags["met_birch"] = true
      flags.delete("birch_rescue_active")
      pbMessage(_INTL("Birch: Obrigado! Visite meu laboratório quando puder."))
      true
    ensure
      @birch_battle_in_progress = false
    end
  end

  def self.rival_name
    return "May" if $player && $player.respond_to?(:gender) && $player.gender == 0
    "Brendan"
  end

  def self.rival_103
    flags = state
    chosen = starter
    player = $player
    return false unless flags && chosen && player && player.able_pokemon_count > 0
    return false unless flags["birch_rescued"] || flags["met_birch"]
    return false if flags["rival_103_done"] || @rival_103_in_progress

    @rival_103_in_progress = true
    begin
      name = rival_name
      pbMessage(_INTL("{1}: Vamos testar nossos Pokémon antes de voltar a Littleroot!", name))
      setBattleRule("canLose")
      victory = TrainerBattle.start(:RIVAL1, name, RIVAL_VERSIONS.fetch(chosen))
      return false unless $player.equal?(player) && state.equal?(flags)

      player.heal_party
      unless victory == true
        pbMessage(localized(
          "{1}: Heal up and come back when you're ready for a rematch.",
          "{1}: Cure sua equipe e volte quando quiser uma revanche.", name))
        return false
      end
      flags["rival_103_done"] = true
      pbMessage(_INTL("{1}: Você batalhou muito bem! Volte ao laboratório de Birch.", name))
      true
    ensure
      @rival_103_in_progress = false
    end
  end

  def self.birch
    flags = state
    return false unless flags
    unless starter && (flags["birch_rescued"] || flags["met_birch"])
      pbMessage(_INTL("Birch: Estou pesquisando os Pokémon da Rota 101."))
      return false
    end
    unless flags["rival_103_done"]
      pbMessage(_INTL("Birch: Encontre Brendan ou May na Rota 103 e depois volte aqui."))
      return false
    end
    if flags["pokedex_given"]
      pbMessage(_INTL("Birch: Continue registrando os Pokémon de Hoenn!"))
      return false
    end
    unless $player && $player.respond_to?(:has_pokedex=)
      pbMessage(_INTL("Birch: Não foi possível ativar sua Pokédex."))
      return false
    end
    if flags["balls_at_lab_pending"]
      unless $bag && $bag.add_all(:POKEBALL, 5)
        pbMessage(_INTL("Birch: Abra espaço na Bolsa para receber cinco Poké Bolas."))
        return false
      end
      flags.delete("balls_at_lab_pending")
    end
    $player.has_pokedex = true
    flags["pokedex_given"] = true
    pbMessage(_INTL("Birch: Aqui está sua Pokédex! Volte para falar com sua mãe antes de partir."))
    true
  end


  STAGE3_SIGNS = {
    OLDALE_TOWN: "Você está em Oldale. Ao norte fica a Rota 103. Pela Rota 102, siga a oeste até Petalburg.",
    OLDALE_CENTER: "Centro Pokémon de Oldale. Entre para cuidar da sua equipe.",
    OLDALE_MART: "Poké Mart de Oldale. Confira seus suprimentos antes de seguir viagem.",
    PETALBURG_CITY: "Petalburg: cidade de encontro entre pessoas e natureza.",
    PETALBURG_GYM: "Ginásio de Petalburg. Líder Norman, tipo Normal.",
    WALLY_HOUSE: "Casa de Wally.",
    ROUTE104_SOUTH: "Rota 104: Petalburg fica a leste.",
    ROUTE104_NORTH: "Rota 104: Rustboro fica ao norte, ainda em preparação neste piloto.",
    BRINEY_HOUSE: "Casa do marinheiro Mr. Briney.",
    FLOWER_SHOP: "Floricultura Pretty Petal.",
    WOODS_TIPS_PP: "Os movimentos têm PP. Procure um Centro Pokémon para recuperar sua equipe.",
    WOODS_TIPS_EXP: "Pokémon que participam da batalha recebem experiência."
  }.freeze

  def self.sign(symbol)
    return false unless state
    message = STAGE3_SIGNS[symbol]
    return false unless message
    pbMessage(_INTL(message))
    true
  end

  def self.wally_family
    flags = state
    return false unless flags
    if balance_badge?
      return surf_from_wally_family unless flags["hm_surf_received"]
      pbMessage(_INTL("Família de Wally: Surf já foi entregue. Boa sorte em Hoenn!"))
      return true
    end
    pbMessage(flags["wally_captured"] ?
      _INTL("Família de Wally: Nosso filho está animado por ter capturado seu primeiro Pokémon.") :
      _INTL("Família de Wally: Ele quer conhecer melhor os Pokémon. Visite o ginásio de Norman."))
    true
  end

  def self.wally_capture_tutorial
    trainer = NPCTrainer.new("Wally", :BLUE_HOENN_WALLY)
    trainer.party = [Pokemon.new(:SHROOMISH, 5, trainer)]
    ralts = Pokemon.new(:RALTS, 5)
    scene = Battle::Scene.new
    battle = Battle.new(scene, trainer.party, [ralts], trainer, nil)
    # This demonstration owns both Pokémon. The regular battle completion
    # hooks, inventory and Pokédex must never run against the campaign player.
    battle.internalBattle = false
    battle.expGain = false
    pbFadeOutIn do
      send_outs = battle.pbSetUpSides
      scene.pbStartBattle(battle)
      begin
        battle.pbStartBattleSendOut(send_outs)
        if battle.pbDisplayConfirm(_INTL("Wally: Devo enfraquecer o Ralts antes de tentar capturá-lo?"))
          target = battle.battlers[1]
          target.pbReduceHP(target.hp - 1)
          if battle.pbDisplayConfirm(_INTL("Wally: A barra de PS ficou vermelha. Lanço minha Poké Bola agora?"))
            # Guarantee the result after the demonstrated preparation. The
            # real engine still calculates, animates and resolves the throw.
            battle.pbThrowPokeBall(1, :POKEBALL, 300)
          end
        end
      ensure
        scene.pbEndBattle(battle.decision)
      end
    end
    battle.decision == 4
  end

  def self.norman_challenge_unlocked?
    return false unless state
    badges = BlueRegions.local_achievements($PokemonGlobal.blue_regions, "HOENN")
    %w[STONE KNUCKLE DYNAMO HEAT].all? { |badge| badges.include?(badge) }
  end

  def self.norman_intro
    flags = state
    return false unless flags
    unless flags["pokedex_given"]
      pbMessage(_INTL("Norman: Primeiro conclua seu treinamento com o Professor Birch."))
      return false
    end
    unless flags["wally_captured"]
      pbMessage(_INTL("Norman: Wally trouxe seu Shroomish para praticar. Você pode orientá-lo na captura?"))
      unless wally_capture_tutorial
        pbMessage(_INTL("Wally: Tudo bem. Podemos tentar de novo quando você estiver pronto."))
        return false
      end
      flags["wally_captured"] = true
      pbMessage(_INTL("Wally: Consegui! Vou cuidar bem do Ralts. Obrigado pela ajuda!"))
      pbMessage(_INTL("Norman: Agora siga para Rustboro pela Rota 104."))
      return true
    end
    pbMessage(norman_challenge_unlocked? ? _INTL("Norman: você está pronto para o desafio da Insígnia do Equilíbrio. Venha ao fundo do ginásio!") :
      _INTL("Norman: Volte quando tiver quatro insígnias de Hoenn. Então batalharemos!"))
    true
  end

  def self.flower_shop
    flags = state
    return false unless flags
    if flags["wailmer_pail_received"]
      pbMessage(_INTL("Floricultura: Plante suas Berries e regue com o Wailmer Pail!"))
      return false
    end
    unless $bag && $bag.add(:WAILMERPAIL, 1)
      pbMessage(_INTL("Floricultura: Abra espaço na Bolsa para receber o regador Wailmer Pail."))
      return false
    end
    flags["wailmer_pail_received"] = true
    pbMessage(_INTL("Você recebeu o Wailmer Pail para cuidar das Berries!"))
    true
  end

  def self.briney
    flags = state
    return false unless flags
    unless flags["peecko_rescued"] && flags["stone_letter_received"]
      pbMessage(_INTL("Mr. Briney: primeiro salve Peecko e converse com o presidente Stone em Rustboro."))
      return false
    end
    pbMessage(_INTL("Mr. Briney: obrigado por ajudar Peecko! Posso levá-lo a Dewford."))
    return false unless pbConfirmMessage(_INTL("Viajar para Dewford agora?"))
    boat_to(28)
  end

  def self.route_sign(direction, source_id)
    return false unless state && $game_map
    _, maps = metadata
    target = maps[source_id]
    return false unless target && maps.value?($game_map.map_id)
    label = pbGetMapNameFromId(target)
    return false if !label || label.empty?
    message = case direction
              when :up    then localized("North: {1}", "Norte: {1}", label)
              when :down  then localized("South: {1}", "Sul: {1}", label)
              when :left  then localized("West: {1}", "Oeste: {1}", label)
              when :right then localized("East: {1}", "Leste: {1}", label)
              end
    return false unless message
    pbMessage(message)
    true
  end

  def self.pickup(item, key, event_id)
    flags = state
    return false unless flags && item.is_a?(Symbol) && key.is_a?(String)
    storage = "pickup_#{key}"
    return false if flags[storage]
    unless $bag && $bag.add(item, 1)
      pbMessage(_INTL("Sua Bolsa está cheia."))
      return false
    end
    flags[storage] = true
    if $game_map && $game_self_switches && event_id.is_a?(Integer)
      $game_self_switches[[$game_map.map_id, event_id, "A"]] = true
      $game_map.events[event_id]&.refresh
    end
    pbMessage(_INTL("Você encontrou {1}!", item.to_s))
    true
  end

  def self.battle_stage3(kind, name, version, double = false)
    flags = state
    return false unless flags && $player && !$player.party.empty?
    key = "trainer_#{version}_#{kind}_#{name}"
    if flags[key]
      pbMessage(_INTL("{1}: Você está treinando bastante!", name))
      return false
    end
    if double && (defined?(pbCanDoubleBattle?) && !pbCanDoubleBattle?)
      pbMessage(_INTL("As gêmeas só batalham quando você possui dois Pokémon disponíveis."))
      return false
    end
    pbMessage(_INTL("{1}: Vamos batalhar?", name))
    setBattleRule("double") if double
    won = TrainerBattle.start(kind, name, version)
    if won
      flags[key] = true
      refresh_dewford_light if version == 31
    end
    won
  end

  def self.forest_aqua
    flags = state
    return false unless flags
    unless flags["pokedex_given"] && flags["wally_captured"]
      pbMessage(_INTL("Um funcionário da Devon precisa de ajuda na floresta. Primeiro fale com Norman em Petalburg."))
      return false
    end
    unless flags["forest_aqua_defeated"]
      pbMessage(_INTL("Recruta Aqua: Esse documento é da Devon! Não se intrometa!"))
      setBattleRule("canLose")
      won = TrainerBattle.start(:BLUE_HOENN_AQUA, "Recruta", 304)
      unless won
        pbMessage(_INTL("O recruta continua no caminho. Cure sua equipe e volte a enfrentá-lo."))
        return false
      end
      flags["forest_aqua_defeated"] = true
      pbMessage(_INTL("Funcionário Devon: Obrigado! Afugentamos a Equipe Aqua."))
    end
    return false if flags["forest_greatball_received"]
    unless $bag && $bag.add(:GREATBALL, 1)
      pbMessage(_INTL("Funcionário Devon: Guarde espaço na Bolsa para sua Great Ball!"))
      return false
    end
    flags["forest_greatball_received"] = true
    pbMessage(_INTL("Funcionário Devon: Receba esta Great Ball como agradecimento!"))
    true
  end


  # Stage 4 remains completely save-scoped to "HOENN", with one Insígnia da Pedra
  # awarded by the existing regional registry. No native badge or global
  # crystal count is overwritten.
  STAGE4_SIGNS = {
    RUSTBORO_CITY: "Rustboro: cidade de ciência, escolas e ginásios.",
    RUSTBORO_GYM: "Ginásio de Rustboro. Líder Roxanne, tipo Pedra.",
    DEVON_CORP: "Devon Corporation: pesquisa e tecnologia.",
    TRAINER_SCHOOL: "Escola de Treinadores: aprenda sobre tipos e condições.",
    CUTTER_HOUSE: "Casa do especialista na técnica Cut.",
    RUSTURF_TUNNEL: "Túnel Rusturf: siga pela Rota 116 ao leste.",
    ROUTE116_TIPS: "Dica: use a Bolsa para organizar os itens.",
    ROUTE116_TRAINERS: "Dica: treine seus Pokémon antes de explorar o túnel.",
    TUNNELERS_HOUSE: "Casa dos Escavadores.",
    RUSTURF_ENTRANCE: "Entrada do Túnel Rusturf."
  }.freeze

  def self.sign_stage4(key)
    return false unless state && STAGE4_SIGNS.key?(key)
    pbMessage(_INTL(STAGE4_SIGNS.fetch(key)))
    true
  end

  # QA07: the standalone Hoenn gym events call this map-scoped dispatcher.
  # TrainerBattle.start remains inside the original leader methods; the
  # existing Blue/Decades scaling, local badges and deferred rewards are kept.
  # Other scripts cannot invoke an arbitrary method via the event parameter.
  HOENN_QA7_GYMS = {
    STONE:   [27, :roxanne],
    KNUCKLE: [31, :brawly],
    DYNAMO:  [47, :wattson],
    HEAT:    [63, :flannery],
    BALANCE: [20, :norman],
    FEATHER: [68, :winona],
    MIND:    [82, :tate_liza],
    RAIN:    [87, :juan]
  }.freeze

  def self.qa7_gym_battle(badge)
    flags = state
    config = HOENN_QA7_GYMS[badge]
    return false unless flags && config && $game_map
    _, maps = metadata
    return false unless maps[config[0]] && $game_map.map_id == maps[config[0]]
    if badge == :RAIN && flags["crisis_resolved"] && !rain_badge? && !sootopolis_ice_complete?
      pbMessage(_INTL("Juan: atravesse cada casa dos três pisos de gelo uma vez. Se cair, volte pela escada do porão para tentar de novo."))
      return false
    end
    send(config[1])
  end

  def self.stone_badge?
    flags = state
    return false unless flags && defined?(BlueRegions)
    BlueRegions.local_achievements($PokemonGlobal.blue_regions, "HOENN").include?("STONE")
  end

  def self.roxanne_tm
    flags = state
    return false unless flags && stone_badge?
    if flags["roxanne_tm_given"]
      pbMessage(_INTL("Roxanne: Continue evoluindo suas estratégias de batalha!"))
      return false
    end
    item = [:TM100, :TM39].find do |candidate|
      GameData::Item.exists?(candidate) &&
        GameData::Item.get(candidate).move == :ROCKTOMB
    end
    unless item
      pbMessage(_INTL("Roxanne: A TM Rock Tomb não está registrada neste Blue. Sua recompensa está reservada."))
      return false
    end
    unless $bag && $bag.add(item, 1)
      pbMessage(_INTL("Roxanne: Libere espaço na Bolsa para receber Rock Tomb."))
      return false
    end
    flags["roxanne_tm_given"] = true
    pbMessage(_INTL("Roxanne: Receba Rock Tomb! Use-a com inteligência."))
    true
  end

  def self.roxanne_puzzle(flags)
    return true if flags["roxanne_puzzle_solved"]
    type_choice = pbMessage(
      _INTL("Roxanne: Minha primeira pergunta é sobre uma rocha pura. Qual tipo tem vantagem contra Pedra?"),
      [_INTL("Elétrico"), _INTL("Água"), _INTL("Normal")], -1
    )
    unless type_choice == 1
      pbMessage(_INTL("Roxanne: Pense no que a água de um rio faz às rochas ao longo dos anos."))
      return false
    end
    tactic = pbMessage(
      _INTL("Roxanne: Rock Tomb reduziu sua Velocidade. Qual ação desfaz essa redução durante a batalha?"),
      [_INTL("Usar uma Poção"), _INTL("Esperar um turno"), _INTL("Trocar de Pokémon")], -1
    )
    unless tactic == 2
      pbMessage(_INTL("Roxanne: Uma Poção recupera PS. Ao recolher um Pokémon, mudanças de Velocidade são zeradas."))
      return false
    end
    flags["roxanne_puzzle_solved"] = true
  end

  def self.roxanne
    flags = state
    return false unless flags && $player && !$player.party.empty?
    if stone_badge?
      flags["roxanne_defeated"] = true
      return roxanne_tm
    end
    unless flags["wally_captured"] && flags["forest_aqua_defeated"]
      pbMessage(_INTL("Roxanne: Explore Petalburg Woods e ajude o funcionário Devon antes do desafio."))
      return false
    end
    return false unless roxanne_puzzle(flags)
    pbMessage(_INTL("Roxanne: Agora mostre como usa essas ideias em batalha!"))
    setBattleRule("canLose")
    unless TrainerBattle.start(:BLUE_HOENN_ROXANNE, "Roxanne", 427)
      $player.heal_party if $player.respond_to?(:heal_party)
      return false
    end
    unless BlueRegions.award($PokemonGlobal.blue_regions, "HOENN", "STONE")
      pbMessage(_INTL("Roxanne: Erro ao registrar a Insígnia da Pedra. Verifique o estado regional."))
      return false
    end
    flags["roxanne_defeated"] = true
    pbMessage(_INTL("Você conquistou a Insígnia da Pedra de Hoenn! A técnica Cut está liberada nesta região."))
    roxanne_tm
    true
  end

  def self.cutter
    flags = state
    return false unless flags
    if flags["hm_cut_given"]
      pbMessage(_INTL("Especialista: Ensine Cut a um Pokémon. A Insígnia da Pedra libera seu uso em Hoenn."))
      return false
    end
    candidates = HOENN_FIELD_ITEMS.fetch(:CUT)
    # Legacy saves may already carry a correctly registered HM. Talking to
    # this specialist records local authorization without adding a duplicate.
    if $bag && candidates.any? { |id|
      GameData::Item.exists?(id) && GameData::Item.get(id).move == :CUT && $bag.has?(id)
    }
      flags["hm_cut_given"] = true
      pbMessage(_INTL("Especialista: Registrei seu HM Cut em Hoenn. A Insígnia da Pedra permite usar o movimento."))
      return true
    end
    field_hm_reward(:CUT, candidates, "hm_cut_given",
                    "Você recebeu HM Cut! Precisa da Insígnia da Pedra para usá-lo em Hoenn.")
  end

  def self.cut_tree(event_id)
    flags = state
    return false unless flags && $player && event_id.is_a?(Integer)
    return false unless $game_map && $game_self_switches && $game_map.events[event_id]
    identifier = "cut_tree_#{$game_map.map_id}_#{event_id}"
    if flags[identifier]
      $game_self_switches[[$game_map.map_id, event_id, "A"]] = true
      $game_map.events[event_id].refresh
      return true
    end
    unless flags["hm_cut_given"]
      pbMessage(_INTL("Fale com o especialista de Rustboro para registrar Cut em Hoenn."))
      return false
    end
    return false unless field_move_ready?(:CUT, true)
    return false unless pbConfirmMessage(_INTL("Usar Cut para retirar a árvore?"))
    flags[identifier] = true
    $game_self_switches[[$game_map.map_id, event_id, "A"]] = true
    $game_map.events[event_id].refresh
    pbMessage(_INTL("A árvore foi cortada."))
    true
  end

  def self.teacher
    flags = state
    return false unless flags
    if flags["quick_claw_given"]
      pbMessage(_INTL("Professora: Quick Claw pode fazer seu Pokémon agir primeiro!"))
      return false
    end
    unless GameData::Item.exists?(:QUICKCLAW) && $bag && $bag.add(:QUICKCLAW, 1)
      pbMessage(_INTL("Professora: Confira se o item Quick Claw existe e abra espaço na Bolsa."))
      return false
    end
    flags["quick_claw_given"] = true
    pbMessage(_INTL("Você recebeu Quick Claw na Escola de Treinadores!"))
    true
  end

  def self.rustboro_theft
    flags = state
    return false unless flags && stone_badge?
    return false if flags["devon_theft_seen"]
    flags["devon_theft_seen"] = true
    pbMessage(_INTL("Funcionário Devon: Um recruta Aqua roubou nossos produtos! Ele fugiu pela Rota 116!"))
    true
  end

  def self.briney_route116
    flags = state
    return false unless flags
    if flags["peecko_rescued"]
      pbMessage(_INTL("Mr. Briney: Você salvou Peecko! Depois conversaremos sobre viajar pelo mar."))
    elsif flags["devon_theft_seen"]
      pbMessage(_INTL("Mr. Briney: Um recruta levou minha Wingull Peecko para Rusturf Tunnel."))
    else
      pbMessage(_INTL("Mr. Briney: Eu e Peecko gostamos de caminhar pela Rota 116."))
    end
    true
  end

  def self.peeko
    flags = state
    return false unless flags
    pbMessage(flags["peecko_rescued"] ?
      _INTL("Peecko: Pii! Parece muito feliz por estar segura.") :
      _INTL("Peecko: Pii... Está com medo daquele recruta!"))
    true
  end

  def self.rusturf_goods_reward
    flags = state
    return false unless flags && flags["rusturf_aqua_defeated"]
    return true if flags["devon_goods_recovered"]
    if GameData::Item.exists?(:DEVONGOODS)
      unless $bag && $bag.add(:DEVONGOODS, 1)
        pbMessage(_INTL("Os produtos Devon ainda estão aqui. Abra espaço na Bolsa para recuperá-los."))
        return false
      end
      flags["devon_goods_in_bag"] = true
    else
      flags["devon_goods_virtual"] = true
      pbMessage(_INTL("Os produtos Devon foram registrados como missão regional, pois este Blue não possui o item."))
    end
    flags["devon_goods_recovered"] = true
    pbMessage(_INTL("Você recuperou os produtos roubados da Devon. Retorne à corporação."))
    true
  end

  def self.rusturf_aqua
    flags = state
    return false unless flags && !flags["devon_goods_delivered"]
    # Recover from a missed city touch trigger instead of trapping a save:
    # the Insígnia da Pedra is still mandatory, and the report is unique.
    rustboro_theft if stone_badge? && !flags["devon_theft_seen"]
    unless flags["devon_theft_seen"] && stone_badge?
      pbMessage(_INTL("O túnel está silencioso. Investigue Rustboro após conquistar a Insígnia da Pedra."))
      return false
    end
    unless flags["rusturf_aqua_defeated"]
      pbMessage(_INTL("Recruta Aqua: Não vou devolver os produtos da Devon sem uma batalha!"))
      setBattleRule("canLose")
      unless TrainerBattle.start(:BLUE_HOENN_AQUA, "Recruta", 405)
        $player.heal_party if $player && $player.respond_to?(:heal_party)
        return false
      end
      flags["rusturf_aqua_defeated"] = true
      flags["peecko_rescued"] = true
      pbMessage(_INTL("Peecko está livre e pode voltar com Mr. Briney!"))
    end
    recovered = rusturf_goods_reward
    refresh_rusturf_events
    recovered
  end

  def self.devon_route116
    flags = state
    return false unless flags
    rustboro_theft if stone_badge? && !flags["devon_theft_seen"]
    if flags["devon_goods_recovered"]
      pbMessage(_INTL("Funcionário Devon: Leve nossos produtos à corporação de Rustboro. Obrigado!"))
    elsif flags["devon_theft_seen"]
      pbMessage(_INTL("Funcionário Devon: Precisamos recuperar o pacote roubado no túnel."))
    else
      pbMessage(_INTL("Funcionário Devon: Estamos preparando melhorias para os treinadores."))
    end
    true
  end

  def self.devon_employee
    flags = state
    return false unless flags
    if flags["devon_goods_delivered"]
      if flags["stone_letter_received"] && qa6_at_map?(26)
        fossils = DEVON_FOSSILS.select { |item, _species| $bag&.has?(item) }
        return restore_devon_fossil(fossils) unless fossils.empty?
      end
      pbMessage(_INTL("Devon: O presidente Stone deseja conversar com você."))
      return true
    end
    unless flags["devon_goods_recovered"]
      pbMessage(_INTL("Devon: Procure um funcionário na Rota 116 se quiser ajudar nossa pesquisa."))
      return false
    end
    if flags["devon_goods_in_bag"] && GameData::Item.exists?(:DEVONGOODS)
      unless $bag && $bag.has?(:DEVONGOODS) && $bag.remove(:DEVONGOODS, 1)
        pbMessage(_INTL("Devon: Os produtos não foram encontrados na Bolsa."))
        return false
      end
    end
    flags["devon_goods_delivered"] = true
    pbMessage(_INTL("Devon: Obrigado por devolver os produtos! O presidente está no terceiro andar."))
    true
  end

  DEVON_FOSSILS = { ROOTFOSSIL: :LILEEP, CLAWFOSSIL: :ANORITH }.freeze

  def self.restore_devon_fossil(fossils)
    if !$player || $player.party_full?
      pbMessage(_INTL("Devon: Libere uma vaga na equipe para receber o Pokémon restaurado."))
      return false
    end

    items = fossils.keys
    choices = items.map { |item| GameData::Item.get(item).name }
    choices << _INTL("Cancelar")
    choice = pbMessage(_INTL("Devon: Qual fóssil você quer restaurar?"), choices, -1)
    return false unless choice.between?(0, items.length - 1)

    item = items.fetch(choice)
    species = fossils.fetch(item)
    name = GameData::Species.get(species).name
    return false unless pbConfirmMessage(_INTL("Devon: Restaurar {1} a partir desse fóssil?", name))

    # There are no prompts between taking the fossil and handing over the Pokémon.
    return false if $player.party_full?
    pokemon = Pokemon.new(species, 20)
    return false unless $bag.remove(item, 1)
    delivered = false
    begin
      delivered = pbAddPokemonSilent(pokemon)
    ensure
      if !delivered && !$bag.add(item, 1)
        raise "Devon: não foi possível devolver o fóssil."
      end
    end
    return false unless delivered

    pbMessage(_INTL("Devon: A restauração terminou! {1} entrou na sua equipe.", name))
    true
  end
  private_class_method :restore_devon_fossil

  def self.mr_stone
    flags = state
    return false unless flags
    unless flags["devon_goods_delivered"]
      pbMessage(_INTL("Mr. Stone: Nossa equipe está procurando um pacote que desapareceu."))
      return false
    end
    unless flags["stone_letter_received"]
      if GameData::Item.exists?(:LETTER)
        unless $bag && $bag.add(:LETTER, 1)
          pbMessage(_INTL("Mr. Stone: Libere espaço na Bolsa para receber minha carta."))
          return false
        end
      else
        flags["stone_letter_virtual"] = true
        pbMessage(_INTL("Mr. Stone: A carta para Steven está registrada no diário da viagem."))
      end
      flags["stone_letter_received"] = true
    end
    unless flags["devon_pokenav_received"]
      flags["devon_pokenav_received"] = true
      pbMessage(_INTL("Mr. Stone: Ativei seu PokéNav. Abra o menu para consultar os próximos destinos de Hoenn."))
    end
    if flags["steven_letter_delivered"]
      pbMessage(_INTL("Mr. Stone: Obrigado por levar minha carta a Steven. Consulte o PokéNav se precisar de ajuda."))
    else
      pbMessage(_INTL("Mr. Stone: Leve minha carta a Steven em Dewford. Procure Briney na Rota 104."))
    end
    true
  end

  def self.pokenav_available?
    flags = state
    # Old saves already earned the navigation service by taking Stone's letter.
    !!(flags && flags["devon_goods_delivered"] && flags["stone_letter_received"])
  end

  def self.pokenav
    return false unless pokenav_available?
    flags = state
    destination = if flags["stern_package_delivered"]
                    _INTL("A entrega a Stern está concluída. A Rota 110 liga Slateport a Mauville.")
                  elsif flags["steven_letter_delivered"] && knuckle_badge?
                    _INTL("A carta foi entregue. Converse com Briney em Dewford para seguir a Slateport.")
                  elsif flags["steven_letter_delivered"]
                    _INTL("A carta foi entregue. Desafie Brawly em Dewford antes de embarcar para Slateport.")
                  else
                    _INTL("Leve a carta a Steven em Granite Cave. Briney embarca para Dewford na Rota 104.")
                  end
    pbMessage(_INTL("PokéNav · Destinos de Hoenn\n{1}", destination))
    true
  end

  def self.tunnelers
    flags = state
    return false unless flags
    unless dynamo_badge? && rusturf_shortcut_open?
      pbMessage(_INTL("Escavador: depois de ganhar a Insígnia do Dínamo, abra a passagem com Rock Smash."))
      return false
    end
    return field_hm_reward(:STRENGTH, [:HM04, :HMSTRENGTH],
                           "hm_strength_received",
                           "Escavador: receba Strength! A Insígnia do Calor permite mover pedras em Hoenn.")
  end

  def self.rusturf_shortcut_open?
    flags = state
    !!(flags && flags["rusturf_shortcut_open"])
  end

  def self.rusturf_east_gate
    return false unless state && !rusturf_shortcut_open?
    pbMessage(_INTL("As rochas ainda fecham o atalho. Use Rock Smash dentro do túnel depois de obter a Insígnia do Dínamo."))
    false
  end

  RUSTURF_ROCK_EVENTS = %w[HN4_RusturfRock_1 HN4_RusturfRock_2].freeze

  def self.refresh_rusturf_events
    flags = state
    return unless flags && $game_map && $game_map.map_id == metadata[1][157]
    events = $game_map.events.values.to_h { |event| [event.name, event] }
    delivered = flags["devon_goods_delivered"]
    events["HN4_NPC_157_20_9"]&.erase if delivered || flags["peecko_rescued"]
    events["HN4_AquaRusturf"]&.erase if delivered || flags["devon_goods_recovered"]
    return unless flags["rusturf_shortcut_open"] && $game_self_switches
    RUSTURF_ROCK_EVENTS.each do |name|
      rock = events[name]
      next unless rock
      key = [$game_map.map_id, rock.id, "A"]
      next if $game_self_switches[key]
      $game_self_switches[key] = true
      rock.refresh
    end
    partner = events["HN8_RusturfWest"]
    partner.moveto(32, 9) if partner && [partner.x, partner.y] == [27, 9]
  end

  def self.rusturf_couple
    flags = state
    return false unless flags && $game_map && $game_map.map_id == metadata[1][157]
    unless rusturf_shortcut_open?
      pbMessage(_INTL("As pedras fecharam a passagem. Rock Smash pode remover o bloqueio."))
      return false
    end
    pbMessage(_INTL("A passagem está livre! Agora podemos voltar juntos para Verdanturf."))
    tunnelers
  end

  def self.rusturf_rock(event_id)
    flags = state
    return false unless flags && $game_map && $game_map.map_id == metadata[1][157]
    event = $game_map.events[event_id]
    return false unless event && RUSTURF_ROCK_EVENTS.include?(event.name)
    unless flags["rock_smash_given"]
      pbMessage(_INTL("Procure o morador de Mauville que ensina Rock Smash."))
      return false
    end
    return false unless rock_smash_obstacle(event_id)
    flags["rusturf_shortcut_open"] = true
    refresh_rusturf_events
    pbMessage(_INTL("A passagem se abriu. O casal pode se reunir no túnel."))
    true
  end



  # Stage 05: storyline is persisted ONLY in blue_regions["hoenn_pilot"].
  # Brawly awards the existing KNUCKLE milestone; never a native Blue badge.
  STAGE5_SIGNS = {
    DEWFORD_GYM: "Ginásio de Dewford. Brawly utiliza Pokémon Lutadores.",
    DEWFORD_TOWN: "Dewford: uma ilha tranquila ao lado de Granite Cave.",
    DEWFORD_SHORE: "Moradora: Perto das pedras do cais a linha enrosca. Procure um ponto de água livre e espere a fisgada.",
    DEWFORD_SUPPLIES: "Morador: Levo uma Corda de Fuga quando desço às galerias. Com a luz apagada, marque o caminho de volta.",
    DEWFORD_PIER: "Moradora: Briney espera no cais. Para seguir até Slateport, converse com Brawly e entregue a carta a Steven.",
    BRAWLY_GYM: "Insígnia do Punho: permite usar Flash em Hoenn.",
    SLATEPORT_CITY: "Slateport: cidade portuária e centro de pesquisa marinha.",
    SLATEPORT_SHIPYARD: "Estaleiro Stern: converse com a equipe para localizar o capitão.",
    SLATEPORT_HARBOR: "Porto de Slateport. Consulte o balcão para informações do cais e da balsa.",
    POKEMON_FAN_CLUB: "Clube dos Fãs: troque histórias com treinadores.",
    SLATEPORT_MART: "Poké Mart de Slateport.",
    OCEANIC_MUSEUM: "Museu Oceânico: pesquisas sobre a vida marinha.",
    GRANITE_CAVE: "Granite Cave: cuidado com os túneis e as escadas.",
    SEASIDE_HOUSE: "Casa da Praia, na Rota 109."
  }.freeze

  def self.sign_stage5(key)
    return false unless state && STAGE5_SIGNS.key?(key)
    pbMessage(_INTL(STAGE5_SIGNS.fetch(key)))
    true
  end

  def self.knuckle_badge?
    return false unless state && defined?(BlueRegions)
    BlueRegions.local_achievements($PokemonGlobal.blue_regions, "HOENN").include?("KNUCKLE")
  end

  # A verified item is preferable to guessing a TM index that may be
  # reassigned by Decades. Keep pending rewards until the real move is found.
  def self.give_move_tm(flag, move, candidates, message)
    flags = state
    return false unless flags && !flags[flag]
    item = candidates.find do |candidate|
      GameData::Item.exists?(candidate) &&
        GameData::Item.get(candidate).respond_to?(:move) &&
        GameData::Item.get(candidate).move == move
    end
    unless item
      pbMessage(_INTL("Recompensa pendente: a TM deste movimento ainda não está cadastrada."))
      return false
    end
    unless $bag && $bag.add(item, 1)
      pbMessage(_INTL("Libere espaço na Bolsa para receber a TM."))
      return false
    end
    flags[flag] = true
    pbMessage(_INTL(message))
    true
  end

  def self.brawly
    flags = state
    return false unless flags && $player && !$player.party.empty?
    return give_move_tm("brawly_tm_given", :BULKUP, [:TM08, :TM064, :TM0640],
                        "Brawly: receba Bulk Up!") if knuckle_badge?
    unless stone_badge? && flags["peecko_rescued"]
      pbMessage(_INTL("Brawly: só aceitarei o desafio após sua primeira insígnia e o resgate de Peecko."))
      return false
    end
    pbMessage(_INTL("Brawly: mostrarei a força dos Pokémon Lutadores!"))
    setBattleRule("canLose")
    unless TrainerBattle.start(:BLUE_HOENN_BRAWLY, "Brawly", 531)
      $player.heal_party if $player.respond_to?(:heal_party)
      return false
    end
    unless BlueRegions.award($PokemonGlobal.blue_regions, "HOENN", "KNUCKLE")
      pbMessage(_INTL("Brawly: erro ao registrar a Insígnia do Punho regional."))
      return false
    end
    flags["brawly_defeated"] = true
    refresh_dewford_light
    pbMessage(_INTL("Você conquistou a Insígnia do Punho de Hoenn! Flash está liberado nesta região."))
    give_move_tm("brawly_tm_given", :BULKUP, [:TM08, :TM064, :TM0640],
                 "Brawly: receba Bulk Up!")
    true
  end

  def self.refresh_dewford_light
    flags = state
    return unless flags && $game_map && $game_map.map_id == metadata[1][31] &&
                  $game_map.metadata&.dark_map
    darkness = $game_temp&.darkness_sprite
    return unless darkness && !darkness.disposed?
    victories = flags.count { |key, won| won == true && key.start_with?("trainer_31_") }
    fraction = knuckle_badge? ? 1.0 : [victories, 6].min / 7.0
    darkness.radius = (darkness.radiusMin + (darkness.radiusMax - darkness.radiusMin) * fraction).round
  end

  def self.old_rod_fisherman
    flags = state
    return false unless flags && $bag && GameData::Item.exists?(:OLDROD)
    if flags["old_rod_received"]
      pbMessage(_INTL("Pescador: Fique de frente para a água e use a Vara Velha na Bolsa."))
      return false
    end
    unless $bag.has?(:OLDROD) || $bag.add(:OLDROD, 1)
      pbMessage(_INTL("Pescador: Abra espaço na Bolsa para levar a Vara Velha."))
      return false
    end
    flags["old_rod_received"] = true
    pbMessage(_INTL("Pescador: Pode usar esta Vara Velha. Recolha a linha assim que sentir uma fisgada."))
    true
  end

  def self.flash_hiker
    flags = state
    return false unless flags
    if flags["hm_flash_received"]
      pbMessage(_INTL("Montanhista: Ensine Flash a um Pokémon. A Insígnia do Punho libera seu uso em cavernas escuras."))
      return false
    end
    field_hm_reward(:FLASH, HOENN_FIELD_ITEMS.fetch(:FLASH), "hm_flash_received",
                    "Você recebeu Flash! Ensine o golpe e conquiste a Insígnia do Punho para iluminar cavernas.")
  end

  def self.flash_field_result(selected = nil)
    flags = state
    return :unavailable unless flags
    return :badge unless knuckle_badge?
    return :hm unless flags["hm_flash_received"]
    return :unavailable if $game_map && $game_map.map_id == metadata[1][31]
    return :pokemon unless $player && $player.party.any? { |pkmn|
      (!selected || pkmn.equal?(selected)) && pkmn.able? && pkmn.hasMove?(:FLASH)
    }
    :allowed
  end

  def self.steven_letter
    flags = state
    return false unless flags
    unless flags["stone_letter_received"]
      pbMessage(_INTL("Steven: Mr. Stone ainda não lhe entregou nenhuma carta."))
      return false
    end
    unless flags["steven_letter_delivered"]
      if GameData::Item.exists?(:LETTER) && !flags["stone_letter_virtual"]
        unless $bag && $bag.has?(:LETTER) && $bag.remove(:LETTER, 1)
          pbMessage(_INTL("Steven: a carta não está na sua Bolsa."))
          return false
        end
      end
      flags["steven_letter_delivered"] = true
      pbMessage(_INTL("Steven: agradeço pela carta de meu pai. Boa sorte em Hoenn!"))
    end
    return false if flags["steven_tm_given"]
    give_move_tm("steven_tm_given", :STEELWING, [:TM47, :TM051],
                 "Steven: aceite a TM Steel Wing como agradecimento!")
  end

  def self.boat_to(source_id)
    flags = state
    return false unless flags
    return false unless [105, 28, 111].include?(source_id)
    unless defined?(BlueRegionTravel) && BlueRegionTravel.respond_to?(:move_to) &&
           defined?($game_temp) && $game_temp && defined?($scene) && $scene &&
           defined?($game_map) && $game_map && !$game_temp.in_battle
      pbMessage(_INTL("O barco ainda não está disponível neste ambiente do jogo."))
      return false
    end
    return false unless flags["peecko_rescued"] && flags["stone_letter_received"]
    _, mapped = metadata
    origin = mapped.key($game_map.map_id)
    courses = {105 => [28], 28 => [105, 111], 111 => [28]}
    return false unless courses.fetch(origin, []).include?(source_id)
    return false if (origin == 111 || source_id == 111) && !flags["steven_letter_delivered"]
    return false if source_id == 111 && !knuckle_badge?
    positions = {105 => [11, 6, 2], 28 => [12, 10, 2], 111 => [21, 23, 2]}
    map_id = mapped[source_id]
    return false unless map_id
    to = [map_id, *positions.fetch(source_id)]
    previous = [$game_map.map_id, $game_player.x, $game_player.y, $game_player.direction]
    begin
      pbFadeOutIn { BlueRegionTravel.move_to(to) }
      true
    rescue StandardError => error
      begin
        pbFadeOutIn { BlueRegionTravel.move_to(previous) } if $game_map.map_id != previous[0]
      rescue StandardError
        # Leave the original error visible; NEVER mutate regional flags here.
      end
      pbMessage(_INTL("A travessia não pôde ser concluída: {1}", error.message))
      false
    end
  end

  def self.dewford_boat
    flags = state
    return false unless flags && flags["peecko_rescued"] && flags["stone_letter_received"]
    if knuckle_badge? && flags["steven_letter_delivered"] &&
       pbConfirmMessage(_INTL("Mr. Briney: seguir para a praia de Slateport agora?"))
      return boat_to(111)
    end
    return false unless pbConfirmMessage(_INTL("Mr. Briney: voltar à minha casa na Rota 104?"))
    boat_to(105)
  end

  def self.slateport_boat
    return false unless state && $PokemonGlobal.blue_regions["hoenn_pilot"]["steven_letter_delivered"]
    return false unless pbConfirmMessage(_INTL("Mr. Briney: viajar de volta para Dewford?"))
    boat_to(28)
  end

  SLATEPORT_SHOPS = {
    HERBS: [32, [:ENERGYPOWDER, :ENERGYROOT, :HEALPOWDER, :REVIVALHERB],
            "Ervas de Slateport. Os remédios amargos podem afetar a amizade."],
    SUPPLIES: [32, [:GREATBALL, :REPEL, :SUPERREPEL, :ESCAPEROPE],
               "Suprimentos de viagem. Pode escolher o que precisa para a estrada."],
    REFRESHMENTS: [112, [:FRESHWATER, :SODAPOP, :LEMONADE],
                   "Casa da Praia. Temos bebidas frescas para a sua equipe."]
  }.freeze

  def self.slateport_service_here?(source)
    state && $game_map && $game_map.map_id == metadata[1][source]
  end

  def self.slateport_shop(service)
    offering = SLATEPORT_SHOPS[service]
    return false unless offering && slateport_service_here?(offering[0])
    _, items, greeting = offering
    stock = items.select { |item| GameData::Item.exists?(item) }
    if stock.empty?
      pbMessage(_INTL("Hoje estamos sem mercadoria."))
      return false
    end
    pbPokemonMart(stock, _INTL(greeting))
    true
  end

  def self.slateport_harbor
    return false unless slateport_service_here?(33)
    flags = state
    choices = [_INTL("Balsa para Dewford"), _INTL("Capitão Stern"), _INTL("Operações do porto"), _INTL("Sair")]
    case pbMessage(_INTL("Balcão do porto. O que você gostaria de consultar?"), choices, -1)
    when 0
      if knuckle_badge? && flags["steven_letter_delivered"]
        pbMessage(_INTL("Briney faz a travessia para Dewford. Procure a balsa na praia da Rota 109, ao sul da cidade."))
      else
        pbMessage(_INTL("Briney organiza a travessia na praia da Rota 109. Converse com ele sobre o embarque."))
      end
    when 1
      if flags["slateport_submarine_stolen"]
        pbMessage(_INTL("Stern está coordenando as buscas. A última pista aponta para o esconderijo a leste de Lilycove."))
      elsif flags["groudon_awakened"] && flags["stern_package_delivered"]
        pbMessage(_INTL("Stern está no cais técnico. Consulte Operações do porto para encontrá-lo."))
      elsif flags["stern_package_delivered"]
        pbMessage(_INTL("O Museu Oceânico já recebeu a encomenda da Devon. A equipe de Stern trabalha entre o museu e o estaleiro."))
      elsif flags["stern_delivery_ready"]
        pbMessage(_INTL("O estaleiro encaminhou sua entrega ao Museu Oceânico. Stern está no andar de cima."))
      else
        pbMessage(_INTL("Para entregar uma encomenda a Stern, fale primeiro com a equipe do estaleiro."))
      end
    when 2
      if flags["slateport_submarine_stolen"]
        pbMessage(_INTL("A área técnica foi isolada após o roubo do submarino. A travessia de Briney sai da praia."))
      elsif flags["groudon_awakened"] && flags["stern_package_delivered"]
        return slateport_submarine_news
      else
        pbMessage(_INTL("Este cais atende embarcações de pesquisa e carga. A balsa de passageiros sai pela Rota 109."))
      end
    else
      return false
    end
    true
  end

  def self.shipyard
    flags = state
    return false unless flags
    unless flags["devon_goods_delivered"] && flags["stone_letter_received"]
      pbMessage(_INTL("Estaleiro: os pesquisadores aguardam uma entrega da Devon de Rustboro."))
      return false
    end
    if flags["stern_package_delivered"]
      pbMessage(_INTL("Estaleiro: agradecemos por proteger os produtos da Devon!"))
      return true
    end
    flags["stern_delivery_ready"] = true
    pbMessage(_INTL("Estaleiro: o capitão Stern está no Museu Oceânico. O pacote da Devon deve ser entregue a ele."))
    true
  end

  def self.museum_entry
    flags = state
    return false unless flags
    return true if flags["museum_fee_paid"]
    if !$player || !$player.respond_to?(:money) || $player.money < 50
      pbMessage(_INTL("Museu Oceânico: a entrada custa ₽50. Dinheiro insuficiente."))
      $game_player.moveto($game_player.x, 10) if $game_player
      return false
    end
    unless pbConfirmMessage(_INTL("Museu Oceânico: pagar ₽50 pela entrada?"))
      $game_player.moveto($game_player.x, 10) if $game_player
      return false
    end
    $player.money -= 50
    flags["museum_fee_paid"] = true
    pbMessage(_INTL("Bilhete do Museu Oceânico registrado."))
    true
  end

  def self.museum_aqua(index)
    flags = state
    return false unless flags && [1, 2].include?(index)
    key = "museum_aqua_#{index}_defeated"
    if flags[key]
      pbMessage(_INTL("Recruta Aqua: você já me venceu. Estou recuando!"))
      return false
    end
    unless flags["stern_delivery_ready"] && flags["museum_fee_paid"]
      pbMessage(_INTL("Recruta Aqua: ainda não é hora de batalhar."))
      return false
    end
    if index == 2 && !flags["museum_aqua_1_defeated"]
      pbMessage(_INTL("Recruta Aqua: meu parceiro vai cuidar de você primeiro!"))
      return false
    end
    version = index == 1 ? 539 : 540
    pbMessage(_INTL("Recruta Aqua: os produtos da Devon agora pertencem à nossa equipe!"))
    setBattleRule("canLose")
    unless TrainerBattle.start(:BLUE_HOENN_AQUA, "Recruta", version)
      $player.heal_party if $player && $player.respond_to?(:heal_party)
      return false
    end
    flags[key] = true
    pbMessage(_INTL("O recruta Aqua foi derrotado."))
    true
  end

  def self.stern
    flags = state
    return false unless flags
    unless flags["stern_delivery_ready"] && flags["museum_fee_paid"]
      pbMessage(_INTL("Capitão Stern: você veio do estaleiro com a encomenda da Devon?"))
      return false
    end
    unless flags["museum_aqua_1_defeated"] && flags["museum_aqua_2_defeated"]
      pbMessage(_INTL("Stern: dois membros da Equipe Aqua estão ameaçando minha pesquisa. Enfrente-os!"))
      return false
    end
    if flags["stern_package_delivered"]
      if flags["slateport_submarine_stolen"]
        pbMessage(_INTL("Capitão Stern: o sinal do submarino sumiu perto de Lilycove. Procure a entrada da equipe a leste da cidade."))
      elsif flags["groudon_awakened"]
        pbMessage(_INTL("Capitão Stern: detectamos um sinal estranho no cais. Vá ao porto e consulte Operações do porto. Vou ao seu encontro."))
      else
        pbMessage(_INTL("Capitão Stern: os produtos da Devon estão seguros. Obrigado!"))
      end
      return true
    end
    flags["stern_package_delivered"] = true
    pbMessage(_INTL("Capitão Stern: obrigado! A encomenda da Devon chegou em segurança."))
    true
  end

  def self.slateport_exit_blocked?(destination_y)
    return false unless destination_y < 0 && $game_map
    flags = state
    flags && !flags["stern_package_delivered"] && $game_map.map_id == metadata[1][32]
  end

  def self.slateport_north_gate
    flags = state
    return false unless flags
    return true if flags["stern_package_delivered"]
    pbMessage(_INTL("Antes de ir à Rota 110, conclua a entrega ao Capitão Stern."))
    $game_player.moveto($game_player.x, 2) if $game_player && $game_player.y == 1
    false
  end

  def self.soothe_bell
    flags = state
    return false unless flags
    return false if flags["soothe_bell_given"]
    unless GameData::Item.exists?(:SOOTHEBELL) && $bag && $bag.add(:SOOTHEBELL, 1)
      pbMessage(_INTL("Clube Pokémon: abra espaço na Bolsa para receber Soothe Bell."))
      return false
    end
    flags["soothe_bell_given"] = true
    pbMessage(_INTL("Você recebeu Soothe Bell!"))
    true
  end

  def self.soft_sand
    flags = state
    return false unless flags
    return false if flags["soft_sand_given"]
    unless GameData::Item.exists?(:SOFTSAND) && $bag && $bag.add(:SOFTSAND, 1)
      pbMessage(_INTL("Praia: deixe espaço para receber Soft Sand."))
      return false
    end
    flags["soft_sand_given"] = true
    pbMessage(_INTL("Você recebeu Soft Sand!"))
    true
  end



  # Hoenn Stage 06 — events are guarded by BlueHoennPilot.state; no Decades,
  # Kanto, Johto or Sinnoh save data or native badge fields are mutated.
  STAGE6_SIGNS = {
    MAUVILLE: "Mauville: cidade dos encontros e da eletricidade.",
    MAUVILLE_GYM: "Ginásio de Mauville. Líder Wattson, tipo Elétrico.",
    RYDEL: "Rydel's Cycles: Mach Bike e Acro Bike disponíveis.",
    CYCLING_SIGN: "Cycling Road: é obrigatório ter uma bicicleta.",
    CYCLING_NORTH_SIGN: "Cycling Road. Portaria norte.",
    TRICK_HOUSE: "Casa dos Truques. Slateport fica ao sul e Mauville fica ao norte.",
    SLATEPORT_DIRECTION: "Slateport fica ao sul.",
    MAUVILLE_DIRECTION: "Mauville fica ao norte."
  }.freeze

  def self.sign_stage6(key)
    return false unless state && STAGE6_SIGNS.key?(key)
    pbMessage(_INTL(STAGE6_SIGNS.fetch(key)))
    true
  end

  def self.dynamo_badge?
    return false unless state && defined?(BlueRegions)
    BlueRegions.local_achievements($PokemonGlobal.blue_regions, "HOENN").include?("DYNAMO")
  end

  def self.rival_110_itemfinder
    flags = state
    return false unless flags && flags["rival_110_done"] && !flags["rival_110_itemfinder"]
    unless GameData::Item.exists?(:ITEMFINDER) && $bag && $bag.add(:ITEMFINDER, 1)
      pbMessage(_INTL("O Itemfinder está reservado. Abra espaço na Bolsa e converse novamente com o rival."))
      return false
    end
    flags["rival_110_itemfinder"] = true
    pbMessage(_INTL("Você recebeu o Itemfinder do rival!"))
    true
  end

  RIVAL_110_VERSIONS = { TREECKO: 610, TORCHIC: 611, MUDKIP: 612 }.freeze

  def self.rival_110
    flags = state
    return false unless flags && starter && $player && !$player.party.empty?
    unless flags["stern_package_delivered"]
      pbMessage(_INTL("Seu rival está mais ao norte. Primeiro conclua a entrega a Stern."))
      return false
    end
    return rival_110_itemfinder if flags["rival_110_done"]
    name = rival_name
    version = RIVAL_110_VERSIONS.fetch(starter)
    pbMessage(_INTL("{1}: vamos testar o quanto sua equipe cresceu!", name))
    setBattleRule("canLose")
    unless TrainerBattle.start(:RIVAL1, name, version)
      $player.heal_party if $player.respond_to?(:heal_party)
      pbMessage(_INTL("{1}: treine mais e depois me desafie!", name))
      return false
    end
    flags["rival_110_done"] = true
    pbMessage(_INTL("{1}: você está cada vez mais forte. Siga até Mauville!", name))
    rival_110_itemfinder
    true
  end

  def self.wally_mauville
    flags = state
    return false unless flags && $player && !$player.party.empty?
    unless flags["rival_110_done"] && flags["wally_captured"]
      pbMessage(_INTL("Wally: vou praticar minhas batalhas e esperar você se preparar."))
      return false
    end
    if flags["wally_mauville_done"]
      pbMessage(_INTL("Wally: vou continuar treinando para ficar mais forte!"))
      return false
    end
    pbMessage(_INTL("Wally: Ralts e eu queremos desafiá-lo antes de você entrar no ginásio!"))
    setBattleRule("canLose")
    unless TrainerBattle.start(:BLUE_HOENN_WALLY, "Wally", 641)
      $player.heal_party if $player.respond_to?(:heal_party)
      pbMessage(_INTL("Wally: está bem, podemos tentar de novo depois!"))
      return false
    end
    flags["wally_mauville_done"] = true
    pbMessage(_INTL("Wally: você venceu! Vou continuar meu treinamento com meu tio."))
    clear_mauville_gym_door
    true
  end

  def self.clear_mauville_gym_door
    return unless state&.fetch("wally_mauville_done", false) &&
                  $game_map && $game_map.map_id == metadata[1][41]
    wally = $game_map.events.values.find { |event| event.name == "HN6_Wally_Mauville" }
    return unless wally && [wally.x, wally.y] == [8, 6]
    wally.moveto(7, 7)
  end

  def self.wally_uncle_mauville
    flags = state
    return false unless flags
    pbMessage(flags["wally_mauville_done"] ?
      _INTL("Tio de Wally: obrigado por estimular o treinamento dele!") :
      _INTL("Tio de Wally: Wally quer testar a própria força. Converse com ele!"))
    true
  end

  def self.wattson_tm
    flags = state
    return false unless flags && dynamo_badge?
    return false if flags["wattson_tm_given"]
    give_move_tm("wattson_tm_given", :SHOCKWAVE, [:TM34, :TM039],
                 "Wattson: receba a TM Shock Wave!")
  end

  def self.wattson
    flags = state
    return false unless flags && $player && !$player.party.empty?
    return wattson_tm if dynamo_badge?
    unless knuckle_badge? && flags["stern_package_delivered"] &&
           flags["rival_110_done"] && flags["wally_mauville_done"]
      pbMessage(_INTL("Wattson: conclua Slateport, a Rota 110 e a batalha de Wally antes do desafio."))
      return false
    end
    unless flags["wattson_switch_blue_open"]
      pbMessage(_INTL("Wattson: use um interruptor para desativar as barreiras azuis."))
      return false
    end
    pbMessage(_INTL("Wattson: hahaha! Mostre a energia dos seus Pokémon!"))
    setBattleRule("canLose")
    unless TrainerBattle.start(:BLUE_HOENN_WATTSON, "Wattson", 647)
      $player.heal_party if $player.respond_to?(:heal_party)
      return false
    end
    unless BlueRegions.award($PokemonGlobal.blue_regions, "HOENN", "DYNAMO")
      pbMessage(_INTL("Wattson: não foi possível registrar a Insígnia do Dínamo."))
      return false
    end
    flags["wattson_defeated"] = true
    pbMessage(_INTL("Você conquistou a Insígnia do Dínamo de Hoenn! Rock Smash fica autorizado nesta região."))
    wattson_tm
    true
  end

  def self.rock_smash_user
    $player&.party&.find do |pkmn|
      pkmn.respond_to?(:hasMove?) && pkmn.hasMove?(:ROCKSMASH) &&
        (!pkmn.respond_to?(:able?) || pkmn.able?)
    end
  end

  def self.rock_smash_teacher
    flags = state
    return false unless flags
    return false if flags["rock_smash_given"]
    field_hm_reward(:ROCKSMASH, HOENN_FIELD_ITEMS.fetch(:ROCKSMASH), "rock_smash_given",
                    "Você recebeu Rock Smash! A Insígnia do Dínamo autoriza seu uso em Hoenn.")
  end

  def self.rydel_bikes
    flags = state
    return false unless flags && $bag
    unless BIKES.all? { |item| GameData::Item.exists?(item) }
      pbMessage(_INTL("Rydel: faltam os itens Mach Bike ou Acro Bike nesta instalação."))
      return false
    end
    choice = pbMessage(_INTL("Rydel: qual bicicleta deseja usar?"),
                       [_INTL("Mach Bike"), _INTL("Acro Bike"), _INTL("Cancelar")], -1)
    return false unless [0, 1].include?(choice)
    wanted = BIKES[choice]
    if $bag.has?(wanted)
      pbMessage(_INTL("Rydel: você já possui essa bicicleta."))
      return false
    end
    old = BIKES.find { |item| item != wanted && $bag.has?(item) }
    unless $bag.add(wanted, 1)
      pbMessage(_INTL("Rydel: abra espaço na Bolsa antes de receber a bicicleta."))
      return false
    end
    if old && !$bag.remove(old, 1)
      $bag.remove(wanted, 1)
      pbMessage(_INTL("Rydel: não foi possível trocar. Sua bicicleta anterior foi mantida."))
      return false
    end
    if old && $bag.registered_items.include?(old)
      $bag.registered_items.map! { |item| item == old ? wanted : item }.uniq!
    end
    flags["bike_chosen"] = wanted.to_s
    pbMessage(_INTL("Rydel: você recebeu a {1}! Pode trocar comigo sempre que quiser.",
                     wanted == :MACHBIKE ? "Mach Bike" : "Acro Bike"))
    advice = wanted == :MACHBIKE ? "A Mach Bike é mais rápida." :
      "Na Cycling Road, pressione o botão de correr com a Acro Bike parada. De frente para o obstáculo de treino, você salta por cima dele."
    pbMessage(_INTL(advice))
    true
  end

  def self.hoenn_bike
    return unless $PokemonGlobal&.blue_regions&.fetch("current", nil) == "HOENN" && $bag
    BIKES.find { |item| GameData::Item.exists?(item) && $bag.has?(item) }
  end

  def self.has_hoenn_bike?
    !hoenn_bike.nil?
  end

  # The imported deck artwork has wall collision even on its paved tiles.
  # Keep railings and supports on their original collision rules.
  CYCLING_DECK_TILES = [
    2074, 2075, 2076, 2077, 2082, 2083, 2084, 2085,
    2097, 2098, 2099, 2100, 2105, 2106, 2107, 2108
  ].freeze

  module CyclingRoadPassability
    def playerPassable?(x, y, direction, player)
      if @tileset_name == "BLUE_HOENN_RSE_Outside" && $PokemonGlobal.bicycle &&
         @map_id == BlueHoennPilot.metadata[1][114]
        top_tile = [2, 1, 0].lazy.map { |layer| data[x, y, layer] }.find { |tile| tile && tile > 0 }
        return true if BlueHoennPilot::CYCLING_DECK_TILES.include?(top_tile)
      end
      super
    end
  end

  module BikeMovement
    def set_movement_type(type)
      super
      if [:cycling, :cycling_fast].include?(type) && !@move_route_forcing &&
         BlueHoennPilot.hoenn_bike == :MACHBIKE
        self.move_speed = 6
      end
    end

    def update_command_new
      if $PokemonGlobal.bicycle && Input.trigger?(Input::BACK) && Input.dir4 == 0 &&
         !moving? && !jumping? && !@move_route_forcing && !$PokemonGlobal.forced_movement? &&
         !pbMapInterpreterRunning? && !$game_temp.message_window_showing &&
         !$game_temp.in_mini_update && !$game_temp.in_menu && !$game_temp.in_battle &&
         BlueHoennPilot.hoenn_bike == :ACROBIKE && $game_map.map_id == BlueHoennPilot.metadata[1][114]
        cycling_road_hop
        return
      end
      super
    end

    def cycling_road_hop
      hurdle = pbFacingEvent
      dx = direction == 6 ? 2 : (direction == 4 ? -2 : 0)
      if dx != 0 && hurdle&.name == BlueHoennPilot::CYCLING_HURDLE_NAME &&
         passable?(x + dx, y, 0)
        before = x
        jump(dx, 0)
        if x != before
          pbSEPlay("Player jump")
          BlueHoennPilot.state["cycling_course_cleared"] = true
          return
        end
      end
      jump(0, 0)
    end
  end

  def self.cycling_course_bump
    return false unless state && $game_map.map_id == metadata[1][114] && $PokemonGlobal.bicycle
    pbSEPlay("Player fall")
    pbFadeOutIn { $game_player.moveto(12, 55) }
    pbMessage(_INTL("Você perdeu o equilíbrio e voltou ao início do treino. Use a Acro Bike para saltar o obstáculo."))
    true
  end

  module BikeIcons
    def icon_filename(item)
      filename = super
      return filename unless filename == "Graphics/Items/000" &&
                             BlueHoennPilot::BIKES.include?(try_get(item)&.id)
      super(:BICYCLE)
    end
  end

  def self.cycling_gate(dest_source, x, y)
    flags = state
    return false unless flags
    landing = CYCLING_GATES[[dest_source, x, y]]
    return false unless landing
    # Players may ALWAYS leave the cycling route, even if they discarded
    # their bicycle during a legacy save migration.
    unless dest_source == 115 || has_hoenn_bike?
      pbMessage(_INTL("Portaria: você precisa da Mach Bike ou da Acro Bike para entrar."))
      return false
    end
    unless defined?(BlueRegionTravel) && BlueRegionTravel.respond_to?(:move_to) &&
           defined?($game_temp) && $game_temp && defined?($scene) && $scene &&
           defined?($game_player) && $game_player && defined?($game_map) && $game_map
      pbMessage(_INTL("A Cycling Road exige uma transferência segura do jogo."))
      return false
    end
    _, maps = metadata
    dest_id = maps[dest_source]
    origin_id = maps[dest_source == 114 ? 115 : 114]
    return false unless dest_id && $game_map.map_id == origin_id && !$game_temp.in_battle
    before = [$game_map.map_id, $game_player.x, $game_player.y, $game_player.direction]
    begin
      pbFadeOutIn { BlueRegionTravel.move_to([dest_id, *landing, 2]) }
      flags["cycling_road_visited"] = true if dest_source == 114
      true
    rescue StandardError => error
      begin
        pbFadeOutIn { BlueRegionTravel.move_to(before) } if $game_map.map_id != before[0]
      rescue StandardError
        # Fail safely; do not mark any travel/badge flags on a failed move.
      end
      pbMessage(_INTL("Portaria: viagem cancelada ({1}).", error.message))
      false
    end
  end

  def self.wattson_gate
    return false unless state
    pbMessage(_INTL("Uma barreira elétrica bloqueia o caminho. Procure os interruptores."))
    false
  end

  def self.wattson_switch(blue_ids, pink_ids)
    flags = state
    return false unless flags && $game_map && $game_self_switches &&
                        blue_ids.is_a?(Array) && pink_ids.is_a?(Array)
    _, maps = metadata
    return false unless $game_map.map_id == maps[47]
    flags["wattson_switch_blue_open"] = !flags["wattson_switch_blue_open"]
    blue_open = flags["wattson_switch_blue_open"]
    {blue_ids => blue_open, pink_ids => !blue_open}.each do |ids, open|
      ids.each do |id|
        next unless id.is_a?(Integer) && $game_map.events[id]
        $game_self_switches[[$game_map.map_id, id, "A"]] = open
        $game_map.events[id].refresh
      end
    end
    pbMessage(blue_open ?
      _INTL("O circuito azul foi desativado e o rosa ficou energizado!") :
      _INTL("O circuito rosa foi desativado e o azul ficou energizado!"))
    true
  end

  def self.mauville_future_gate
    return false unless state
    pbMessage(_INTL("Essa saída de Mauville será liberada ao adicionar as próximas rotas de Hoenn."))
    if $game_player
      $game_player.moveto(38, $game_player.y) if $game_player.x == 39
      $game_player.moveto($game_player.x, 1) if $game_player.y == 0
    end
    false
  end



  # Stage 07 — all story flags remain local to the Hoenn pilot, never to
  # $player.badges or an existing Decades/Kanto/Johto/other region save.
  STAGE7_SIGNS = {
    FALLARBOR: "Fallarbor: cidade tranquila entre cinzas vulcânicas.",
    LAVARIDGE: "Lavaridge: fontes termais aquecidas pelo vulcão.",
    LAVARIDGE_GYM: "Ginásio de Flannery: Pokémon do tipo Fogo.",
    ROUTE111: "Rota 111: cuidado com as pedras e a passagem do deserto.",
    MT_CHIMNEY: "Mt. Chimney: o teleférico leva ao topo do vulcão.",
    FALLARBOR_SIGN: "Rota 113: cinzas vulcânicas e a cidade de Fallarbor.",
    METEOR_FALLS: "Meteor Falls: a Equipe Magma foi avistada na região.",
    JAGGED_PASS: "Jagged Pass: trilha íngreme que leva a Lavaridge."
  }.freeze

  GYM_STEAM_COORDINATES = [
    [12,24],[37,24],[10,15],[35,15],[7,20],[32,20],
    [2,23],[27,23],[3,20],[28,20],[2,16],[27,16],
    [2,12],[27,12],[4,9],[29,9],[9,8],[34,8],
    [14,9],[39,9],[14,18],[39,18]
  ].freeze

  def self.sign_stage7(key)
    return false unless state && STAGE7_SIGNS.key?(key)
    pbMessage(_INTL(STAGE7_SIGNS.fetch(key)))
    true
  end

  def self.heat_badge?
    return false unless state && defined?(BlueRegions)
    BlueRegions.local_achievements($PokemonGlobal.blue_regions, "HOENN").include?("HEAT")
  end

  def self.meteor_falls_ambush
    flags=state
    return false unless flags
    unless flags["stern_package_delivered"] && dynamo_badge?
      pbMessage(_INTL("Cozmo: se vai seguir pelo vulcão, passe primeiro no ginásio de Mauville."))
      return false
    end
    if flags["meteorite_recovered"]
      pbMessage(_INTL("Cozmo: podemos cuidar do meteorito no meu laboratório, em Fallarbor."))
      return false
    end
    if flags["meteorite_stolen"]
      pbMessage(_INTL("Professor Cozmo: a Equipe Magma levou o meteorito para Mt. Chimney!"))
      return false
    end
    if qa6_at_map?(191) && $game_map.events.values.any? { |e| e.name == "HN9_MeteorMagma" }
      pbMessage(_INTL("Magma: já temos a amostra. Avisem o pessoal da estação!"))
      pbMessage(_INTL("Aqua: deixem o professor em paz! Sigam a Equipe Magma pelo outro corredor."))
    end
    flags["meteorite_stolen"]=true
    refresh_meteor_falls
    pbMessage(_INTL("Cozmo: levaram meu meteorito. A estação da Rota 112 é o caminho mais rápido até o cume."))
    true
  end

  def self.refresh_meteor_falls
    return unless state&.fetch("meteorite_stolen", false) && qa6_at_map?(191)
    $game_map.events.each_value do |event|
      event.erase if ["HN9_MeteorMagma", "HN9_MeteorAqua"].include?(event.name)
    end
  end

  def self.cozmo_lab
    flags = state
    return false unless flags && qa6_at_map?(56)
    if flags["meteorite_returned"]
      pbMessage(_INTL("Cozmo: a amostra está guardada. Obrigado por trazê-la de volta."))
      return true
    end
    unless flags["meteorite_recovered"]
      pbMessage(_INTL("A equipe do laboratório aguarda o Professor Cozmo. Ele foi estudar Meteor Falls."))
      return false
    end
    if !flags["meteorite_virtual"] && (!$bag || !$bag.remove(:METEORITE_RSE, 1))
      pbMessage(_INTL("Cozmo: traga a amostra retirada da máquina de Mt. Chimney."))
      return false
    end
    flags.delete("meteorite_virtual")
    flags["meteorite_returned"] = true
    pbMessage(_INTL("Cozmo: esta amostra volta aos estudos. Vou guardar os dados fora do alcance das duas equipes."))
    true
  end

  def self.jagged_pass_open?
    flags = state
    flags && flags["maxie_defeated"] && flags["meteorite_recovered"]
  end

  def self.jagged_pass_closed
    pbMessage(_INTL("A trilha está interditada. Recupere o meteorito em Mt. Chimney antes de passar."))
  end

  WINSTRATE_TRAINERS = [
    [:YOUNGSTER, "Ivo"], [:LASS, "Helena"], [:HIKER, "Bento"], [:LASS, "Cora"]
  ].freeze

  def self.winstrate_challenge
    flags = state
    return false unless flags && qa6_at_map?(118) && $player&.party&.any?(&:able?)
    if flags["winstrate_prize"]
      pbMessage(_INTL("Os Winstrate: sua vitória já está registrada no nosso mural."))
      return false
    end
    unless flags["winstrate_won"]
      return false unless pbConfirmMessage(_INTL("Enfrentar quatro treinadores seguidos sem pausa para curar?"))
      WINSTRATE_TRAINERS.each do |type, name|
        setBattleRule("canLose")
        unless TrainerBattle.start(type, name, 118)
          $player.heal_party
          pbMessage(_INTL("Os Winstrate: sua equipe se recuperou. Volte quando quiser tentar a sequência inteira."))
          return false
        end
      end
      flags["winstrate_won"] = true
    end
    unless $bag&.add(:MACHOBRACE, 1)
      pbMessage(_INTL("Os Winstrate: abra espaço na Bolsa e volte para buscar o prêmio."))
      return false
    end
    flags["winstrate_prize"] = true
    pbMessage(_INTL("Os Winstrate: quatro vitórias! Sua equipe ganhou um Macho Brace."))
    true
  end

  def self.route111_rest
    return false unless state && qa6_at_map?(120) && $player
    $player.heal_party
    pbMessage(_INTL("Descanse um pouco. Seus Pokémon estão recuperados."))
    true
  end

  def self.lanette_pc
    return false unless state && qa6_at_map?(128)
    return false unless pbConfirmMessage(_INTL("Lanette: quer usar o sistema de armazenamento de Pokémon?"))
    pbPokeCenterPC
    true
  end

  # Prices use a small, fixed ash unit so a collection circuit fits a visit.
  ASH_RECIPES = [[:BLUEFLUTE, 12], [:YELLOWFLUTE, 16], [:REDFLUTE, 20]].freeze

  def self.route111_desert_open?
    state && heat_badge? && $bag&.has?(:HOENN_GOGGLES)
  end

  def self.route111_desert_tile?(x, y)
    if !@route111_desert_map.equal?($game_map)
      @route111_desert_map = $game_map
      @route111_dunes = {}
    end
    unless @route111_dunes.key?(y)
      # Tag 11 marks the dune edges on the pinned map. Include the floor
      # between the edges so old saves on clear tiles can walk out.
      dunes = (0...$game_map.width).select { |column| $game_map.terrain_tag(column,y).id == :UnderwaterGrass }
      @route111_dunes[y] = dunes.first..dunes.last unless dunes.empty?
      @route111_dunes[y] ||= false
    end
    @route111_dunes[y] && @route111_dunes[y].cover?(x)
  end

  def self.route111_desert_sign
    return false unless state
    if route111_desert_open?
      pbMessage(_INTL("Com os óculos, a trilha do deserto é segura."))
    else
      pbMessage(_INTL("Sem óculos, a areia cobre a trilha. Para Fallarbor, use Fiery Path na Rota 112."))
    end
    true
  end

  def self.lavaridge_goggles
    return false unless state && qa6_at_map?(58)
    unless heat_badge?
      pbMessage(_INTL("Guia: posso emprestar óculos de proteção a quem concluir o desafio do ginásio."))
      return false
    end
    if $bag&.has?(:HOENN_GOGGLES)
      pbMessage(_INTL("Guia: seus Go-Goggles protegem os olhos na Rota 111."))
      return true
    end
    unless $bag&.add(:HOENN_GOGGLES, 1)
      pbMessage(_INTL("Guia: abra espaço na Bolsa para levar os Go-Goggles."))
      return false
    end
    pbMessage(_INTL("Guia: receba os Go-Goggles. Agora pode cruzar o deserto da Rota 111."))
    true
  end

  module Route111DesertMovement
    DELTAS = { 2 => [0, 1], 4 => [-1, 0], 6 => [1, 0], 8 => [0, -1] }.freeze

    def passable?(x, y, direction, *args)
      delta = DELTAS[direction]
      if delta && BlueHoennPilot.state && BlueHoennPilot.qa6_at_map?(117) &&
         !BlueHoennPilot.route111_desert_open? &&
         $game_map.events.values.any? { |event| event.name == "HN9_DesertSign" }
        tx, ty = x + delta[0], y + delta[1]
        if $game_map.valid?(x,y) && $game_map.valid?(tx,ty) &&
           BlueHoennPilot.route111_desert_tile?(tx,ty) && !BlueHoennPilot.route111_desert_tile?(x,y)
          return false
        end
      end
      super
    end
  end

  # A fast animation can reach an interpolation frame before Essentials has
  # sampled the transition's starting frame.
  module BattleAnimationTiming
    def playTiming(frame, background, background_color, foreground, foreground_color,
                   old_background = [], old_foreground = [], user = nil)
      if BlueHoennPilot.state
        [[background, background_color, old_background], [foreground, foreground_color, old_foreground]].each do |graphic, color, values|
          next unless values.empty?
          data = graphic.bitmap ? [graphic.ox, graphic.oy, graphic] : [0, 0, color]
          values.replace([data[0], data[1], data[2].opacity, data[2].color.clone])
        end
      end
      super(frame, background, background_color, foreground, foreground_color,
            old_background, old_foreground, user)
    end
  end

  def self.magma_blocker(event_id)
    flags=state
    return false unless flags && event_id.is_a?(Integer)
    _, maps=metadata
    return false unless $game_map && $game_map.map_id==maps[121] &&
                        $game_self_switches && $game_map.events[event_id]
    unless flags["meteorite_stolen"]
      pbMessage(_INTL("Recruta Magma: o teleférico está interditado. Não entre!"))
      return false
    end
    flags["magma_blockers_cleared"] ||= []
    unless flags["magma_blockers_cleared"].include?(event_id)
      flags["magma_blockers_cleared"] << event_id
    end
    $game_self_switches[[$game_map.map_id,event_id,"A"]]=true
    $game_map.events[event_id].refresh
    flags["cable_car_unlocked"]=true if flags["magma_blockers_cleared"].size>=2
    pbMessage(flags["cable_car_unlocked"] ?
      _INTL("Os dois recrutas Magma recuaram. O teleférico foi liberado!") :
      _INTL("Um recruta recuou, mas o outro ainda bloqueia o teleférico."))
    true
  end

  def self.cable_car
    flags=state
    return false unless flags && defined?(BlueRegionTravel) &&
                        BlueRegionTravel.respond_to?(:move_to)
    unless defined?($game_map) && $game_map &&
           defined?($game_player) && $game_player &&
           defined?($game_temp) && $game_temp && !$game_temp.in_battle &&
           defined?($scene) && $scene
      pbMessage(_INTL("A viagem de teleférico não está disponível neste ambiente."))
      return false
    end
    _, map_ids=metadata
    from=$game_map.map_id
    lower,upper=map_ids[122],map_ids[179]
    unless [lower,upper].include?(from)
      pbMessage(_INTL("A estação do teleférico não pertence a este mapa."))
      return false
    end
    if from==lower && (!flags["meteorite_stolen"] || !flags["cable_car_unlocked"])
      pbMessage(_INTL("O teleférico está bloqueado. Investigue Meteor Falls e afaste os dois recrutas Magma."))
      return false
    end
    target=from==lower ? [upper,8,9,2] : [lower,8,9,2]
    return false unless target[0]
    return false unless pbConfirmMessage(_INTL("Viajar de teleférico para a outra estação?"))
    prev=[from,$game_player.x,$game_player.y,$game_player.direction]
    begin
      pbFadeOutIn { BlueRegionTravel.move_to(target) }
      flags["mt_chimney_visited"]=true if from==lower
      true
    rescue StandardError => error
      begin
        pbFadeOutIn { BlueRegionTravel.move_to(prev) } if $game_map.map_id!=prev[0]
      rescue StandardError
        # Preserve initial error and never mark the journey complete.
      end
      pbMessage(_INTL("O teleférico não conseguiu concluir a travessia: {1}",error.message))
      false
    end
  end

  def self.magma_grunt(index)
    flags=state
    return false unless flags && [1,2].include?(index) &&
                        $player && !$player.party.empty?
    unless flags["meteorite_stolen"]
      pbMessage(_INTL("O cume de Mt. Chimney está tranquilo por enquanto."))
      return false
    end
    key="magma_grunt_#{index}_defeated"
    if flags[key]
      pbMessage(_INTL("Recruta Magma: não vou enfrentá-lo de novo!"))
      return false
    end
    version=index==1 ? 780 : 781
    pbMessage(_INTL("Recruta Magma: não se meta em nossos planos!"))
    setBattleRule("canLose")
    unless TrainerBattle.start(:BLUE_HOENN_MAGMA,"Recruta",version)
      $player.heal_party if $player.respond_to?(:heal_party)
      return false
    end
    flags[key]=true
    pbMessage(_INTL("O recruta Magma foi derrotado."))
    true
  end

  def self.tabitha
    flags=state
    return false unless flags && $player && !$player.party.empty?
    if flags["tabitha_defeated"]
      pbMessage(_INTL("Tabitha: vou me retirar por enquanto..."))
      return false
    end
    unless flags["meteorite_stolen"] &&
           flags["magma_grunt_1_defeated"] &&
           flags["magma_grunt_2_defeated"]
      pbMessage(_INTL("Tabitha: enfrente nossos recrutas antes de se aproximar de Maxie!"))
      return false
    end
    setBattleRule("canLose")
    unless TrainerBattle.start(:BLUE_HOENN_TABITHA,"Tabitha",778)
      $player.heal_party if $player.respond_to?(:heal_party)
      return false
    end
    flags["tabitha_defeated"]=true
    pbMessage(_INTL("Tabitha: você venceu... Mas Maxie não desistirá!"))
    true
  end

  def self.maxie
    flags=state
    return false unless flags && $player && !$player.party.empty?
    if flags["maxie_defeated"]
      pbMessage(_INTL("Maxie: precisamos rever nossos planos."))
      return false
    end
    unless flags["tabitha_defeated"]
      pbMessage(_INTL("Maxie: primeiro enfrente Tabitha."))
      return false
    end
    pbMessage(_INTL("Maxie: a Equipe Magma pretende transformar a terra com este meteorito!"))
    setBattleRule("canLose")
    unless TrainerBattle.start(:BLUE_HOENN_MAXIE,"Maxie",779)
      $player.heal_party if $player.respond_to?(:heal_party)
      return false
    end
    flags["maxie_defeated"]=true
    pbMessage(_INTL("Maxie: você foi forte. Recuaremos de Mt. Chimney!"))
    true
  end

  def self.meteorite_machine
    flags=state
    return false unless flags
    unless flags["maxie_defeated"]
      pbMessage(_INTL("A máquina está ligada à Equipe Magma. Afaste Maxie antes de mexer nela."))
      return false
    end
    if flags["meteorite_recovered"]
      pbMessage(_INTL("O meteorito já foi recuperado."))
      return false
    end
    item=:METEORITE_RSE
    if GameData::Item.exists?(item)
      unless $bag && $bag.add(item,1)
        pbMessage(_INTL("Deixe espaço na Bolsa para retirar o meteorito."))
        return false
      end
    else
      flags["meteorite_virtual"]=true
    end
    flags["meteorite_recovered"]=true
    pbMessage(_INTL("Você recuperou o meteorito roubado do Professor Cozmo!"))
    true
  end

  def self.flannery_tm
    flags=state
    return false unless flags && heat_badge?
    return false if flags["flannery_tm_given"]
    give_move_tm("flannery_tm_given",:OVERHEAT,[:TM50,:TM050,:TM107],
                 "Flannery: receba a TM Overheat!")
  end

  def self.flannery
    flags=state
    return false unless flags && $player && !$player.party.empty?
    return flannery_tm if heat_badge?
    unless dynamo_badge? && flags["maxie_defeated"] &&
           flags["meteorite_recovered"]
      pbMessage(_INTL("Flannery: enfrente a Equipe Magma em Mt. Chimney e recupere o meteorito antes de me desafiar."))
      return false
    end
    pbMessage(_INTL("Flannery: sou a líder de Lavaridge! Mostrarei a força do meu time de Fogo!"))
    setBattleRule("canLose")
    unless TrainerBattle.start(:BLUE_HOENN_FLANNERY,"Flannery",763)
      $player.heal_party if $player.respond_to?(:heal_party)
      return false
    end
    unless BlueRegions.award($PokemonGlobal.blue_regions,"HOENN","HEAT")
      pbMessage(_INTL("Flannery: erro ao registrar a Insígnia do Calor de Hoenn."))
      return false
    end
    flags["flannery_defeated"]=true
    pbMessage(_INTL("Você conquistou a Insígnia do Calor de Hoenn! Strength está autorizado nesta região."))
    flannery_tm
    true
  end

  def self.gym_steam_vent(x,y)
    flags=state
    return false unless flags && defined?($game_map) && $game_map &&
                        defined?($game_player) && $game_player
    _, maps=metadata
    return false unless $game_map.map_id==maps[63] &&
                        GYM_STEAM_COORDINATES.include?([x,y])
    $game_player.moveto(x,y)
    pbMessage(_INTL("Uma corrente de vapor mudou sua posição no ginásio!"))
    true
  end

  def self.lavaridge_steam(x, y, falling)
    return false unless state && qa6_at_map?(63) && $game_player
    if falling && @lavaridge_steam_landing && @lavaridge_steam_landing[1] == [$game_map, x, y]
      return false
    end
    # Both floors of this gym share one native map. A landing on the
    # basement vent remains safe until the player chooses to launch.
    return false unless $game_map.valid?(x, y) &&
                        ($game_player.x < 25) == falling && (x < 25) != falling
    pbSEPlay(falling ? "Player fall" : "Player jump")
    origin = [$game_map, $game_player.x, $game_player.y]
    pbFadeOutIn { $game_player.moveto(x, y) }
    # Essentials can dispatch the old touch event on the first step away.
    @lavaridge_steam_landing = falling ? nil : [[$game_map, x, y], origin]
    true
  end

  def self.clear_lavaridge_steam_landing
    return unless @lavaridge_steam_landing
    return if $game_player && @lavaridge_steam_landing[0] == [$game_map, $game_player.x, $game_player.y]
    @lavaridge_steam_landing = nil
  end

  def self.lavaridge_steam_guide
    return false unless state && qa6_at_map?(63)
    pbMessage(_INTL("Pise nas aberturas para descer. No porão, fique sobre uma saída e pressione o botão de interação para subir. As paredes separam as salas."))
    true
  end

  def self.lavaridge_egg
    flags = state
    return false unless flags && qa6_at_map?(58) && $player
    if flags["lavaridge_wynaut_egg"]
      pbMessage(_INTL("Como está o ovo que levou daqui? Caminhar com ele na equipe ajuda a chocá-lo."))
      return false
    end
    if $player.party_full?
      pbMessage(_INTL("Seu grupo está cheio. Volte com espaço na equipe para levar este ovo."))
      return false
    end
    return false unless pbConfirmMessage(_INTL("Quer cuidar deste ovo?"))
    return false unless pbGenerateEgg(:WYNAUT, _INTL("Fonte de Lavaridge"))
    flags["lavaridge_wynaut_egg"] = true
    pbMessage(_INTL("Você recebeu um ovo!"))
    true
  end

  def self.lavaridge_spring
    return false unless state && qa6_at_map?(58) && $player && !$player.party.empty?
    return false unless pbConfirmMessage(_INTL("Descansar com sua equipe nas fontes termais?"))
    pbFadeOutIn { $player.heal_party }
    pbMessage(_INTL("Sua equipe se recuperou nas fontes."))
    true
  end

  def self.lavaridge_house
    return false unless state && qa6_at_map?(61)
    pbMessage(_INTL("Você pode ensinar Strength assim que tiver o HM. A Insígnia do Calor permite empurrar pedras fora de batalha."))
    true
  end

  def self.lavaridge_herb_shop
    return false unless state && qa6_at_map?(62)
    pbPokemonMart([:ENERGYPOWDER, :ENERGYROOT, :HEALPOWDER, :REVIVALHERB],
                  _INTL("Temos remédios de ervas. O sabor amargo pode afetar a amizade."))
    true
  end

  def self.lavaridge_charcoal
    flags = state
    return false unless flags && qa6_at_map?(62) && $bag
    if flags["lavaridge_charcoal"]
      pbMessage(_INTL("O Charcoal que lhe dei fortalece os golpes de Fogo de quem o carrega."))
      return false
    end
    unless $bag.add(:CHARCOAL, 1)
      pbMessage(_INTL("Abra espaço na Bolsa para levar este Charcoal."))
      return false
    end
    flags["lavaridge_charcoal"] = true
    pbMessage(_INTL("Você recebeu um Charcoal!"))
    true
  end

  def self.glass_workshop
    flags = state
    return false unless flags && qa6_at_map?(124) && $bag && $player
    $player.soot = 0 if $player.soot.nil?
    unless flags["route113_soot_sack"] && $bag.has?(:SOOTSACK)
      unless $bag.has?(:SOOTSACK) || $bag.add(:SOOTSACK, 1)
        pbMessage(_INTL("Artesão: abra espaço na Bolsa para o Soot Sack."))
        return false
      end
      flags["route113_soot_sack"] = true
      pbMessage(_INTL("Artesão: caminhe pela relva da Rota 113 com o Soot Sack. Posso transformar as cinzas em flautas."))
      return true
    end
    amount = $player.soot
    choices = ASH_RECIPES.map { |item, price| _INTL("{1} ({2})", GameData::Item.get(item).name, price) }
    choice = pbMessage(_INTL("Cinzas na bolsa: {1}. Qual flauta quer fabricar?", amount),
                       choices + [_INTL("Sair")], choices.length + 1)
    return false unless (0...ASH_RECIPES.length).cover?(choice)
    item, price = ASH_RECIPES.fetch(choice)
    if amount < price
      pbMessage(_INTL("Artesão: ainda não há cinzas suficientes."))
      return false
    end
    unless $bag.add(item, 1)
      pbMessage(_INTL("Artesão: abra espaço na Bolsa para guardar a flauta."))
      return false
    end
    $player.soot = amount - price
    pbMessage(_INTL("Artesão: sua {1} está pronta.", GameData::Item.get(item).name))
    true
  end

  def self.fossil_house
    flags=state
    return false unless flags && qa6_at_map?(126)
    if flags["fossil_house_dig_given"]
      pbMessage(_INTL("Meu irmão adora escavar. Em algumas cavernas, Dig ajuda a voltar à entrada."))
      return true
    end
    # The donor's TM028 teaches Dig in its own catalog. Blue's TM028 can
    # teach Bulldoze, so resolve by the move and only grant one Blue TM.
    give_move_tm("fossil_house_dig_given",:DIG,[:TM28,:TM055],
                 "Irmão do Fossil Maniac: esta TM ensina Dig. Fique com ela!")
  end

  def self.stage7_future_gate(reason)
    return false unless state
    messages={
      MIRAGE_TOWER:"Mirage Tower será adicionada em uma fase futura.",
      MAGMA_HIDEOUT:"O esconderijo Magma ainda não está disponível.",
      METEOR_DEEP:"Os andares profundos de Meteor Falls ainda não estão preparados.",
      METEOR_ROUTE115:"A saída para Rota 115 ainda está bloqueada neste piloto.",
      FOSSIL_TUNNEL:"O Fossil Maniac ainda está escavando esse túnel."
    }
    return false unless messages.key?(reason)
    pbMessage(_INTL(messages.fetch(reason)))
    false
  end



  # Stage 08 — Norman / HM Surf / Weather Institute / Winona / Lilycove.
  # No event touches the native Blue badges or switches in other regions.
  STAGE8_SIGNS = {
    VERDANTURF: "Verdanturf: uma cidade tranquila próxima a Mauville.",
    FORTREE_GYM: "Ginásio de Fortree: Winona, especialista no tipo Voador.",
    FORTREE: "Fortree: casas construídas nas árvores.",
    LILYCOVE: "Lilycove: uma cidade costeira com lojas e museu.",
    LILYCOVE_STORE: "Department Store de Lilycove: várias seções.",
    WEATHER_INSTITUTE: "Instituto Meteorológico: a Equipe Aqua tomou conta da pesquisa!",
    SAFARI: "Safari Zone: recepção ao norte da trilha."
  }.freeze

  NORMAN_GYM_TARGETS = [
    [9,8],[54,24],[46,8],[46,36],[52,8],[9,20],[43,20],
    [35,40],[29,36],[35,4],[26,24],[52,36],[46,40],[26,20],
    [54,20],[37,24],[29,8],[35,36],[46,4],[3,8],[43,24],
    [35,8],[3,20],[37,20]
  ].freeze

  def self.sign_stage8(key)
    return false unless state && STAGE8_SIGNS.key?(key)
    pbMessage(_INTL(STAGE8_SIGNS.fetch(key)))
    true
  end

  def self.balance_badge?
    return false unless state && defined?(BlueRegions)
    BlueRegions.local_achievements($PokemonGlobal.blue_regions,"HOENN").include?("BALANCE")
  end

  def self.feather_badge?
    return false unless state && defined?(BlueRegions)
    BlueRegions.local_achievements($PokemonGlobal.blue_regions,"HOENN").include?("FEATHER")
  end

  def self.norman_gym_warp(x,y)
    flags=state
    return false unless flags && NORMAN_GYM_TARGETS.include?([x,y])
    _,map_ids=metadata
    return false unless defined?($game_map) && $game_map &&
                        $game_map.map_id==map_ids[20] &&
                        defined?($game_player) && $game_player
    $game_player.moveto(x,y)
    true
  end

  NORMAN_ROOM_TRAINERS = {
    "Randall" => :YOUNGSTER, "Mary" => :LASS, "Parker" => :YOUNGSTER,
    "Alexia" => :LASS, "George" => :YOUNGSTER, "Jody" => :LASS, "Berke" => :YOUNGSTER
  }.freeze
  NORMAN_FORWARD_DOORS = {
    [3, 19] => nil, [9, 19] => nil,
    [29, 35] => "Randall", [35, 35] => "Randall",
    [46, 35] => "Mary", [52, 35] => "Mary",
    [26, 19] => "Parker", [37, 19] => "Alexia", [43, 19] => "Alexia",
    [54, 19] => "George", [35, 3] => "Jody", [46, 3] => "Berke"
  }.freeze

  def self.norman_room_won?(name)
    kind = NORMAN_ROOM_TRAINERS.fetch(name)
    state["trainer_20_#{kind}_#{name}"]
  end

  def self.norman_room_door(x, y, target_x, target_y)
    return false unless state && qa6_at_map?(20)
    door = [x, y]
    if NORMAN_FORWARD_DOORS.key?(door) && !balance_badge?
      unless norman_challenge_unlocked?
        pbMessage(_INTL("As salas de desafio exigem as quatro primeiras insígnias de Hoenn."))
        return false
      end
      trainer = NORMAN_FORWARD_DOORS[door]
      if trainer && !norman_room_won?(trainer)
        pbMessage(_INTL("Vença o desafio desta sala para abrir a próxima porta."))
        return false
      end
    end
    norman_gym_warp(target_x, target_y)
  end

  def self.norman_room_battle(name)
    return false unless state && qa6_at_map?(20) && NORMAN_ROOM_TRAINERS.key?(name)
    return false unless norman_challenge_unlocked?
    return false unless $player && $player.party.any?(&:able?)
    kind = NORMAN_ROOM_TRAINERS.fetch(name)
    return battle_stage3(kind, name, 20) if norman_room_won?(name)
    setBattleRule("canLose")
    won = battle_stage3(kind, name, 20)
    $player.heal_party unless won
    won
  end

  def self.norman_tm
    flags=state
    return false unless flags && balance_badge?
    return false if flags["norman_tm_given"]
    give_move_tm("norman_tm_given",:FACADE,[:TM42,:TM103],
                 "Norman: receba a TM Facade!")
  end

  def self.norman
    flags=state
    return false unless flags && $player && !$player.party.empty?
    return norman_tm if balance_badge?
    unless norman_challenge_unlocked?
      pbMessage(_INTL("Norman: enfrente-me depois das quatro primeiras insígnias de Hoenn!"))
      return false
    end
    unless norman_room_won?("Jody") || norman_room_won?("Berke")
      pbMessage(_INTL("Norman: conclua o desafio da última sala antes de me enfrentar."))
      return false
    end
    pbMessage(_INTL("Norman: mostre a força que desenvolveu durante sua jornada!"))
    setBattleRule("canLose")
    unless TrainerBattle.start(:BLUE_HOENN_NORMAN,"Norman",820)
      $player.heal_party if $player.respond_to?(:heal_party)
      return false
    end
    unless BlueRegions.award($PokemonGlobal.blue_regions,"HOENN","BALANCE")
      pbMessage(_INTL("Norman: não foi possível registrar a Insígnia do Equilíbrio."))
      return false
    end
    flags["norman_defeated"]=true
    pbMessage(_INTL("Você recebeu a Insígnia do Equilíbrio de Hoenn! Visite a família de Wally para receber Surf."))
    norman_tm
    true
  end

  def self.surf_from_wally_family
    flags=state
    return false unless flags && balance_badge? && !flags["hm_surf_received"]
    items = surf_hm_items
    item = items.find { |id| $bag&.has?(id) } || items.first
    unless item
      pbMessage(_INTL("Família de Wally: o HM Surf não está cadastrado com o movimento correto neste Blue."))
      return false
    end
    unless $bag && ($bag.has?(item) || $bag.add(item, 1))
      pbMessage(_INTL("Família de Wally: libere espaço na Bolsa para receber Surf."))
      return false
    end
    flags["hm_surf_received"]=true
    flags["hm_surf_item"] = item.to_s
    pbMessage(_INTL("Você recebeu HM Surf! A Insígnia do Equilíbrio permite usá-lo em Hoenn."))
    true
  end

  def self.surf_hm_items
    HOENN_FIELD_ITEMS.fetch(:SURF).select do |id|
      GameData::Item.exists?(id) && GameData::Item.get(id).move == :SURF
    end
  end

  def self.surf_pokemon(selected = nil)
    $player&.party&.find do |pokemon|
      (!selected || pokemon.equal?(selected)) && pokemon.able? && pokemon.hasMove?(:SURF)
    end
  end

  def self.surf_field_result(selected = nil)
    flags = state
    return :unavailable unless flags
    return :badge unless balance_badge?
    return :hm unless flags["hm_surf_received"] && $bag
    receipt = flags["hm_surf_item"]
    return :hm unless surf_hm_items.any? { |id| (!receipt || id.to_s == receipt) && $bag.has?(id) }
    return :pokemon unless surf_pokemon(selected)
    :allowed
  end

  def self.good_rod_fisherman
    flags=state
    return false unless flags
    if flags["good_rod_received"]
      pbMessage(_INTL("Pescador: continue praticando com sua Good Rod!"))
      return false
    end
    unless GameData::Item.exists?(:GOODROD) && $bag && $bag.add(:GOODROD,1)
      pbMessage(_INTL("Pescador: a Good Rod precisa estar registrada e caber na Bolsa."))
      return false
    end
    flags["good_rod_received"]=true
    pbMessage(_INTL("Você recebeu a Good Rod!"))
    true
  end

  DAYCARE_SOURCE_MAP = 133
  DAYCARE_COMPATIBILITY = [
    ["They are not compatible.", "Os dois Pokémon não são compatíveis."],
    ["They do not get along well.", "Os dois Pokémon não se dão muito bem."],
    ["They get along.", "Os dois Pokémon se dão bem."],
    ["They get along very well.", "Os dois Pokémon se dão muito bem."]
  ].freeze

  def self.daycare_active?
    return false unless defined?(BlueHoennDayCareMetadata) &&
                        $PokemonGlobal.is_a?(BlueHoennDayCareMetadata) && $player && $game_map
    region = $PokemonGlobal.blue_regions
    return false unless region.is_a?(Hash) && region["current"] == "HOENN"
    destination = metadata[1][DAYCARE_SOURCE_MAP]
    destination && $game_map.map_id == destination
  end

  def self.daycare_deposit(index)
    return false unless daycare_active? && index.is_a?(Integer)
    party = $player.party
    return false unless index >= 0 && index < party.length
    care = $PokemonGlobal.day_care
    return false if care.count >= care.slots.length
    pokemon = party[index]
    return false if pokemon.egg? || pokemon.cannot_store
    return false unless party.each_with_index.any? { |p, i| i != index && !p.egg? && !p.fainted? }
    DayCare.deposit(index)
    true
  end

  def self.daycare_withdraw(index)
    return false unless daycare_active? && index.is_a?(Integer) && index >= 0
    care = $PokemonGlobal.day_care
    slot = care.slots[index]
    return false unless slot && slot.filled? && !$player.party_full? && !care.egg_generated
    cost = slot.cost
    return false unless cost.is_a?(Integer) && cost >= 0 && $player.money >= cost
    DayCare.withdraw(index)
    $player.money -= cost
    true
  end

  # Hidden Power can call the Gen 9 egg constructor with only one argument.
  # Keep its native inheritance and pass the parent that the engine selected.
  module DayCareEggCompatibility
    def generate(mother, father)
      return super unless BlueHoennPilot.daycare_active?
      begin
        super
      ensure
        @blue_hoenn_egg_parent = nil
      end
    end

    def determine_egg_species(parent_species, mother, father)
      if BlueHoennPilot.daycare_active?
        @blue_hoenn_egg_parent = mother.species == parent_species ? mother : father
      end
      super
    end

    def generate_basic_egg(species, *parents)
      if parents.empty? && @blue_hoenn_egg_parent && BlueHoennPilot.daycare_active?
        return super(species, @blue_hoenn_egg_parent)
      end
      super
    end
  end

  def self.daycare_collect_egg
    return false unless daycare_active? && !$player.party_full?
    care = $PokemonGlobal.day_care
    return false unless care.count == 2 && care.egg_generated
    DayCare.collect_egg
    true
  end

  def self.daycare_deposit_menu(care)
    if care.count >= care.slots.length
      pbMessage(localized("Both spots are occupied.", "As duas vagas da creche estão ocupadas."))
      return false
    end
    labels = $player.party.map { |p| localized("{1} Lv.{2}", "{1} Nv.{2}", p.name, p.level) }
    choice = pbMessage(localized("Which Pokémon should stay here?", "Qual Pokémon vai ficar aqui?"),
                       labels + [localized("Cancel", "Cancelar")], labels.length + 1)
    return false unless choice.is_a?(Integer) && choice >= 0 && choice < labels.length
    if daycare_deposit(choice)
      pbMessage(localized("I'll take care of your Pokémon.", "Vou cuidar bem do seu Pokémon."))
      return true
    end
    pbMessage(localized("Leave at least one Pokémon able to battle. Eggs cannot stay here.",
                        "Mantenha um Pokémon capaz de batalhar na equipe. A creche não recebe ovos."))
    false
  end

  def self.daycare_withdraw_menu(care)
    if care.egg_generated
      pbMessage(localized("Please collect your egg first.", "Receba seu ovo antes de retirar um Pokémon."))
      return false
    end
    slots = care.slots.each_index.select { |index| care.slots[index].filled? }
    if slots.empty?
      pbMessage(localized("No Pokémon are here yet.", "Você ainda não deixou Pokémon na creche."))
      return false
    end
    labels = slots.map { |index| care.slots[index].pokemon.name }
    choice = pbMessage(localized("Which Pokémon should go with you?", "Qual Pokémon você quer retirar?"),
                       labels + [localized("Cancel", "Cancelar")], labels.length + 1)
    return false unless choice.is_a?(Integer) && choice >= 0 && choice < slots.length
    index = slots[choice]
    slot = care.slots[index]
    return false unless pbConfirmMessage(localized(
      "{1} gained {2} level(s). Pick it up for $ {3}?",
      "{1} ganhou {2} nível(is). Quer retirá-lo por $ {3}?",
      slot.pokemon.name, slot.level_gain, slot.cost))
    if daycare_withdraw(index)
      pbMessage(localized("Take good care of your Pokémon.", "Cuide bem do seu Pokémon."))
      return true
    end
    pbMessage(localized("You need room in your party and enough money.",
                        "Você precisa de espaço na equipe e dinheiro suficiente."))
    false
  end

  def self.daycare_info
    return false unless daycare_active?
    care = $PokemonGlobal.day_care
    commands = [
      localized("Leave a Pokémon", "Depositar Pokémon"),
      localized("Pick up a Pokémon", "Retirar Pokémon"),
      localized("Check compatibility", "Ver compatibilidade"),
      localized("Collect the egg", "Receber ovo"),
      localized("Leave", "Voltar")
    ]
    case pbMessage(localized("How can I help?", "Como posso ajudar?"), commands, commands.length)
    when 0
      daycare_deposit_menu(care)
    when 1
      daycare_withdraw_menu(care)
    when 2
      messages = care.count == 2 ? DAYCARE_COMPATIBILITY.fetch(care.get_compatibility) :
        ["Leave two Pokémon to check compatibility.", "Deixe dois Pokémon para conferir a compatibilidade."]
      pbMessage(localized(*messages))
      true
    when 3
      if daycare_collect_egg
        pbMessage(localized("You received the egg.", "Você recebeu o ovo."))
        return true
      end
      if care.egg_generated
        pbMessage(localized("Make room in your party to collect the egg.",
                            "Abra espaço na equipe para receber o ovo."))
      else
        pbMessage(localized("There is no egg waiting for you.", "Ainda não há um ovo para receber."))
      end
      false
    else
      false
    end
  end

  def self.weather_aqua(version)
    flags=state
    return false unless flags && [851,852,853,854].include?(version) &&
                        $player && !$player.party.empty?
    unless balance_badge? && flags["hm_surf_received"]
      pbMessage(_INTL("Recruta Aqua: primeiro vença Norman e obtenha Surf para alcançar a Rota 119."))
      return false
    end
    key="weather_aqua_#{version}_defeated"
    if flags[key]
      pbMessage(_INTL("Recruta Aqua: já fui derrotado, vou recuar!"))
      return false
    end
    setBattleRule("canLose")
    unless TrainerBattle.start(:BLUE_HOENN_AQUA,"Recruta",version)
      $player.heal_party if $player.respond_to?(:heal_party)
      return false
    end
    flags[key]=true
    pbMessage(_INTL("O recruta Aqua foi derrotado."))
    true
  end

  def self.weather_shelly
    flags=state
    return false unless flags && $player && !$player.party.empty?
    if flags["weather_shelly_defeated"]
      pbMessage(_INTL("Shelly: vamos retirar a Equipe Aqua do instituto!"))
      return false
    end
    unless [851,852,853,854].all?{|version|flags["weather_aqua_#{version}_defeated"]}
      pbMessage(_INTL("Shelly: antes de me enfrentar, passe pelos recrutas da Equipe Aqua."))
      return false
    end
    pbMessage(_INTL("Shelly: os dados deste instituto pertencem à Equipe Aqua!"))
    setBattleRule("canLose")
    unless TrainerBattle.start(:BLUE_HOENN_SHELLY,"Shelly",837)
      $player.heal_party if $player.respond_to?(:heal_party)
      return false
    end
    flags["weather_shelly_defeated"]=true
    pbMessage(_INTL("Shelly: a Equipe Aqua vai recuar do Instituto Meteorológico!"))
    true
  end

  def self.h11_event_switch(event, value)
    key = [$game_map.map_id, event.id, "A"]
    return if !!$game_self_switches[key] == value
    $game_self_switches[key] = value
    event.refresh
  end

  def self.refresh_h11_events
    flags = state
    return unless flags && $game_map && $game_self_switches
    source = metadata.last.key($game_map.map_id)
    return unless [64, 135, 137, 138, 196].include?(source)
    $game_map.events.each_value do |event|
      case source
      when 137
        case event.name
        when /\AHN8_AquaInstitute_(85[1-4])\z/
          h11_event_switch(event, !!flags["weather_aqua_#{$1}_defeated"])
        when "HN8_Boss_Shelly"
          h11_event_switch(event, !!flags["weather_shelly_defeated"])
        end
      when 135
        if event.name.start_with?("HN11_WeatherGuard_")
          h11_event_switch(event, !!flags["weather_shelly_defeated"])
        end
      when 64, 138
        if event.name =~ /\AHN8_Kecleon_(FORTREE|ROUTE120)\z/
          h11_event_switch(event, !!flags["kecleon_#{$1}_cleared"])
        end
      when 196
        h11_event_switch(event, !!flags["scorched_sunny_day"]) if event.name == "HN11_SunnyDay"
      end
    end
  end

  def self.weather_aqua_event(version, event_id)
    return false unless qa6_at_map?(137) && $game_map.events[event_id]
    return false unless weather_aqua(version)
    refresh_h11_events
    true
  end

  def self.weather_shelly_event(event_id)
    return false unless qa6_at_map?(137) && $game_map.events[event_id]
    return false unless weather_shelly
    refresh_h11_events
    true
  end

  def self.weather_bridge_guard
    return false unless state && qa6_at_map?(135)
    pbMessage(_INTL("Recruta Aqua: estamos trabalhando no instituto. A ponte está fechada!"))
    false
  end

  def self.weather_rest
    return false unless state && qa6_at_map?(137) && $player &&
                        pbConfirmMessage(_INTL("Quer descansar e recuperar sua equipe?"))
    heal
    true
  end

  def self.h11_bridge(height)
    return unless state && [64, 135, 138].any? { |id| qa6_at_map?(id) }
    return if $PokemonGlobal.surfing || $PokemonGlobal.bridge == height
    height.zero? ? pbBridgeOff : pbBridgeOn(height)
  end

  def self.slab_sunny_day(event_id)
    return false unless state && qa6_at_map?(196)
    event = $game_map.events[event_id]
    return false unless event && event.name == "HN11_SunnyDay"
    return false unless give_move_tm("scorched_sunny_day", :SUNNYDAY, [:TM11, :TM049],
                                     "Você encontrou a TM de Sunny Day na Scorched Slab!")
    h11_event_switch(event, true)
    true
  end

  def self.weather_castform
    flags=state
    return false unless flags
    unless flags["weather_shelly_defeated"]
      pbMessage(_INTL("Pesquisador: a Equipe Aqua ainda está ocupando o instituto!"))
      return false
    end
    if flags["weather_castform_received"]
      pbMessage(_INTL("Pesquisador: cuide bem de Castform!"))
      return false
    end
    unless GameData::Species.exists?(:CASTFORM) && defined?(pbAddPokemon)
      pbMessage(_INTL("Pesquisador: Castform não pode ser entregue nesta instalação."))
      return false
    end
    unless pbAddPokemon(:CASTFORM,25)
      pbMessage(_INTL("Pesquisador: libere espaço para receber Castform."))
      return false
    end
    flags["weather_castform_received"]=true
    pbMessage(_INTL("Você recebeu Castform como agradecimento!"))
    true
  end

  RIVAL_STAGE8_119_VERSIONS={TREECKO:819,TORCHIC:820,MUDKIP:821}.freeze
  RIVAL_STAGE8_LILYCOVE_VERSIONS={TREECKO:822,TORCHIC:823,MUDKIP:824}.freeze

  def self.rival_119_fly
    flags=state
    return false unless flags && flags["rival_119_done"] && !flags["hm_fly_received"]
    items = h11_fly_items
    item = items.find { |id| $bag&.has?(id) } || items.first
    unless item && $bag && ($bag.has?(item) || $bag.add(item, 1))
      pbMessage(_INTL("Rival: o HM Fly precisa estar cadastrado e caber na Bolsa."))
      return false
    end
    flags["hm_fly_received"]=true
    flags["hm_fly_item"] = item.to_s
    pbMessage(_INTL("Você recebeu HM Fly! A Insígnia da Pena permitirá usá-lo."))
    true
  end

  def self.h11_fly_items
    [:HM02, :HMFLY].select { |id| GameData::Item.exists?(id) && GameData::Item.get(id).move == :FLY }
  end

  def self.h11_fly_field_result(selected = nil)
    flags = state
    return :unavailable unless flags
    return :badge unless feather_badge?
    return :hm unless flags["hm_fly_received"] && $bag
    receipt = flags["hm_fly_item"]
    return :hm unless h11_fly_items.any? { |id| (!receipt || id.to_s == receipt) && $bag.has?(id) }
    return :pokemon unless $player&.party&.any? { |pokemon|
      (!selected || pokemon.equal?(selected)) && pokemon.able? && pokemon.hasMove?(:FLY)
    }
    :allowed
  end

  # Outdoor destinations use the same standing tiles as the Center exits.
  H11_FLY_LANDINGS = {
    12 => [6,17], 16 => [20,17], 21 => [16,39], 28 => [2,11],
    32 => [19,20], 41 => [22,6], 48 => [16,4], 53 => [14,8],
    58 => [9,7], 64 => [5,7], 69 => [24,15]
  }.freeze

  def self.h11_fly_destinations
    return [] unless state && $PokemonGlobal.visitedMaps
    map_ids = metadata.last
    H11_FLY_LANDINGS.filter_map do |key, landing|
      id = map_ids[key]
      [id, *landing] if id && $PokemonGlobal.visitedMaps[id] && id != $game_map.map_id
    end
  end

  def self.h11_fly_menu
    return nil unless h11_fly_field_result == :allowed
    destinations = h11_fly_destinations
    if destinations.empty?
      pbMessage(_INTL("Visite outra cidade de Hoenn para usar Fly."))
      return nil
    end
    names = destinations.map { |id, _x, _y| pbGetMapNameFromId(id) }
    choice = pbMessage(_INTL("Para qual cidade de Hoenn quer voar?"), names + [_INTL("Cancelar")], names.length + 1)
    return destinations[choice] if choice && choice >= 0 && choice < destinations.length
    nil
  end

  def self.rival_119
    flags=state
    return false unless flags && starter && $player && !$player.party.empty?
    unless flags["weather_shelly_defeated"]
      pbMessage(_INTL("Seu rival está treinando ao norte. Antes liberte o Weather Institute."))
      return false
    end
    return rival_119_fly if flags["rival_119_done"]
    name=rival_name
    pbMessage(_INTL("{1}: quero testar o quanto seus Pokémon melhoraram!",name))
    setBattleRule("canLose")
    unless TrainerBattle.start(:RIVAL1,name,RIVAL_STAGE8_119_VERSIONS.fetch(starter))
      $player.heal_party if $player.respond_to?(:heal_party)
      return false
    end
    flags["rival_119_done"]=true
    pbMessage(_INTL("{1}: foi uma batalha incrível! Você está chegando a Fortree!",name))
    rival_119_fly
    true
  end

  def self.steven_scope
    flags=state
    return false unless flags
    unless flags["rival_119_done"]
      pbMessage(_INTL("Steven: ainda não chegou o momento da pesquisa com Kecleon. Explore a Rota 119!"))
      return false
    end
    if flags["devon_scope_received"]
      pbMessage(_INTL("Steven: use o Devon Scope para revelar os Kecleon invisíveis."))
      return true
    end
    unless GameData::Item.exists?(:DEVONSCOPE) && $bag && ($bag.has?(:DEVONSCOPE) || $bag.add(:DEVONSCOPE, 1))
      pbMessage(_INTL("Steven: o Devon Scope ainda não está disponível ou sua Bolsa está cheia."))
      return false
    end
    flags["devon_scope_received"]=true
    pbMessage(_INTL("Steven: receba o Devon Scope! Ele revela Pokémon Kecleon escondidos."))
    true
  end

  def self.kecleon_scope(event_id,location)
    flags=state
    return false unless flags && [:FORTREE,:ROUTE120].include?(location) &&
                        event_id.is_a?(Integer) && $game_map &&
                        $game_self_switches && $game_map.events[event_id]
    _,map_ids=metadata
    expected=location==:FORTREE ? map_ids[64] : map_ids[138]
    return false unless expected && $game_map.map_id==expected
    key="kecleon_#{location}_cleared"
    unless flags[key] || (flags["devon_scope_received"] && $bag&.has?(:DEVONSCOPE))
      pbMessage(_INTL("Uma presença invisível bloqueia sua passagem! Procure Steven e o Devon Scope."))
      return false
    end
    unless flags[key]
      Pokemon.play_cry(:KECLEON) if defined?(Pokemon) && Pokemon.respond_to?(:play_cry)
      pbMessage(_INTL("O Devon Scope revelou Kecleon! Ele fugiu e liberou a passagem."))
      flags[key]=true
    end
    $game_self_switches[[$game_map.map_id,event_id,"A"]]=true
    $game_map.events[event_id].refresh
    true
  end

  def self.fortree_gym_entry?
    flags = state
    return false unless flags && qa6_at_map?(64)
    return true if feather_badge? || (balance_badge? && flags["rival_119_done"] && flags["kecleon_FORTREE_cleared"])
    pbMessage(_INTL("Uma presença invisível impede a entrada. Procure Steven na Rota 120."))
    false
  end

  def self.fortree_gate_events(row)
    return [] unless [8, 14, 19].include?(row)
    $game_map.events.values.select { |event| event.name.start_with?("HN11_WinonaGate_#{row}_") }
  end

  def self.fortree_gate(row, column)
    return false unless state && qa6_at_map?(68) && [16, 18].include?(column)
    barriers = fortree_gate_events(row)
    return false unless barriers.length == 2 && barriers.none? { |event|
      event.x == $game_player.x && event.y == $game_player.y
    }
    barriers.each { |event| h11_event_switch(event, event.x == column) }
    pbPlayDecisionSE
    true
  end

  def self.winona_tm
    flags=state
    return false unless flags && feather_badge?
    return false if flags["winona_tm_given"]
    give_move_tm("winona_tm_given",:AERIALACE,[:TM40,:TM099,:TM101],
                 "Winona: receba a TM Aerial Ace!")
  end

  def self.winona
    flags=state
    return false unless flags && $player && !$player.party.empty?
    return winona_tm if feather_badge?
    unless balance_badge? && flags["rival_119_done"] &&
           flags["devon_scope_received"] && flags["kecleon_FORTREE_cleared"]
      pbMessage(_INTL("Winona: conclua a missão do Weather Institute e use o Devon Scope antes do desafio."))
      return false
    end
    if qa6_at_map?(68) && [8, 14, 19].any? { |row|
      barriers = fortree_gate_events(row)
      !barriers.empty? && barriers.none? { |event| $game_self_switches[[$game_map.map_id, event.id, "A"]] }
    }
      pbMessage(_INTL("Winona: gire as três comportas do ginásio para completar o desafio."))
      return false
    end
    pbMessage(_INTL("Winona: vamos descobrir até onde seus Pokémon conseguem voar!"))
    setBattleRule("canLose")
    unless TrainerBattle.start(:BLUE_HOENN_WINONA,"Winona",868)
      $player.heal_party if $player.respond_to?(:heal_party)
      return false
    end
    unless BlueRegions.award($PokemonGlobal.blue_regions,"HOENN","FEATHER")
      pbMessage(_INTL("Winona: não foi possível registrar a Insígnia da Pena."))
      return false
    end
    flags["winona_defeated"]=true
    pbMessage(_INTL("Você conquistou a Insígnia da Pena de Hoenn! Fly está liberado nesta região."))
    winona_tm
    true
  end

  def self.rival_lilycove
    flags=state
    return false unless flags && starter && $player && !$player.party.empty?
    unless feather_badge?
      pbMessage(_INTL("Seu rival: enfrente Winona em Fortree antes de continuar por Lilycove."))
      return false
    end
    if flags["rival_lilycove_done"]
      pbMessage(_INTL("Seu rival: nos encontraremos novamente mais adiante!"))
      return false
    end
    name=rival_name
    pbMessage(_INTL("{1}: uma última batalha antes de explorar Lilycove!",name))
    setBattleRule("canLose")
    unless TrainerBattle.start(:RIVAL1,name,RIVAL_STAGE8_LILYCOVE_VERSIONS.fetch(starter))
      $player.heal_party if $player.respond_to?(:heal_party)
      return false
    end
    flags["rival_lilycove_done"]=true
    pbMessage(_INTL("{1}: você venceu de novo! Vamos continuar nossa jornada!",name))
    refresh_lilycove_rival
    true
  end

  def self.refresh_lilycove_rival
    return unless state && qa6_at_map?(69) && $game_self_switches
    rival = $game_map.events.values.find { |event| event.name == "HN8_rival_lilycove" }
    h11_event_switch(rival, !!state["rival_lilycove_done"]) if rival
  end

  LILYCOVE_SHOPS = {
    SUPPLIES: [[:POKEBALL, :GREATBALL, :ULTRABALL, :SUPERPOTION, :HYPERPOTION, :FULLHEAL, :REVIVE, :MAXREPEL],
               "Segundo andar. Temos Poké Bolas e suprimentos de viagem."],
    BATTLE: [[:XATTACK, :XDEFENSE, :XSPATK, :XSPDEF, :XSPEED, :DIREHIT, :GUARDSPEC],
             "Terceiro andar. Estes itens podem ser usados durante as batalhas."],
    MACHINES: [[:TM16, :TM17, :TM20, :TM33], "Quarto andar. Escolha uma máquina de movimentos."],
    TRAINING: [[:HPUP, :PROTEIN, :IRON, :CALCIUM, :ZINC, :CARBOS],
               "Quinto andar. Suplementos para o treinamento da sua equipe."],
    DRINKS: [[:FRESHWATER, :SODAPOP, :LEMONADE], "Terraço. Que tal uma bebida antes de pegar a estrada?"]
  }.freeze

  def self.lilycove_directory
    return false unless state && qa6_at_map?(72)
    pbMessage(_INTL("Suba pelas escadas à direita. 2º: suprimentos. 3º: batalha. 4º: movimentos. 5º: treinamento. Terraço: bebidas."))
    true
  end

  def self.lilycove_shop(department)
    return false unless state && qa6_at_map?(72)
    items, greeting = LILYCOVE_SHOPS.fetch(department)
    stock = items.select { |item| GameData::Item.exists?(item) }
    return false if stock.empty?
    pbPokemonMart(stock, _INTL(greeting))
    true
  end

  LILYCOVE_MOTEL_FEE = 200

  def self.lilycove_motel
    return false unless state && qa6_at_map?(73) && $player && !$player.party.empty?
    return false unless pbConfirmMessage(_INTL("Descansar no motel por ${1}?", LILYCOVE_MOTEL_FEE))
    if $player.money < LILYCOVE_MOTEL_FEE
      pbMessage(_INTL("Recepção: você precisa de ${1} para ficar no motel.", LILYCOVE_MOTEL_FEE))
      return false
    end
    $player.heal_party
    $player.money -= LILYCOVE_MOTEL_FEE
    pbMEPlay("Pkmn healing")
    pbMessage(_INTL("Sua equipe descansou. Os quartos ficam no andar de cima."))
    true
  end

  LILYCOVE_DISPLAYS = {
    GUEST_WING: [73, "Ala de hóspedes. A recepção e a saída ficam no andar de baixo."],
    CURATOR: [74, "A exposição no piso superior reúne obras sobre as rotas marítimas de Hoenn. A escada fica no fundo do salão."],
    EXHIBIT: [74, "Barcos ao amanhecer. A pintura mostra a maré baixa deixando à vista o caminho de pedra para Mt. Pyre."],
    PYRE_PIER: [139, "Rota 122. Use Surf na ponta do cais ao sul. Contorne a ilha e desembarque na margem sul de Mt. Pyre."]
  }.freeze

  def self.lilycove_display(exhibit)
    source, text = LILYCOVE_DISPLAYS.fetch(exhibit)
    return false unless state && qa6_at_map?(source)
    pbMessage(_INTL(text))
    true
  end

  def self.lilycove_harbor
    flags = state
    return false unless flags && qa6_at_map?(70)
    choices = [_INTL("Embarques"), _INTL("Capitão Stern"), _INTL("Sair")]
    case pbMessage(_INTL("Porto de Lilycove. O que deseja consultar?"), choices, -1)
    when 0
      pbMessage(_INTL("Os embarques de passageiros estão suspensos. A Rota 122 continua acessível com Surf pelo cais da Rota 121."))
    when 1
      if flags["submarine_escaped"]
        pbMessage(_INTL("A equipe está monitorando embarcações na rota para Mossdeep."))
      elsif flags["slateport_submarine_stolen"]
        pbMessage(_INTL("Stern avisou sobre o roubo do submarino. A Equipe Aqua foi vista no extremo leste de Lilycove."))
      elsif flags["groudon_awakened"]
        pbMessage(_INTL("Stern foi chamado ao Museu Oceânico de Slateport. Procure-o lá."))
      else
        pbMessage(_INTL("O Capitão Stern supervisiona embarcações de pesquisa em Slateport."))
      end
    else
      return false
    end
    true
  end

  def self.lilycove_contest
    return false unless state && qa6_at_map?(75)
    choices = [_INTL("Categorias"), _INTL("Salas"), _INTL("Sair")]
    case pbMessage(_INTL("Recepção do Contest Hall. As inscrições estão fechadas."), choices, -1)
    when 0
      pbMessage(_INTL("As apresentações são divididas em cinco categorias: Estilo, Beleza, Fofura, Esperteza e Vigor."))
    when 1
      pbMessage(_INTL("As duas portas no fundo do saguão levam às salas de preparação."))
    else
      return false
    end
    true
  end

  def self.harbor_stage8
    return false unless state
    pbMessage(_INTL("Porto de Lilycove: as viagens marítimas e a Equipe Aqua serão integradas na próxima fase."))
    true
  end

  def self.contest_stage8
    return false unless state
    pbMessage(_INTL("Contest Hall de Lilycove: o concurso completo será integrado depois."))
    true
  end

  def self.stage8_future_gate(key)
    return false unless state
    messages={
      AQUA_HIDEOUT:"O esconderijo Aqua será aberto na próxima etapa.",
      SAFARI_ZONE:"A Safari Zone ainda não foi integrada neste piloto.",
      SCORCHED_SLAB:"Scorched Slab ainda não possui eventos validados.",
      MT_PYRE_PIER:"A travessia para Mt. Pyre pertence à próxima etapa."
    }
    return false unless messages.key?(key)
    pbMessage(_INTL(messages.fetch(key)))
    false
  end

  def self.safari_reception
    return false unless state && qa6_at_map?(140)
    pbMessage(_INTL("Recepção da Safari Zone. As expedições estão suspensas. Para voltar à Rota 121, use a porta ao sul."))
    true
  end



  # Stage 09: isolated, regional-only event progression. This does NOT
  # register a playable certificate for Game.exe or Android.
  STAGE9_SIGNS = {
    MOSSDEEP_GYM:"Ginásio de Mossdeep: Tate e Liza desafiam você em dupla!",
    SPACE_CENTER:"Centro Espacial de Mossdeep: pesquisas e lançamento de foguetes.",
    MOSSDEEP:"Mossdeep: uma cidade de aventuras marinhas e espaciais."
  }.freeze
  STAGE9_GRUNT_PYRE=[920,921,922,923].freeze
  STAGE9_GRUNT_MAGMA=[940,941,942,943,944,945,946].freeze
  STAGE9_GRUNT_AQUA = {950 => 216, 951 => 216, 952 => 216, 953 => 217, 954 => 217}.freeze
  AQUA_HIDEOUT_FLOORS = (215..217).freeze
  MOSSDEEP_COAST_SOURCES = [69, 144, 146, 148].freeze
  STAGE9_GRUNT_SPACE=[991,994].freeze

  def self.sign_stage9(key)
    return false unless state && STAGE9_SIGNS.key?(key)
    pbMessage(_INTL(STAGE9_SIGNS.fetch(key)))
    true
  end

  def self.mind_badge?
    return false unless state && defined?(BlueRegions)
    BlueRegions.local_achievements($PokemonGlobal.blue_regions,"HOENN").include?("MIND")
  end

  def self.stage9_transfer(source_id,dest_id,x,y)
    flags=state
    return false unless flags && [source_id,dest_id,x,y].all?{|v|v.is_a?(Integer)}
    return false unless defined?(BlueRegionTravel) && BlueRegionTravel.respond_to?(:move_to)
    _,map_ids=metadata
    return false unless map_ids[source_id] && map_ids[dest_id]
    return false unless $game_map && $game_player && $game_map.map_id==map_ids[source_id]
    # Only the producer of the event may authorize these source routes.
    if (182..189).cover?(dest_id) && !flags["magma_emblem_received"]
      pbMessage(_INTL("A entrada para o esconderijo Magma exige o Magma Emblem!"))
      return false
    end
    if AQUA_HIDEOUT_FLOORS.cover?(dest_id) && !AQUA_HIDEOUT_FLOORS.cover?(source_id) &&
       !flags["slateport_submarine_stolen"]
      pbMessage(_INTL("O esconderijo Aqua ainda está bloqueado. Investigue o porto de Slateport."))
      return false
    end
    if (206..213).cover?(dest_id) && !feather_badge?
      pbMessage(_INTL("Você deve vencer Winona antes de explorar Mt. Pyre."))
      return false
    end
    if dest_id==82 && source_id!=82 && !flags["submarine_escaped"]
      pbMessage(_INTL("O ginásio de Mossdeep reabre depois que a Equipe Aqua partir."))
      return false
    end
    destination=[map_ids[dest_id],x,y,2]
    original=[$game_map.map_id,$game_player.x,$game_player.y,$game_player.direction]
    begin
      pbFadeOutIn { BlueRegionTravel.move_to(destination) }
      true
    rescue StandardError => err
      begin
        pbFadeOutIn { BlueRegionTravel.move_to(original) } if $game_map.map_id!=original[0]
      rescue StandardError
      end
      pbMessage(_INTL("A passagem ainda não pôde ser realizada: {1}",err.message))
      false
    end
  end

  def self.stage9_grunt(kind,version,versions,key_prefix,requirement)
    flags=state
    return false unless flags && versions.include?(version) &&
                        $player && !$player.party.empty?
    unless requirement
      pbMessage(_INTL("Você ainda não concluiu a etapa anterior da missão de Hoenn."))
      return false
    end
    key="#{key_prefix}_#{version}_defeated"
    return false if flags[key]
    setBattleRule("canLose")
    unless TrainerBattle.start(kind,"Recruta",version)
      $player.heal_party if $player.respond_to?(:heal_party)
      return false
    end
    flags[key]=true
    pbMessage(_INTL("O recruta foi derrotado!"))
    true
  end

  def self.pyre_aqua_grunt(version)
    stage9_grunt(:BLUE_HOENN_AQUA,version,STAGE9_GRUNT_PYRE,
                 "pyre_aqua",feather_badge?)
  end

  def self.pyre_archie
    flags=state
    return false unless flags && feather_badge?
    pyre_orb_scene
  end

  PYRE_MEMORIALS = {
    FIRST: "Em memória dos Pokémon que guiaram barcos de volta para casa.",
    SECOND: "Os companheiros de uma vida inteira descansam nestes salões.",
    THIRD: "Às equipes de resgate que trabalharam nas tempestades da costa.",
    FOURTH: "As famílias acendem lanternas na trilha quando o mar fica escuro.",
    FIFTH: "As flores deste memorial vieram dos pomares da Rota 123.",
    SIXTH: "Daqui é possível ouvir o vento que passa entre o cume e o mar."
  }.freeze

  def self.pyre_memorial(floor)
    return false unless state
    pbMessage(_INTL(PYRE_MEMORIALS.fetch(floor)))
    true
  end

  def self.refresh_pyre_story
    flags = state
    return unless flags && $game_map.respond_to?(:events) && $game_self_switches
    if qa6_at_map?(213)
      names = %w[HN9_Boss_Archie HN9_Story_PyreOrb]
      finished = flags["pyre_orb_stolen"]
    elsif qa6_at_map?(189)
      names = ["HN9_Story_Groudon"]
      finished = flags["groudon_awakened"]
    else
      return
    end
    $game_map.events.each_value do |event|
      h11_event_switch(event, !!finished) if names.include?(event.name)
    end
  end

  def self.pyre_orb_scene
    flags=state
    return false unless flags && feather_badge?
    return false if flags["pyre_orb_stolen"]
    unless STAGE9_GRUNT_PYRE.all?{|v|flags["pyre_aqua_#{v}_defeated"]}
      pbMessage(_INTL("Quatro recrutas Aqua ainda vigiam o altar de Mt. Pyre."))
      return false
    end
    pbMessage(_INTL("Archie: o orbe do altar vai nos permitir alcançar o fundo do mar. Recuem para a costa!"))
    crisis_flash(135, 20, 45)
    pbMessage(_INTL("Archie roubou o Red Orb! A Equipe Aqua está fugindo para o mar."))
    flags["pyre_orb_stolen"]=true
    refresh_pyre_story
    pbMessage(_INTL("A senhora de Mt. Pyre precisa conversar com você antes que saia."))
    true
  end

  def self.pyre_elder
    flags=state
    return false unless flags
    unless flags["pyre_orb_stolen"]
      pbMessage(_INTL("Anciã: proteja os orbes de Mt. Pyre."))
      return false
    end
    item=:MAGMAEMBLEM
    if flags["magma_emblem_received"] && !(flags["magma_emblem_virtual"] && GameData::Item.exists?(item))
      pbMessage(_INTL("Anciã: o Magma Emblem abre a passagem secreta em Jagged Pass."))
      return true
    end
    if GameData::Item.exists?(item)
      unless $bag && $bag.add(item,1)
        pbMessage(_INTL("Anciã: sua Bolsa precisa de espaço para o Magma Emblem."))
        return false
      end
      flags.delete("magma_emblem_virtual")
    else
      flags["magma_emblem_virtual"]=true
    end
    flags["magma_emblem_received"]=true
    pbMessage(_INTL("Anciã: o Blue Orb fica comigo. Leve o Emblema Magma à passagem secreta de Jagged Pass."))
    pbMessage(_INTL("Você recebeu o Emblema Magma!"))
    true
  end

  def self.enter_magma_hideout
    flags=state
    return false unless flags
    unless flags["magma_emblem_received"] && heat_badge?
      pbMessage(_INTL("Uma entrada secreta está selada. Investigue Mt. Pyre primeiro."))
      return false
    end
    stage9_transfer(180,182,15,38)
  end

  def self.magma_hideout_grunt(version)
    flags=state
    stage9_grunt(:BLUE_HOENN_MAGMA,version,STAGE9_GRUNT_MAGMA,
                 "magma_hideout",flags && flags["magma_emblem_received"])
  end

  def self.magma_hideout_tabitha
    flags=state
    return false unless flags && $player && !$player.party.empty?
    return false if flags["hideout_tabitha_defeated"]
    unless [940,941].all?{|v|flags["magma_hideout_#{v}_defeated"]}
      pbMessage(_INTL("Tabitha: enfrente os primeiros recrutas do esconderijo!"))
      return false
    end
    setBattleRule("canLose")
    unless TrainerBattle.start(:BLUE_HOENN_TABITHA,"Tabitha",988)
      $player.heal_party if $player.respond_to?(:heal_party)
      return false
    end
    flags["hideout_tabitha_defeated"]=true
    pbMessage(_INTL("Tabitha: Maxie não vai recuar!"))
    true
  end

  def self.magma_hideout_maxie
    flags=state
    return false unless flags && $player && !$player.party.empty?
    return false if flags["hideout_maxie_defeated"]
    unless flags["hideout_tabitha_defeated"]
      pbMessage(_INTL("Maxie: Tabitha ainda está protegendo o acesso."))
      return false
    end
    setBattleRule("canLose")
    unless TrainerBattle.start(:BLUE_HOENN_MAXIE,"Maxie",989)
      $player.heal_party if $player.respond_to?(:heal_party)
      return false
    end
    flags["hideout_maxie_defeated"]=true
    pbMessage(_INTL("Maxie: tentaremos despertar Groudon, mesmo após esta derrota!"))
    true
  end

  def self.groudon_hideout
    flags=state
    return false unless flags
    return false if flags["groudon_awakened"]
    unless flags["hideout_maxie_defeated"]
      pbMessage(_INTL("Groudon ainda dorme. Primeiro enfrente o líder Magma."))
      return false
    end
    Pokemon.play_cry(:GROUDON) if defined?(Pokemon) && Pokemon.respond_to?(:play_cry)
    crisis_flash(255, 75, 22)
    pbMessage(_INTL("Groudon despertou e deixou o esconderijo Magma!"))
    flags["groudon_awakened"]=true
    refresh_pyre_story
    pbMessage(_INTL("Volte ao porto de Slateport e procure o Capitão Stern. A Equipe Aqua está atrás de um submarino."))
    true
  end

  def self.slateport_submarine_news
    return false unless slateport_service_here?(33)
    flags = state
    return false unless flags["groudon_awakened"] && flags["stern_package_delivered"]
    return false if flags["slateport_submarine_stolen"]
    return false unless pbConfirmMessage(_INTL("O Capitão Stern quer mostrar o cais técnico. Acompanhar Stern?"))

    pbMessage(_INTL("Stern: os sensores registraram movimento debaixo do casco. A tripulação está toda em terra."))
    crisis_flash(100, 185, 255)
    pbSEPlay("Door slide") if File.file?("Audio/SE/Door slide.ogg")
    pbMessage(_INTL("A comporta se abre. Pelo rádio, uma voz anuncia que a Equipe Aqua assumiu o controle do submarino."))
    pbMessage(_INTL("Stern: o submarino saiu! O rastreador aponta para a costa de Lilycove. Investigue o esconderijo a leste da cidade."))
    flags["slateport_submarine_stolen"] = true
    true
  end

  def self.enter_aqua_hideout
    flags=state
    return false unless flags && qa6_at_map?(69)
    unless flags["slateport_submarine_stolen"]
      pbMessage(_INTL("O esconderijo Aqua ainda está trancado. Investigue o porto de Slateport."))
      return false
    end
    stage9_transfer(69,215,14,29)
  end

  def self.aqua_sea_exit_blocked?(factory, x, y)
    flags = state
    return false unless flags && !flags["submarine_escaped"] && $game_map
    _, maps = metadata
    source = $game_map.map_id
    return false unless MOSSDEEP_COAST_SOURCES.any? { |key| maps[key] == source }
    return false if $game_map.valid?(x, y)
    target = factory.getNewMap(x, y, source)&.first&.map_id
    return false unless target
    target == maps[76] || (source == maps[69] && target == maps[144])
  end

  def self.aqua_sea_watch
    flags = state
    return false unless flags && qa6_at_map?(69)
    line = if flags["submarine_escaped"]
             "A rota marítima está livre. Atravesse a Rota 124 com Surf até Mossdeep."
           elsif flags["slateport_submarine_stolen"]
             "A Equipe Aqua fechou a rota marítima. A entrada do esconderijo fica na encosta ao nordeste."
           elsif flags["groudon_awakened"]
             "A passagem está interditada. Procure o Capitão Stern no porto de Slateport."
           else
             "A enseada está interditada. A Equipe Aqua mantém a passagem fechada."
           end
    pbMessage(_INTL(line))
    true
  end

  def self.refresh_aqua_hideout
    flags = state
    return unless flags && $game_map.respond_to?(:events) && $game_self_switches
    source = metadata[1].key($game_map.map_id)
    return unless [216, 217].include?(source)
    $game_map.events.each_value do |event|
      case event.name
      when /\AHN9_Grunt_(95[0-4])\z/
        h11_event_switch(event, !!(flags["submarine_escaped"] || flags["aqua_hideout_#{$1}_defeated"]))
      when "HN9_Story_Submarine", "HN13_ArchieDock"
        h11_event_switch(event, !!flags["submarine_escaped"])
      end
    end
  end

  def self.aqua_hideout_grunt(version)
    flags = state
    floor = STAGE9_GRUNT_AQUA[version]
    return false unless flags && !flags["submarine_escaped"] && floor && qa6_at_map?(floor)
    won = stage9_grunt(:BLUE_HOENN_AQUA, version, STAGE9_GRUNT_AQUA,
                      "aqua_hideout", flags["slateport_submarine_stolen"])
    refresh_aqua_hideout if won
    won
  end

  def self.aqua_hideout_matt
    flags=state
    return false unless flags && qa6_at_map?(217) && $player && !$player.party.empty?
    if flags["submarine_escaped"] || flags["aqua_matt_defeated"]
      pbMessage(flags["submarine_escaped"] ?
        _INTL("Matt: Archie já deixou o cais.") : _INTL("Matt: corra até o cais se ainda quiser alcançar Archie."))
      return false
    end
    return false unless flags["slateport_submarine_stolen"]
    unless STAGE9_GRUNT_AQUA.keys.all? { |version| flags["aqua_hideout_#{version}_defeated"] }
      pbMessage(_INTL("Matt: ainda há recrutas de guarda nos corredores."))
      return false
    end
    pbMessage(_INTL("Matt: enquanto brigamos aqui, o submarino ganha tempo para partir."))
    setBattleRule("canLose")
    unless TrainerBattle.start(:BLUE_HOENN_MATT,"Matt",917)
      $player.heal_party if $player.respond_to?(:heal_party)
      return false
    end
    flags["aqua_matt_defeated"]=true
    pbMessage(_INTL("Matt: as comportas já estão abrindo. Você ainda pode ver o submarino no cais."))
    true
  end

  def self.aqua_dock_archie
    submarine_escape
  end

  def self.submarine_escape
    flags=state
    return false unless flags && !flags["submarine_escaped"] && qa6_at_map?(217)
    unless flags["slateport_submarine_stolen"] && flags["aqua_matt_defeated"]
      pbMessage(_INTL("A Equipe Aqua guarda o cais. Enfrente Matt antes de tentar alcançar o submarino."))
      return false
    end
    pbMessage(_INTL("Archie: temos as coordenadas. Abram as comportas, vamos mergulhar!"))
    crisis_flash(82, 158, 221)
    pbMessage(_INTL("A água sobe no cais e a popa do submarino desaparece pelo túnel."))
    flags["submarine_escaped"]=true
    refresh_aqua_hideout
    pbMessage(_INTL("A passagem marítima a leste de Lilycove está livre. Use Surf pela Rota 124 até Mossdeep."))
    true
  end

  MOSSDEEP_NOTES = {
    STATIONRADIO: "O boletim costeiro recomenda a Rota 124 para voltar a Lilycove. Siga pelo cais oeste.",
    TIDENOTES: "Nas regiões de mar profundo, quem tem a Insígnia da Mente pode usar Dive com um Pokémon treinado.",
    SURVEYLOG: "Diário da expedição. O pescador do bairro norte conhece os melhores pontos de pesca daqui.",
    CLUB: "Clube de Mossdeep. O Mercado fica ao norte e o Centro Espacial fica no extremo leste.",
    CIRCUIT: "Circuito do ginásio. Ligue o interruptor A no saguão. Use o painel a oeste, ligue B e procure o painel ao norte."
  }.freeze
  MOSSDEEP_SWITCH_KEYS = {A: "mossdeep_switch_a", B: "mossdeep_switch_b"}.freeze

  def self.mossdeep_note(key)
    return false unless state
    pbMessage(_INTL(MOSSDEEP_NOTES.fetch(key)))
    true
  end

  def self.mossdeep_mart
    return false unless state && qa6_at_map?(78)
    stock = [:ULTRABALL, :HYPERPOTION, :FULLHEAL, :REVIVE, :MAXREPEL, :ESCAPEROPE]
    pbPokemonMart(stock.select { |item| GameData::Item.exists?(item) },
                  _INTL("Mercado de Mossdeep. Temos provisões para as viagens marítimas."))
    true
  end

  def self.mossdeep_switch(which)
    flags = state
    return false unless flags && qa6_at_map?(82)
    key = MOSSDEEP_SWITCH_KEYS.fetch(which)
    if which == :B && !flags[MOSSDEEP_SWITCH_KEYS.fetch(:A)] && !mind_badge?
      pbMessage(_INTL("O interruptor B está sem energia. Ligue o A no saguão."))
      return false
    end
    if flags[key]
      pbMessage(_INTL("O interruptor {1} já está ligado.", which))
    else
      flags[key] = true
      pbMessage(_INTL("Você ligou o interruptor {1}.", which))
    end
    true
  end

  def self.mossdeep_gym_powered?
    flags = state
    flags && (mind_badge? || MOSSDEEP_SWITCH_KEYS.values.all? { |key| flags[key] })
  end

  def self.mossdeep_panel(which, x, y)
    flags = state
    return false unless flags && qa6_at_map?(82)
    powered = which == :A ? (flags[MOSSDEEP_SWITCH_KEYS.fetch(:A)] || mind_badge?) : mossdeep_gym_powered?
    unless powered
      pbMessage(_INTL("O painel {1} está sem energia. Procure os interruptores.", which))
      return false
    end
    stage9_transfer(82,82,x,y)
  end

  def self.mossdeep_gym_leaders
    return false unless state && qa6_at_map?(82)
    unless mossdeep_gym_powered?
      pbMessage(_INTL("Tate e Liza: ligue os dois interruptores do ginásio para abrir o circuito."))
      return false
    end
    tate_liza
  end

  def self.tate_liza_tm
    flags=state
    return false unless flags && mind_badge?
    return false if flags["tate_liza_tm_given"]
    give_move_tm("tate_liza_tm_given",:CALMMIND,[:TM04,:TM129,:TM130],
                 "Tate e Liza: receba a TM Calm Mind!")
  end

  def self.tate_liza
    flags=state
    return false unless flags && $player && !$player.party.empty?
    return tate_liza_tm if mind_badge?
    unless feather_badge? && flags["submarine_escaped"]
      pbMessage(_INTL("Tate e Liza: detenha a Equipe Aqua antes de nosso desafio em dupla."))
      return false
    end
    if ($player.respond_to?(:able_pokemon_count) && $player.able_pokemon_count < 2) ||
       (defined?(pbCanDoubleBattle?) && !pbCanDoubleBattle?)
      pbMessage(_INTL("Tate e Liza: você precisa de dois Pokémon disponíveis para a batalha dupla."))
      return false
    end
    pbMessage(_INTL("Tate e Liza: una suas estratégias e enfrente nosso time Psíquico!"))
    setBattleRule("double")
    setBattleRule("noPartner")
    setBattleRule("canLose")
    unless TrainerBattle.start(:BLUE_HOENN_TATE_LIZA,"Tate & Liza",982)
      $player.heal_party if $player.respond_to?(:heal_party)
      return false
    end
    unless BlueRegions.award($PokemonGlobal.blue_regions,"HOENN","MIND")
      pbMessage(_INTL("O registro da Insígnia da Mente regional falhou."))
      return false
    end
    flags["tate_liza_defeated"]=true
    pbMessage(_INTL("Você conquistou a Insígnia da Mente de Hoenn! Procure Steven no Centro Espacial."))
    tate_liza_tm
    true
  end

  def self.space_magma_grunt(version)
    flags=state
    return false unless flags && qa6_at_map?(81) && !flags["space_center_saved"]
    won = stage9_grunt(:BLUE_HOENN_MAGMA,version,STAGE9_GRUNT_SPACE,"space_magma",mind_badge?)
    refresh_mossdeep_space if won
    won
  end

  def self.space_floor_ready?
    flags = state
    flags && (flags["space_center_saved"] ||
      (mind_badge? && STAGE9_GRUNT_SPACE.all? { |v| flags["space_magma_#{v}_defeated"] }))
  end

  def self.space_access
    return false unless state && qa6_at_map?(81)
    unless space_floor_ready?
      pbMessage(_INTL("A escada está bloqueada. Vença Tate e Liza e afaste os recrutas do Centro Espacial."))
      return false
    end
    stage9_transfer(81,81,39,4)
  end

  def self.refresh_mossdeep_space
    flags = state
    return unless flags && $game_self_switches && qa6_at_map?(81) && $game_map.respond_to?(:events)
    $game_map.events.each_value do |event|
      case event.name
      when /\AHN9_Grunt_(991|994)\z/
        h11_event_switch(event, !!(flags["space_center_saved"] || flags["space_magma_#{$1}_defeated"]))
      when "HN9_Boss_SpaceMaxie", "HN13_SpaceTabitha"
        h11_event_switch(event, !!flags["space_center_saved"])
      end
    end
  end

  def self.space_center_maxie
    flags=state
    return false unless flags
    pbMessage(flags["space_center_saved"] ?
      _INTL("Maxie: a Equipe Magma desistiu da invasão do Centro Espacial.") :
      _INTL("Maxie: queremos o combustível do foguete! Steven está nos enfrentando."))
    true
  end

  def self.space_center_steven
    flags=state
    return false unless flags && qa6_at_map?(81) && $player && !$player.party.empty?
    if flags["space_center_saved"]
      pbMessage(_INTL("Steven: obrigado por defender o Centro Espacial! Procure minha casa para obter Dive."))
      return true
    end
    unless space_floor_ready?
      pbMessage(_INTL("Steven: vença Tate e Liza e afaste os recrutas Magma primeiro."))
      return false
    end
    return false unless pbConfirmMessage(_INTL("Steven: pronto para enfrentar Maxie e Tabitha ao meu lado?"))
    previous_partner = $PokemonGlobal.partner
    begin
      pbRegisterPartner(:BLUE_HOENN_CHAMPION, "Steven", 1301)
      setBattleRule("double")
      setBattleRule("canLose")
      won = TrainerBattle.start(:BLUE_HOENN_TABITHA,"Tabitha",993,:BLUE_HOENN_MAXIE,"Maxie",992)
    ensure
      $PokemonGlobal.partner = previous_partner
    end
    unless won
      $player.heal_party if $player.respond_to?(:heal_party)
      return false
    end
    flags["space_tabitha_defeated"]=true
    flags["space_center_saved"]=true
    refresh_mossdeep_space
    pbMessage(_INTL("Steven: a Equipe Magma recuou! O Centro Espacial está seguro."))
    true
  end

  def self.steven_house_stage9
    flags=state
    return false unless flags
    unless mind_badge? && flags["space_center_saved"]
      pbMessage(_INTL("Steven: volte à minha casa após defender o Centro Espacial."))
      return false
    end
    if flags["hm_dive_received"] && hoenn_hall_registered?(flags)
      return steven_beldum(flags)
    end
    field_hm_reward(:DIVE,HOENN_FIELD_ITEMS.fetch(:DIVE),"hm_dive_received",
                    "Steven: receba HM Dive! A Insígnia da Mente permite usar o movimento em Hoenn.")
  end

  def self.steven_beldum(flags)
    return false unless qa6_at_map?(79)
    if flags["steven_beldum_received"]
      pbMessage(_INTL("Steven: Espero que Beldum esteja gostando da jornada com você."))
      return false
    end
    if pbBoxesFull?
      pbMessage(_INTL("Steven: Abra espaço na equipe ou no PC e volte para buscar Beldum."))
      return false
    end
    return false unless pbConfirmMessage(_INTL("Steven: Parabéns por vencer a Liga de Hoenn! Quer levar Beldum com você?"))
    to_pc = $player.party_full?
    return false unless pbAddPokemonSilent(:BELDUM, 5)
    flags["steven_beldum_received"] = true
    pbMessage(to_pc ? _INTL("Steven: Beldum foi enviado ao PC.") : _INTL("Steven: Beldum agora faz parte da sua equipe!"))
    true
  end
  private_class_method :steven_beldum

  def self.steven_meteor_falls
    flags = state
    return false unless flags && qa6_at_map?(192)
    unless hoenn_hall_registered?(flags) && qa8_league_badges?
      pbMessage(_INTL("Steven: Volte depois de registrar sua vitória no Hall da Fama de Hoenn."))
      return false
    end
    return false unless $player && $player.able_pokemon_count > 0
    rematch = flags["steven_meteor_defeated"]
    question = rematch ? _INTL("Steven: Quer uma revanche?") : _INTL("Steven: Vamos testar nossas equipes?")
    return false unless pbConfirmMessage(question)
    setBattleRule("single", "canLose", "outcomeVar", -1)
    unless TrainerBattle.start(:BLUE_HOENN_CHAMPION, "Steven", 1801)
      pbMessage(_INTL("Steven: Volte para tentar de novo quando estiver pronto."))
      return false
    end
    flags["steven_meteor_defeated"] = true
    pbMessage(_INTL("Steven: Sua equipe venceu. Pode voltar se quiser outro desafio."))
    true
  end

  def self.super_rod_stage9
    flags=state
    return false unless flags
    return false if flags["super_rod_received"]
    unless GameData::Item.exists?(:SUPERROD) && $bag && $bag.add(:SUPERROD,1)
      pbMessage(_INTL("Pescador: a Super Rod deve estar cadastrada e caber na Bolsa."))
      return false
    end
    flags["super_rod_received"]=true
    pbMessage(_INTL("Você recebeu a Super Rod!"))
    true
  end

  def self.mossdeep_space_scientist
    flags = state
    return false unless flags
    line = if flags["space_center_saved"]
      _INTL("Pesquisador: voltamos a preparar o próximo lançamento. Steven retornou à casa perto do cais oeste.")
    elsif mind_badge?
      _INTL("Pesquisador: dois recrutas ocupam o saguão! Steven está na sala de controle no andar de cima.")
    else
      _INTL("Pesquisador: visite o ginásio enquanto a equipe prepara o próximo lançamento.")
    end
    pbMessage(line)
    true
  end


  # Stage 10 — Emerald ending in an isolated Hoenn save namespace.
  # These scripts do NOT reproduce native Dive, Waterfall, ice floors,
  # Strength puzzles, Legendary weather, Hall of Fame or League UI.
  STAGE10_ELITE = [
    [:BLUE_HOENN_ELITE,"Sidney",1094,"sidney"],
    [:BLUE_HOENN_ELITE,"Phoebe",1095,"phoebe"],
    [:BLUE_HOENN_ELITE,"Glacia",1096,"glacia"],
    [:BLUE_HOENN_ELITE,"Drake",1097,"drake"]
  ].freeze

  def self.rain_badge?
    return false unless state && defined?(BlueRegions)
    BlueRegions.local_achievements($PokemonGlobal.blue_regions,"HOENN").include?("RAIN")
  end

  # QA08: count actual local badges, never the global badge counter.
  # Reusing Wally's story flag from an older save cannot replace the eight
  # Hoenn gym victories. The gym events themselves still use Decades scaling.
  QA8_LEAGUE_BADGES = %w[STONE KNUCKLE DYNAMO HEAT BALANCE FEATHER MIND RAIN].freeze
  QA8_VICTORY_ROAD = (250..252).freeze

  def self.qa8_league_badges?
    return false unless state && defined?(BlueRegions)
    badges = BlueRegions.local_achievements($PokemonGlobal.blue_regions,"HOENN")
    QA8_LEAGUE_BADGES.all?{|badge| badges.include?(badge)}
  end

  # QA09: story flags must form a complete prefix of four League wins.
  # A prior save with a later flag but missing an earlier win cannot skip a room.
  # The remapped map guard protects direct event calls, not only entrances.
  def self.qa9_at_league_map?(source_id)
    return false unless state && $game_map
    _, maps = metadata
    maps[source_id] && $game_map.map_id == maps[source_id]
  end

  def self.qa9_elite_unlocked?(index)
    flags = state
    return false unless flags && index.is_a?(Integer) && (0..3).cover?(index)
    return false unless qa8_league_badges? && flags["wally_road_defeated"]
    (0...index).all? { |previous|
      flags["elite_#{STAGE10_ELITE[previous][3]}_defeated"]
    }
  end

  def self.qa9_champion_unlocked?
    return false unless state && qa9_elite_unlocked?(3)
    flags = state
    flags["elite_drake_defeated"] &&
      STAGE10_ELITE.all? { |_,_,_,key| flags["elite_#{key}_defeated"] }
  end

  def self.sign_stage10(key)
    return false unless state
    signs = {
      SOOTOPOLIS_GYM: "Ginásio de Sootopolis: Juan. A crise do clima deve acabar antes do desafio.",
      LEAGUE_GATE: "Liga Pokémon de Hoenn: são exigidas oito insígnias desta região."
    }
    return false unless signs.key?(key)
    if key==:LEAGUE_GATE && $PokemonGlobal &&
       $PokemonGlobal.blue_regions.is_a?(Hash) &&
       $PokemonGlobal.blue_regions.fetch("leagues",[]).include?("HOENN")
      return qa10_postgame_status
    end
    pbMessage(_INTL(signs.fetch(key)))
    true
  end

  # QA04: these guards apply exclusively to the isolated HOENN regional save.
  # No prepend of Essentials native field-move handlers and no global badge
  # mutation: native field movement still needs real Game.exe certification.
  HOENN_FIELD_BADGES = {
    CUT:"STONE", FLASH:"KNUCKLE", ROCKSMASH:"DYNAMO",
    STRENGTH:"HEAT", SURF:"BALANCE", DIVE:"MIND",
    WATERFALL:"RAIN"
  }.freeze
  HOENN_FIELD_ITEMS = {
    CUT:[:HM01,:HMCUT], FLASH:[:HM05,:HMFLASH,:TM70],
    ROCKSMASH:[:HM06,:HMROCKSMASH,:TM94,:TM98], STRENGTH:[:HM04,:HMSTRENGTH],
    SURF:[:HM03,:HMSURF], DIVE:[:HM08,:HMDIVE,:HM06],
    WATERFALL:[:HMWATERFALL,:HM07,:HM05]
  }.freeze

  def self.dive_pokemon(selected = nil)
    $player&.party&.find do |pokemon|
      (!selected || pokemon.equal?(selected)) && pokemon.able? && pokemon.hasMove?(:DIVE)
    end
  end

  def self.dive_field_result(selected = nil)
    flags = state
    return :unavailable unless flags
    badges = BlueRegions.local_achievements($PokemonGlobal.blue_regions, "HOENN")
    return :badge unless badges.include?("MIND")
    return :event unless flags["hm_dive_received"]
    return :hm unless $bag && HOENN_FIELD_ITEMS.fetch(:DIVE).any? { |id|
      GameData::Item.exists?(id) && GameData::Item.get(id).move == :DIVE && $bag.has?(id)
    }
    return :pokemon unless dive_pokemon(selected)
    :allowed
  end

  def self.waterfall_pokemon(selected = nil)
    $player&.party&.find do |pokemon|
      (!selected || pokemon.equal?(selected)) && pokemon.able? && pokemon.hasMove?(:WATERFALL)
    end
  end

  def self.waterfall_field_result(selected = nil)
    flags = state
    return :unavailable unless flags
    return :badge unless rain_badge?
    return :event unless flags["hm_waterfall_received"]
    return :hm unless $bag && HOENN_FIELD_ITEMS.fetch(:WATERFALL).any? do |id|
      GameData::Item.exists?(id) && GameData::Item.get(id).move == :WATERFALL && $bag.has?(id)
    end
    return :pokemon unless waterfall_pokemon(selected)
    :allowed
  end

  DIVE_LINKS_FILE = "Data/blue-hoenn-dive-links.txt".freeze

  def self.dive_links
    return @dive_links if defined?(@dive_links)
    return nil unless File.file?(DIVE_LINKS_FILE)
    header, *rows = File.readlines(DIVE_LINKS_FILE, chomp: true)
    return @dive_links = {} unless header == "BLUE_HOENN_DIVE_LINKS_V1"
    links = {}
    rows.each do |line|
      fields = line.split(",", -1)
      return @dive_links = {} unless fields.size == 5 && fields.all? { |value| value.match?(/\A\d+\z/) }
      surface, underwater, y, first, last = fields.map(&:to_i)
      return @dive_links = {} if first > last
      (links[[surface, underwater, y]] ||= []) << (first..last)
    end
    @dive_links = links
  rescue IOError, SystemCallError
    @dive_links = {}
  end

  def self.dive_link_open?(surface, underwater, x, y)
    links = dive_links
    # A copy of the prior main release contains only the audited Rota 126.
    _, maps = metadata unless links
    return maps[147] == surface && maps[259] == underwater unless links
    links.fetch([surface, underwater, y], []).any? { |span| span.cover?(x) }
  end

  def self.dive_position_ready?
    return false unless $game_map && $game_player && $map_factory && $PokemonGlobal
    x, y = $game_player.x, $game_player.y
    current = $game_map.map_id
    if $PokemonGlobal.diving
      GameData::MapMetadata.each do |map|
        next unless map.dive_map_id == current
        return dive_link_open?(map.id, current, x, y) &&
               $map_factory.getTerrainTag(map.id, x, y).can_dive
      end
      return false
    end
    underwater = $game_map.metadata&.dive_map_id
    $PokemonGlobal.surfing && underwater && $game_map.terrain_tag(x, y).can_dive &&
      dive_link_open?(current, underwater, x, y)
  end

  COAST_CURRENT_TILES = [[406,228], [415,230], [407,226], [405,232]].freeze

  def self.current_advice
    pbMessage(_INTL("Pescador: As correntes levam para oeste. Para voltar a Pacifidlog, procure a água calma perto dos recifes ao norte."))
  end

  def self.coast_current?(x, y)
    return false unless state && $game_map&.valid?(x, y)
    maps = metadata.last
    return false unless [maps[153], maps[154], maps[155]].include?($game_map.map_id)
    COAST_CURRENT_TILES.include?([$game_map.data[x,y,0], $game_map.data[x,y,1]])
  end

  module CoastalCurrentMovement
    def update_command_new
      if $PokemonGlobal&.surfing && !$PokemonGlobal.diving && !$PokemonGlobal.forced_movement? &&
         !moving? && !jumping? && !@move_route_forcing && !pbMapInterpreterRunning? &&
         $game_temp && !$game_temp.message_window_showing && !$game_temp.in_mini_update &&
         !$game_temp.in_menu && !$game_temp.in_battle && BlueHoennPilot.coast_current?(x,y)
        west = $map_factory.getFacingTerrainTag(4, self)
        if west.can_surf && !west.waterfall && passable?(x,y,4)
          move_generic(4)
          return
        end
      end
      super
    end
  end

  SEAFLOOR_CURRENT_DIRECTIONS = {388 => 8, 389 => 2, 390 => 6, 391 => 4}.freeze

  def self.seafloor_current_direction
    return nil unless state
    maps = metadata.last
    return nil unless [maps[233], maps[234]].include?($game_map.map_id)
    tile = $game_map.data[$game_player.x, $game_player.y, 1]
    SEAFLOOR_CURRENT_DIRECTIONS[tile]
  end

  module SeafloorCurrentMovement
    def update_command_new
      if $PokemonGlobal&.surfing && !$PokemonGlobal.diving && !$PokemonGlobal.forced_movement? &&
         !moving? && !jumping? && !@move_route_forcing && !pbMapInterpreterRunning? &&
         $game_temp && !$game_temp.message_window_showing && !$game_temp.in_mini_update &&
         !$game_temp.in_menu && !$game_temp.in_battle
        direction = BlueHoennPilot.seafloor_current_direction
        if direction
          terrain = $map_factory.getFacingTerrainTag(direction, self)
          if terrain.can_surf && !terrain.waterfall && passable?(x, y, direction)
            move_generic(direction)
            return
          end
        end
      end
      super
    end
  end

  def self.set_ship_switch(event_id)
    $game_self_switches[[$game_map.map_id, event_id, "A"]] = true
    $game_map.events[event_id].refresh
  end

  def self.abandoned_ship_key(event_id)
    flags = state
    return false unless flags
    flags["abandoned_ship_locker_key"] = true
    set_ship_switch(event_id)
    pbMessage(_INTL("Você encontrou a chave do depósito no convés!"))
    true
  end

  def self.abandoned_ship_unlock(event_id)
    flags = state
    return false unless flags
    unless flags["abandoned_ship_locker_key"]
      pbMessage(_INTL("O depósito está trancado. O gancho da chave está vazio."))
      return false
    end
    set_ship_switch(event_id)
    pbMessage(_INTL("A chave abriu a porta do depósito."))
    true
  end

  def self.abandoned_ship_board
    flags = state
    return false unless flags && $game_map && $game_player
    _, maps = metadata
    return false unless maps[164] && $game_map.map_id == maps[110] &&
                        [$game_player.x, $game_player.y] == [29, 6]
    return false unless pbConfirmMessage(_INTL("Subir pela escada do Navio Abandonado?"))
    pbFadeOutIn { BlueRegionTravel.move_to([maps[164], 12, 18, 8]) }
    true
  end

  def self.abandoned_ship_exit
    flags = state
    return false unless flags && $game_map && $game_player
    _, maps = metadata
    return false unless maps[110] && $game_map.map_id == maps[164]
    return false unless pbConfirmMessage(_INTL("Voltar ao mar pela escada?"))
    pbFadeOutIn do
      $game_temp.player_new_map_id = maps[110]
      $game_temp.player_new_x = 29
      $game_temp.player_new_y = 8
      $game_temp.player_new_direction = 2
      $PokemonGlobal.surfing = true
      $game_player.pbUpdateVehicle
      $scene.transfer_player(false)
    end
    true
  end


  def self.dive_passage(source, destination, x, y, direction)
    return false unless state && $PokemonGlobal.diving && $game_map
    _, maps = metadata
    target = maps[destination]
    return false unless $game_map.map_id == maps[source] && target
    if source == 261 && destination == 266
      return false unless seafloor_entry_ready?
    elsif source == 266 && destination == 261 && dive_field_result != :allowed
      # The reciprocal Route 128 landing is already certified for surfacing.
      surface = maps[149]
      if surface && dive_link_open?(surface, target, x, y) &&
         $map_factory.getTerrainTag(surface, x, y).can_dive
        pbMessage(_INTL("Você voltou à superfície da Rota 128 pela saída da caverna."))
        return seafloor_vehicle_transfer(surface, x, y, direction, false)
      end
    end
    if source == 266 && destination == 261
      return seafloor_vehicle_transfer(target, x, y, direction, true)
    end
    pbFadeOutIn do
      $game_temp.player_new_map_id = target
      $game_temp.player_new_x = x
      $game_temp.player_new_y = y
      $game_temp.player_new_direction = direction
      $scene.transfer_player(false)
    end
    true
  end

  def self.field_move_ready?(move, show_message=false)
    flags=state
    if flags && move == :SURF
      result = surf_field_result
      if show_message
        case result
        when :badge then pbMessage(_INTL("Surf exige a Insígnia do Equilíbrio de Hoenn."))
        when :hm then pbMessage(_INTL("Receba Surf da família de Wally em Petalburg."))
        when :pokemon then pbMessage(_INTL("Um Pokémon saudável da sua equipe precisa conhecer Surf."))
        end
      end
      return result == :allowed
    end
    if move == :DIVE
      result = dive_field_result
      if show_message && result != :allowed
        pbMessage(_INTL("Dive exige a Insígnia da Mente, o HM recebido de Steven e um Pokémon saudável que conheça o movimento."))
      end
      return result == :allowed
    end
    if move == :WATERFALL
      result = waterfall_field_result
      if show_message && result != :allowed
        pbMessage(_INTL("Cachoeira exige a Insígnia da Chuva, o HM recebido de Juan e um Pokémon saudável que conheça o golpe."))
      end
      return result == :allowed
    end
    badge=HOENN_FIELD_BADGES[move]
    return false unless flags && badge && defined?(BlueRegions)
    badges=BlueRegions.local_achievements($PokemonGlobal.blue_regions,"HOENN")
    unless badges.include?(badge)
      pbMessage(_INTL("Este movimento exige a insígnia {1} de Hoenn.", badge)) if show_message
      return false
    end
    return false unless $bag && defined?(GameData::Item)
    candidates = HOENN_FIELD_ITEMS.fetch(move).select { |id|
      GameData::Item.exists?(id) && GameData::Item.get(id).respond_to?(:move) &&
        GameData::Item.get(id).move == move
    }
    # Some native Blue recipes teach Rock Smash using a consumable TM.
    receipt = move == :ROCKSMASH && flags["rock_smash_given"] && !candidates.empty?
    unless receipt || candidates.any? { |id| $bag.has?(id) }
      pbMessage(_INTL("Obtenha o HM do movimento {1} antes de usá-lo em Hoenn.",move)) if show_message
      return false
    end
    party=$player && $player.respond_to?(:party) ? $player.party : nil
    knows_move = move == :ROCKSMASH ? rock_smash_user : party&.any? { |pkmn|
      pkmn.respond_to?(:hasMove?) && pkmn.hasMove?(move)
    }
    unless knows_move
      pbMessage(_INTL("Um Pokémon da sua equipe precisa conhecer {1}.",move)) if show_message
      return false
    end
    true
  end

  def self.field_hm_reward(move, candidates, key, message)
    flags=state
    return false unless flags && HOENN_FIELD_BADGES.key?(move) &&
                        key.is_a?(String) && candidates.is_a?(Array)
    return false if flags[key]
    return false unless defined?(GameData::Item)
    hm=candidates.find{|id|
      GameData::Item.exists?(id) && GameData::Item.get(id).move==move
    }
    unless hm
      pbMessage(_INTL("O HM {1} ainda não está registrado nesta instalação do Blue.",move))
      return false
    end
    unless $bag && $bag.add(hm,1)
      pbMessage(_INTL("Abra espaço na Bolsa para receber o HM {1}.",move))
      return false
    end
    flags[key]=true
    pbMessage(_INTL(message))
    true
  end

  def self.waterfall_from_juan
    flags=state
    return false unless flags && rain_badge?
    field_hm_reward(:WATERFALL,HOENN_FIELD_ITEMS.fetch(:WATERFALL),"hm_waterfall_received",
                    "Juan: receba HM Waterfall! A Insígnia da Chuva libera seu uso em Hoenn.")
  end

  def self.rock_smash_obstacle(event_id)
    flags=state
    return false unless flags && event_id.is_a?(Integer) &&
                        $game_map && $game_self_switches
    _,map_ids=metadata
    return false unless map_ids.value?($game_map.map_id)
    event=$game_map.events[event_id]
    return false unless event
    key="rock_smash_#{$game_map.map_id}_#{event_id}"
    if flags[key]
      $game_self_switches[[$game_map.map_id,event_id,"A"]]=true
      event.refresh
      return true
    end
    return false unless field_move_ready?(:ROCKSMASH,true)
    return false unless pbConfirmMessage(_INTL("Usar Rock Smash para quebrar a pedra?"))
    pbHiddenMoveAnimation(rock_smash_user) if defined?(pbHiddenMoveAnimation)
    $stats.rock_smash_count += 1 if $stats
    flags[key]=true
    $game_self_switches[[$game_map.map_id,event_id,"A"]]=true
    event.refresh
    pbMessage(_INTL("A pedra foi quebrada."))
    true
  end

  def self.strength_boulder(event_id)
    return false unless state && event_id.is_a?(Integer) &&
                        $game_map && $game_player
    _,map_ids=metadata
    return false unless map_ids.value?($game_map.map_id)
    event=$game_map.events[event_id]
    return false unless event && event.respond_to?(:move_generic)
    return false unless field_move_ready?(:STRENGTH,true)
    old = [event.x, event.y]
    direction = $game_player.direction
    room = seafloor_strength_room
    if room
      dx, dy = {2 => [0,1], 4 => [-1,0], 6 => [1,0], 8 => [0,-1]}.fetch(direction)
      return false unless old == [$game_player.x + dx, $game_player.y + dy]
      target = [event.x + dx, event.y + dy]
      if seafloor_strength_protected?(room, target)
        pbMessage(_INTL("A pedra não pode ocupar a passagem ou a área de chegada."))
        return false
      end
    end
    event.move_generic(direction, false)
    moved = [event.x, event.y] != old
    if moved && qa6_at_map?(251)
      parking, flag = VICTORY_ROAD_PARKING[event.name]
      state[flag] = true if parking == [event.x, event.y]
    end
    pbMessage(_INTL("A pedra não pode ser empurrada nessa direção.")) unless moved
    moved
  end

  SEAFLOOR_INTERIORS = (227..236).freeze
  SEAFLOOR_STAIR_LANDINGS = {
    227 => {[15,6] => [15,7]},
    228 => {[10,6] => [10,7]},
    229 => {[11,6] => [11,7], [16,6] => [16,7]},
    230 => {[14,6] => [14,7]},
    231 => {[19,6] => [19,7], [10,6] => [10,7], [15,15] => [15,16]},
    232 => {[9,6] => [9,7]},
    233 => {[10,6] => [10,7]},
    234 => {[11,6] => [11,7]},
    235 => {[10,6] => [10,7]}
  }.freeze

  # The reset returns to the established entrance on the near side of each
  # puzzle. Other landings stay clear so the reciprocal doors can always work.
  SEAFLOOR_STRENGTH_LANDINGS = {
    228 => [[9,22], [10,7], [21,17]],
    229 => [[15,12], [8,15], [11,7], [16,7]],
    230 => [[10,20], [14,7], [15,18]],
    232 => [[9,7], [12,22], [20,17]],
    235 => [[10,16], [10,7]]
  }.freeze

  def self.seafloor_strength_room
    return nil unless state && $game_map
    maps = metadata.last
    SEAFLOOR_STRENGTH_LANDINGS.keys.find { |key| maps[key] == $game_map.map_id }
  end

  def self.seafloor_strength_protected?(room, point)
    SEAFLOOR_STRENGTH_LANDINGS.fetch(room).include?(point) ||
      $game_map.events.values.any? { |event| event.name.start_with?("HN10_Warp_") && event.at_coordinate?(*point) }
  end

  def self.seafloor_boulders(room)
    $game_map.events.values.filter_map do |event|
      anchor = event.name.match(/\AHN_QA4_strength_#{room}_(\d+)_(\d+)\z/)
      [event, [anchor[1].to_i, anchor[2].to_i]] if anchor
    end
  end

  def self.seafloor_reset_available?
    room = seafloor_strength_room
    room && seafloor_boulders(room).any? { |event, at| [event.x, event.y] != at }
  end

  def self.reset_seafloor_strength(room)
    at = SEAFLOOR_STRENGTH_LANDINGS.fetch(room).first
    boulders = seafloor_boulders(room)
    return false if boulders.empty? || !$game_map.valid?(*at)
    return false unless $game_map.passableStrict?(*at, 0, $game_player)
    return false if $game_map.events.values.any? do |event|
      !event.through && event.at_coordinate?(*at) && !boulders.any? { |rock, _| rock == event }
    end
    boulders.each { |event, origin| event.moveto(*origin) }
    $game_player.moveto(*at)
    $game_player.turn_generic(room == 232 ? 8 : 2)
    true
  end

  def self.repair_seafloor_strength_save
    room = seafloor_strength_room
    return unless room
    player = [$game_player.x, $game_player.y]
    overlap = seafloor_boulders(room).any? do |event, _|
      point = [event.x, event.y]
      point == player || seafloor_strength_protected?(room, point)
    end
    reset_seafloor_strength(room) if overlap
  end

  QA5_SEAFLOOR_STORY_KEYS = %w[
    groudon_awakened slateport_submarine_stolen submarine_escaped
    space_center_saved hm_dive_received
  ].freeze

  def self.seafloor_story_ready?
    flags=state
    return false unless flags && mind_badge?
    QA5_SEAFLOOR_STORY_KEYS.all?{|key| flags[key]}
  end

  def self.seafloor_entry_ready?
    unless seafloor_story_ready?
      pbMessage(_INTL("A entrada exige o despertar de Groudon, a fuga do submarino, a defesa do Centro Espacial, a Insígnia da Mente e o Dive de Steven."))
      return false
    end
    field_move_ready?(:DIVE, true)
  end

  def self.seafloor_vehicle_transfer(target, x, y, direction, diving)
    pbFadeOutIn do
      $game_temp.player_new_map_id = target
      $game_temp.player_new_x = x
      $game_temp.player_new_y = y
      $game_temp.player_new_direction = direction
      $PokemonGlobal.diving = diving
      $PokemonGlobal.surfing = !diving
      $game_player.pbUpdateVehicle
      $scene.transfer_player(false)
    end
    true
  end

  def self.seafloor_pool_surface
    _, maps = metadata
    return false unless state && $game_map.map_id == maps[266] && maps[227] &&
                        [$game_player.x, $game_player.y] == [14, 37]
    return false unless seafloor_entry_ready?
    seafloor_vehicle_transfer(maps[227], 15, 23, 8, false)
  end

  def self.seafloor_pool_dive
    _, maps = metadata
    return false unless state && $game_map.map_id == maps[227] && maps[266] &&
                        $PokemonGlobal.surfing && [$game_player.x, $game_player.y] == [15, 22]
    seafloor_vehicle_transfer(maps[266], 14, 38, 2, true)
  end

  def self.stage10_transfer(source_id,dest_id,x,y)
    flags=state
    return false unless flags && [source_id,dest_id,x,y].all?{|n|n.is_a?(Integer)}
    _,maps=metadata
    return false unless maps[source_id] && maps[dest_id] && $game_map &&
                        $game_map.map_id==maps[source_id]
    if [255,258,259,260,261,262,263,266,227,228,229,230,231,232,233,234,235,236].include?(dest_id) &&
       !([255,258,259,260,261,262,263,266,227,228,229,230,231,232,233,234,235,236].include?(source_id))
      return false unless field_move_ready?(:DIVE,true)
    end
    # Upper Ever Grande: real Waterfall competency is required; the Insígnia da Chuva
    # alone is NOT enough. Other coastal crossings still rely on native Surf.
    if source_id==91 && [250,322].include?(dest_id)
      # All southern entrances must respect the waterfall field technique.
      # Exiting Victory Road is not subject to this rule.
      return false unless field_move_ready?(:WATERFALL,true)
    end
    if QA8_VICTORY_ROAD.cover?(dest_id) &&
       !QA8_VICTORY_ROAD.cover?(source_id) && !qa8_league_badges?
      pbMessage(_INTL("Victory Road exige as oito insígnias de Hoenn."))
      return false
    end
    if source_id==250 && dest_id==322 && !flags["wally_road_defeated"]
      pbMessage(_INTL("Wally espera você antes da saída de Victory Road."))
      return false
    end
    # Lock the cave only when ENTERING from another area. Never lock stairs
    # inside the cave or block a retreat from a partially migrated save.
    if SEAFLOOR_INTERIORS.cover?(dest_id) && !SEAFLOOR_INTERIORS.cover?(source_id)
      return false unless seafloor_entry_ready?
    end
    if (238..240).cover?(dest_id) && !(238..240).cover?(source_id) && !flags["sootopolis_crisis_started"]
      pbMessage(_INTL("Fale com Steven sobre a crise do clima em Sootopolis."))
      return false
    end
    if (241..248).cover?(dest_id) && !(241..248).cover?(source_id) && !flags["sky_pillar_task"]
      pbMessage(_INTL("Wallace ainda precisa abrir o caminho para Sky Pillar."))
      return false
    end
    # QA06: upper Sky Pillar floors require Wallace's permission.
    # Preserve escape paths for saves already inside the tower.
    if (243..248).cover?(dest_id) && !(243..248).cover?(source_id) &&
       !(flags["sky_pillar_task"] && flags["sky_pillar_open"])
      pbMessage(_INTL("Wallace precisa liberar a entrada de Sky Pillar."))
      return false
    end
    if dest_id==87 && !flags["crisis_resolved"]
      pbMessage(_INTL("O ginásio de Juan está fechado durante a crise do clima."))
      return false
    end
    if [250,251,252,322,93,100,94,95,96,97,98,99].include?(dest_id) && !rain_badge?
      pbMessage(_INTL("O caminho para a Liga exige a Insígnia da Chuva de Hoenn."))
      return false
    end
    if [93,100,94,95,96,97,98,99].include?(dest_id) &&
       (!flags["wally_road_defeated"] || !qa8_league_badges?)
      pbMessage(_INTL("A Liga exige as oito insígnias de Hoenn e a vitória sobre Wally em Victory Road."))
      return false
    end
    if (94..97).cover?(dest_id) && !qa9_elite_unlocked?(dest_id-94)
      pbMessage(_INTL("A Elite Four deve ser vencida na ordem: Sidney, Phoebe, Glacia e Drake."))
      return false
    end
    if dest_id==98 && !qa9_champion_unlocked?
      pbMessage(_INTL("Vença Sidney, Phoebe, Glacia e Drake antes do Campeão Wallace."))
      return false
    end
    if dest_id==99 && (!flags["champion_wallace_defeated"] || !qa9_champion_unlocked?)
      pbMessage(_INTL("Derrote Wallace para entrar no Hall of Fame."))
      return false
    end
    if SEAFLOOR_INTERIORS.cover?(source_id)
      x, y = SEAFLOOR_STAIR_LANDINGS.fetch(dest_id, {}).fetch([x, y], [x, y])
    end
    x, y = [14,25] if source_id == 229 && dest_id == 233 && [x,y] == [17,26]
    x, y = [8,15] if source_id == 231 && dest_id == 229 && [x,y] == [9,15]
    if [source_id, dest_id, x, y] == [87, 87, 13, 24]
      reset_sootopolis_ice unless rain_badge?
      y = 25
    elsif [source_id, dest_id, x, y] == [87, 87, 38, 24]
      y = 25
    elsif [source_id, dest_id, x, y] == [87, 83, 32, 35]
      reset_sootopolis_ice unless rain_badge?
      y = 36
    end
    y = 9 if [source_id, dest_id, x, y] == [91, 92, 9, 10] &&
             defined?(BlueRegionStart) && BlueRegionStart.hoenn_manifest&.fetch("ever_grande_south", nil) == 1
    if [source_id, dest_id, x, y] == [250, 251, 13, 8] ||
       [source_id, dest_id, x, y] == [251, 250, 15, 17] ||
       [source_id, dest_id, x, y] == [251, 252, 37, 30] ||
       [source_id, dest_id, x, y] == [252, 251, 35, 30]
      y += 1
    end
    x, y = VICTORY_ROAD_NORTH_LANDINGS.fetch([source_id, dest_id, x, y], [x, y])
    y = 7 if [source_id, dest_id, x, y] == [93, 322, 18, 6]
    # Land off the Hall registration tile so it remains an explicit step.
    x = 8 if [source_id, dest_id, x, y] == [98, 99, 9, 18]
    x, y = ORIGIN_STAIRS.fetch([source_id, dest_id, x, y], [x, y])
    # Land off the exterior door so it cannot immediately send the player back.
    x, y = [17, 15] if [source_id, dest_id, x, y] == [242, 241, 17, 14]
    x, y = [36, 7] if [source_id, dest_id, x, y] == [242, 152, 36, 6]
    if SKY_PILLAR_STAIRS.key?(source_id)
      landing = sky_pillar_stair_landing(dest_id, x, y)
      x, y = landing if landing
    end
    if source_id == 235 && dest_id == 236 && [x,y] == [11,8]
      # The original threshold is isolated from the installed chamber.
      return false unless seafloor_chamber_available?(maps[236])
      x, y = SEAFLOOR_CHAMBER_ARRIVAL
    end
    moved = stage9_transfer(source_id,dest_id,x,y)
    prepare_seafloor_chamber if moved && dest_id == 236
    flags.delete("rayquaza_postgame_left") if moved && source_id == 247 && dest_id == 248
    moved
  end

  ORIGIN_STAIRS = {
    [239,238,10,5] => [10,7],
    [239,240,11,5] => [11,7],
    [240,239,14,5] => [15,7]
  }.freeze

  SKY_PILLAR_STAIRS = {
    243 => [3, [12, 34]],
    244 => [3, [5, 12, 27, 34]],
    245 => [3, [5, 9, 13, 27, 31, 35]],
    246 => [3, [5, 9, 13, 27, 31, 35]],
    247 => [3, [5, 12, 27, 34]],
    248 => [20, [17, 52]]
  }.freeze

  def self.sky_pillar_stair_landing(map_key, x, y)
    row, columns = SKY_PILLAR_STAIRS[map_key]
    # Each reciprocal event stays on its visible stair. Spawn on the floor below it.
    [x, row + 1] if row == y && columns.include?(x)
  end

  SKY_PILLAR_CRACK_COLUMNS = [10, 32].freeze

  def self.sky_pillar_bike_floor?(map_id)
    flags = state
    flags && flags["sky_pillar_task"] && flags["sky_pillar_open"] && metadata.last[246] == map_id
  end

  def self.sky_pillar_crack?(map, x, y)
    y == 4 && SKY_PILLAR_CRACK_COLUMNS.include?(x) &&
      sky_pillar_bike_floor?(map.map_id) && map.data[x, y, 1] == 1351
  end

  module SkyPillarBikeMetadata
    def can_bicycle
      super || BlueHoennPilot.sky_pillar_bike_floor?(id)
    end
  end

  module SkyPillarCrackPassability
    def playerPassable?(x, y, direction, player = nil)
      return true if [4, 6].include?(direction) && BlueHoennPilot.sky_pillar_crack?(self, x, y)
      super
    end
  end

  module SkyPillarBikeMovement
    def moveto(x, y)
      @sky_pillar_runup = nil
      super
    end

    def update_command_new
      return super unless BlueHoennPilot.sky_pillar_bike_floor?($game_map.map_id)
      direction = Input.dir4
      riding = [4, 6].include?(direction) && $PokemonGlobal.bicycle &&
               BlueHoennPilot.hoenn_bike == :MACHBIKE &&
               !$PokemonGlobal.forced_movement? && !pbMapInterpreterRunning? &&
               !$game_temp.message_window_showing && !$game_temp.in_mini_update
      runup = riding && @moved_last_frame && @sky_pillar_runup&.first == direction ? @sky_pillar_runup.last : 0
      if BlueHoennPilot.sky_pillar_crack?($game_map, x, y) && (runup < 3 || move_speed < 6)
        @sky_pillar_runup = nil
        pbDismountBike
        pbSEPlay("Player fall")
        BlueHoennPilot.stage10_transfer(246, 245, x + 3, 5)
        return
      end

      old_x = x
      super
      @sky_pillar_runup = riding && x != old_x ? [direction, [runup + 1, 3].min] : nil
    end
  end

  SEAFLOOR_CHAMBER_ARRIVAL = [12,45].freeze
  SEAFLOOR_CHAMBER_EXIT = [11,45].freeze
  SEAFLOOR_CHAMBER_DOOR = "HN10_Warp_236_11_9".freeze
  SEAFLOOR_KYOGRE_EVENT = "HN10_Story_Kyogre".freeze
  SEAFLOOR_KYOGRE_APPROACH = [23,47].freeze

  def self.seafloor_chamber_available?(id)
    # Check the installed floor and reciprocal event before departing the
    # previous room. Terrain and event data on disk remain unchanged.
    chamber = $map_factory.getMapNoAdd(id)
    return false unless chamber
    required = [SEAFLOOR_CHAMBER_DOOR, SEAFLOOR_KYOGRE_EVENT]
    return false unless (required - chamber.events.values.map(&:name)).empty?
    [SEAFLOOR_CHAMBER_ARRIVAL, SEAFLOOR_CHAMBER_EXIT, SEAFLOOR_KYOGRE_APPROACH].all? do |at|
        chamber.valid?(*at) && chamber.passableStrict?(*at, 0, $game_player)
      end
  end

  def self.prepare_seafloor_chamber
    return unless state && qa6_at_map?(236)
    return unless seafloor_chamber_available?($game_map.map_id)
    $game_map.events.each_value do |event|
      case event.name
      when SEAFLOOR_CHAMBER_DOOR then event.moveto(*SEAFLOOR_CHAMBER_EXIT)
      when SEAFLOOR_KYOGRE_EVENT then event.moveto(*SEAFLOOR_KYOGRE_APPROACH)
      end
    end
    if $game_player.x == 11 && (8..10).cover?($game_player.y)
      $game_player.moveto(*SEAFLOOR_CHAMBER_ARRIVAL)
    end
  end

  def self.seafloor_rapids_retreat
    return false unless state && qa6_at_map?(233) && [$game_player.x, $game_player.y] == [14,25]
    return false unless pbConfirmMessage(_INTL("Voltar da margem ao salão anterior?"))
    stage10_transfer(233, 229, 11, 6)
  end

  def self.restore_seafloor_rocks(previous)
    room = seafloor_strength_room
    return unless room
    rocks = seafloor_boulders(room)
    player = [$game_player.x, $game_player.y]
    blocking = $game_map.events.values.select do |event|
      !event.through && event.name.start_with?("HN15_SeafloorRock_")
    end
    destinations = rocks.map { |event, origin| previous.fetch(event.name, origin) }
    if destinations.include?(player) ||
       blocking.any? { |event| event.at_coordinate?(*player) || destinations.include?([event.x, event.y]) }
      reset_seafloor_strength(room)
    else
      rocks.zip(destinations).each { |(event, _), point| event.moveto(*point) }
    end
  end

  def self.seafloor_east_exit
    flags = state
    return false unless flags && qa6_at_map?(236) && [$game_player.x, $game_player.y] == [27,47]
    unless flags["seafloor_archie_defeated"] && flags["kyogre_awakened"]
      pbMessage(_INTL("A passagem está fechada. Archie ainda está na caverna."))
      return false
    end
    maps = metadata.last
    x, y = 38, 27
    return false unless dive_link_open?(maps[149], maps[261], x, y) &&
                        $map_factory.getTerrainTag(maps[149], x, y).can_dive
    return false unless pbConfirmMessage(_INTL("Sair para a Rota 128 e seguir a Sootopolis?"))
    seafloor_vehicle_transfer(maps[149], x, y, 2, false)
  end

  def self.seafloor_archie
    flags=state
    return false unless flags && qa6_at_map?(236) && seafloor_story_ready? &&
                        $player&.party&.any?(&:able?)
    return true if flags["seafloor_archie_defeated"]
    return false unless pbConfirmMessage(_INTL("Archie: o poder de Kyogre será da Equipe Aqua! Vai me enfrentar?"))
    setBattleRule("canLose")
    unless TrainerBattle.start(:BLUE_HOENN_ARCHIE,"Archie",1026)
      $player.heal_party
      pbMessage(_INTL("Archie: volte quando estiver pronto para a revanche."))
      return false
    end
    flags["seafloor_archie_defeated"]=true
    pbMessage(_INTL("Archie recuou. O despertar de Kyogre está próximo."))
    true
  end

  def self.seafloor_awakening
    flags=state
    return false unless flags && qa6_at_map?(236) && seafloor_story_ready?
    return false unless $game_player && [$game_player.x, $game_player.y] == SEAFLOOR_KYOGRE_APPROACH
    return false if flags["kyogre_awakened"]
    unless flags["seafloor_archie_defeated"]
      pbMessage(_INTL("Kyogre ainda dorme. Archie está tentando despertá-lo."))
      return false
    end
    show_kyogre_awakening
    flags["kyogre_awakened"] = true
    true
  end

  def self.show_kyogre_awakening
    graphic = pbResolveBitmap("Graphics/Pokemon/Front/KYOGRE")
    if graphic
      sprite = IconSprite.new(Graphics.width / 2, Graphics.height / 2 + 24)
      sprite.setBitmap(graphic)
      sprite.ox = sprite.bitmap.width / 2
      sprite.oy = sprite.bitmap.height / 2
      sprite.z = 100
      16.times do |frame|
        sprite.y -= 2
        sprite.opacity = (frame + 1) * 255 / 16
        Graphics.update
        Input.update
        pbUpdateSceneMap
      end
    end
    Pokemon.play_cry(:KYOGRE)
    crisis_flash(88, 150, 224)
    pbMessage(_INTL("Kyogre despertou e deixou a caverna! Uma crise climática se espalha por Hoenn."))
  ensure
    sprite&.dispose
  end

  # QA06: all climate-story events are bound to their original Hoenn maps.
  def self.qa6_at_map?(source_id)
    _,map_ids=metadata
    $game_map && $game_map.map_id==map_ids[source_id]
  end

  # The storm is a map rendering effect. Do not write Game_Screen weather:
  # the battle engine and map encounter abilities also read that value.
  def self.crisis_storm_visible?
    flags=state
    flags && flags["sootopolis_crisis_started"] && !flags["crisis_resolved"] &&
      qa6_at_map?(83)
  end

  def self.crisis_flash(red, green, blue)
    return unless defined?(Color) && $game_screen && $game_screen.respond_to?(:start_flash)
    $game_screen.start_flash(Color.new(red,green,blue,138),18)
  end

  def self.sootopolis_ice_events
    $game_map.events.select { |_id, event| event.respond_to?(:name) && event.name.start_with?("HN_IMP2_Ice_") }
  end

  def self.sootopolis_ice_complete?
    ice = sootopolis_ice_events
    !ice.empty? && ice.keys.all? { |id| $game_self_switches[[$game_map.map_id,id,"A"]] }
  end

  def self.reset_sootopolis_ice
    sootopolis_ice_events.each_key do |id|
      %w[A B].each { |letter| $game_self_switches[[$game_map.map_id,id,letter]] = false }
    end
    $game_map.need_refresh = true
  end

  module SootopolisGymExit
    def move_generic(direction, *args)
      if direction == 2 && x == 10 && y == 27 && BlueHoennPilot.state &&
         BlueHoennPilot.qa6_at_map?(87) && !move_route_forcing && !pbMapInterpreterRunning? &&
         $game_map.events.values.any? { |event| event.name == "HN10_Warp_87_10_28" && event.x == 10 && event.y == 28 }
        return BlueHoennPilot.stage10_transfer(87, 83, 32, 35)
      end
      super
    end
  end

  def self.on_ice_cell?(event_id,x,y)
    state && qa6_at_map?(87) && $game_self_switches && $game_player &&
      $game_player.x==x && $game_player.y==y && $game_map.events[event_id]
  end

  def self.crack_ice(event_id,x,y)
    return false unless on_ice_cell?(event_id,x,y)
    $game_self_switches[[$game_map.map_id,event_id,"A"]]=true
    $game_map.need_refresh=true
    true
  end

  def self.fall_through_ice(event_id,x,y,landing_x)
    return false if rain_badge?
    return false unless on_ice_cell?(event_id,x,y) && landing_x==x+24
    return false unless $game_self_switches[[$game_map.map_id,event_id,"A"]]
    map_id=$game_map.map_id
    # The old per-cell basement rooms have no walkable link to the return ladder.
    pbFadeOutIn { BlueRegionTravel.move_to([map_id,34,25,2]) }
    $game_self_switches[[map_id,event_id,"B"]]=true
    $game_map.need_refresh=true
    true
  end

  module CrisisSprites
    def update
      super
      if BlueHoennPilot.crisis_storm_visible? && $game_screen.weather_type==:None
        unless @blue_hoenn_storm
          @blue_hoenn_storm=RPG::Weather.new(Spriteset_Map.viewport)
          @blue_hoenn_storm.fade_in(:Storm, 34, 1)
        end
        @blue_hoenn_storm.ox=($game_map.display_x / Game_Map::X_SUBPIXELS).round
        @blue_hoenn_storm.oy=($game_map.display_y / Game_Map::Y_SUBPIXELS).round
        @blue_hoenn_storm.update
      else
        blue_hoenn_dispose_storm
      end
    end

    def dispose
      blue_hoenn_dispose_storm
      super
    end

    private

    def blue_hoenn_dispose_storm
      @blue_hoenn_storm&.dispose
      @blue_hoenn_storm=nil
    end
  end

  def self.sootopolis_crisis
    flags=state
    return false unless flags && qa6_at_map?(83) &&
                         flags["groudon_awakened"] &&
                         flags["kyogre_awakened"] &&
                         flags["seafloor_archie_defeated"]
    return false if flags["crisis_resolved"]
    if flags["sootopolis_crisis_started"]
      return false unless flags["rayquaza_summoned"]
      show_sootopolis_resolution
      flags["crisis_resolved"] = true
      return true
    end
    show_sootopolis_crisis
    flags["sootopolis_crisis_started"] = true
    true
  end

  def self.show_sootopolis_crisis
    sprites = []
    [:GROUDON, :KYOGRE].each_with_index do |species, index|
      graphic = pbResolveBitmap("Graphics/Pokemon/Front/#{species}")
      next unless graphic
      x = (index == 0 ? 1 : 3) * Graphics.width / 4
      sprite = IconSprite.new(x, Graphics.height / 2)
      sprites << sprite
      sprite.setBitmap(graphic)
      sprite.ox = sprite.bitmap.width / 2
      sprite.oy = sprite.bitmap.height / 2
      sprite.z = 100
    end
    Pokemon.play_cry(:GROUDON)
    18.times do
      sprites.each { |sprite| sprite.x += sprite.x < Graphics.width / 2 ? 2 : -2 }
      Graphics.update
      Input.update
      pbUpdateSceneMap
    end
    Pokemon.play_cry(:KYOGRE)
    crisis_flash(150, 183, 227)
    pbMessage(_INTL("Steven: Groudon e Kyogre desequilibraram o clima! Procure Wallace na Cave of Origin."))
  ensure
    sprites&.each(&:dispose)
  end

  def self.origin_wallace_stage10
    flags=state
    return false unless flags && qa6_at_map?(240) && flags["sootopolis_crisis_started"]
    if flags["crisis_resolved"]
      pbMessage(_INTL("Wallace: Rayquaza trouxe a calma de volta a Sootopolis. Obrigado pela ajuda!"))
      return true
    end
    return true if flags["sky_pillar_task"]
    flags["sky_pillar_task"]=true
    pbMessage(_INTL("Wallace: Rayquaza pode deter a crise. Encontre-me em Sky Pillar!"))
    true
  end

  def self.sky_pillar_wallace
    flags=state
    return false unless flags && qa6_at_map?(241) && flags["sky_pillar_task"]
    return true if flags["sky_pillar_open"]
    flags["sky_pillar_open"]=true
    pbMessage(_INTL("Wallace: siga até o topo de Sky Pillar para alcançar Rayquaza."))
    true
  end

  def self.rayquaza_stage10
    flags=state
    return false unless flags && qa6_at_map?(248) &&
                         flags["sootopolis_crisis_started"] &&
                         flags["groudon_awakened"] &&
                         flags["kyogre_awakened"] &&
                         flags["sky_pillar_task"] &&
                         flags["sky_pillar_open"]
    if flags["rayquaza_summoned"]
      return flags["crisis_resolved"] ? rayquaza_postgame(flags) : false
    end
    return false if flags["crisis_resolved"]
    show_rayquaza_departure
    flags["rayquaza_summoned"] = true
    true
  end

  def self.rayquaza_postgame(flags)
    return false unless hoenn_hall_registered?(flags) && qa8_league_badges?
    return false if flags["rayquaza_postgame_caught"]
    if flags["rayquaza_postgame_left"]
      pbMessage(_INTL("Rayquaza deixou o platô. Desça para o andar anterior e volte para procurá-lo."))
      return false
    end
    return false unless $player && $player.able_pokemon_count > 0
    if pbBoxesFull?
      pbMessage(_INTL("Abra espaço na equipe ou no PC antes de enfrentar Rayquaza."))
      return false
    end
    return false unless pbConfirmMessage(_INTL("Rayquaza voltou ao topo. Quer enfrentá-lo?"))
    setBattleRule("canLose", "outcomeVar", -1)
    begin
      @rayquaza_postgame_battle = true
      outcome = WildBattle.start_core(:RAYQUAZA, 70)
    ensure
      @rayquaza_postgame_battle = false
    end
    if outcome == 4
      flags["rayquaza_postgame_caught"] = true
    elsif [1, 2, 3, 5].include?(outcome)
      flags["rayquaza_postgame_left"] = true
      pbMessage(_INTL("Rayquaza deixou o platô. Desça e volte para tentar encontrá-lo de novo."))
    end
    outcome == 4
  end
  private_class_method :rayquaza_postgame

  def self.rayquaza_postgame_battle?
    !!@rayquaza_postgame_battle
  end

  # The campaign still chooses the wild level. The authored summit encounter
  # keeps its species through both the generator and battle-team preparation.
  module PostgameWildSpecies
    def replacement(source, limit)
      species = source.species
      return source if species == :RAYQUAZA && BlueHoennPilot.rayquaza_postgame_battle?
      return source if BlueHoennPilot.eon_battle&.fetch(:species) == species ||
                       BlueHoennPilot.eon_pending_species?(species)
      super
    end
  end

  def self.crisis_actor(species, x, y)
    graphic = pbResolveBitmap("Graphics/Pokemon/Front/#{species}")
    return unless graphic
    sprite = IconSprite.new(x, y)
    sprite.setBitmap(graphic)
    sprite.ox = sprite.bitmap.width / 2
    sprite.oy = sprite.bitmap.height / 2
    sprite.z = 100
    sprite
  end

  def self.animate_crisis(frames)
    frames.times do |frame|
      yield frame
      Graphics.update
      Input.update
      pbUpdateSceneMap
    end
  end

  def self.show_rayquaza_departure
    rayquaza = crisis_actor(:RAYQUAZA, Graphics.width / 2, Graphics.height * 2 / 3)
    Pokemon.play_cry(:RAYQUAZA)
    animate_crisis(36) { |frame| rayquaza.y -= 2 + frame / 6 if rayquaza }
    pbMessage(_INTL("Rayquaza partiu em direção a Sootopolis! Volte à cidade."))
  ensure
    rayquaza&.dispose
  end

  def self.show_sootopolis_resolution
    width, height = Graphics.width, Graphics.height
    sprites = []
    groudon = crisis_actor(:GROUDON, width / 4, height * 2 / 3)
    sprites << groudon
    kyogre = crisis_actor(:KYOGRE, width * 3 / 4, height * 2 / 3)
    sprites << kyogre
    rayquaza = crisis_actor(:RAYQUAZA, width / 2, -64)
    sprites << rayquaza
    animate_crisis(28) { rayquaza.y += (height / 2 + 64) / 28.0 if rayquaza }
    Pokemon.play_cry(:RAYQUAZA)
    animate_crisis(30) do |frame|
      groudon.x -= 4 if groudon
      kyogre.x += 4 if kyogre
      rayquaza.y -= 5 if rayquaza
      sprites.compact.each { |sprite| sprite.opacity = 255 * (29 - frame) / 29 }
    end
    pbMessage(_INTL("Steven: Groudon e Kyogre se retiraram. A tempestade passou e Sootopolis está a salvo."))
  ensure
    sprites&.compact&.each(&:dispose)
  end

  def self.juan_tm
    flags=state
    return false unless flags && rain_badge?
    return false if flags["juan_tm_given"]
    give_move_tm("juan_tm_given",:WATERPULSE,[:TM03],
                 "Juan: receba a TM Water Pulse!")
  end

  def self.juan
    flags=state
    return false unless flags && $player && !$player.party.empty?
    if rain_badge?
      hm_given = waterfall_from_juan unless flags["hm_waterfall_received"]
      tm_given = juan_tm
      return hm_given || tm_given
    end
    unless flags["crisis_resolved"] && mind_badge?
      pbMessage(_INTL("Juan: a paz deve voltar a Sootopolis antes da nossa batalha."))
      return false
    end
    pbMessage(_INTL("Juan: uma batalha de Água definirá o destino da Insígnia da Chuva!"))
    setBattleRule("canLose")
    unless TrainerBattle.start(:BLUE_HOENN_JUAN,"Juan",1087)
      $player.heal_party if $player.respond_to?(:heal_party)
      return false
    end
    unless BlueRegions.award($PokemonGlobal.blue_regions,"HOENN","RAIN")
      pbMessage(_INTL("Não foi possível registrar a Insígnia da Chuva regional."))
      return false
    end
    flags["juan_defeated"]=true
    pbMessage(_INTL("Insígnia da Chuva de Hoenn conquistada! Waterfall está autorizado na região."))
    waterfall_from_juan
    juan_tm
    true
  end

  VICTORY_ROAD_NORTH_LANDINGS = {
    [251, 252, 12, 31] => [13, 31], [252, 251, 10, 31] => [11, 31],
    [251, 252, 26, 17] => [26, 18], [252, 251, 22, 21] => [23, 21],
    [251, 252, 50, 7] => [50, 8], [252, 251, 47, 7] => [48, 7],
    [251, 250, 27, 35] => [26, 35], [250, 251, 25, 26] => [26, 26],
    [250, 322, 18, 28] => [18, 29]
  }.freeze

  VICTORY_ROAD_PARKING = {
    "HN_QA4_strength_251_14_15" => [[15, 15], "h17_b1f_boulder_parked"],
    "HN_QA4_strength_251_25_31" => [[25, 32], "h17_b1f_south_boulder_parked"]
  }.freeze

  def self.restore_victory_road_boulder
    flags = state
    return unless flags && qa6_at_map?(251)
    $game_map.events.each_value do |event|
      at, flag = VICTORY_ROAD_PARKING[event.name]
      event.moveto(*at) if at && flags[flag] && !event.at_coordinate?(*at)
    end
  end

  # Existing decks, referenced by map key and the original tile rows.
  VICTORY_ROAD_DECKS = {
    250 => [[10..17, {28 => 461, 29 => 469}], [30..38, {30 => 461, 31 => 469}]],
    251 => [[28..33, {13 => 461, 14 => 469}]],
    252 => [[37..45, {23 => 461, 24 => 469}], [16..25, {24 => 461, 25 => 469}]]
  }.freeze

  module VictoryRoadSouthBridge
    def move_generic(direction, *args)
      return super unless (13..31).cover?(y) && (9..46).cover?(x) && BlueHoennPilot.state
      key = VICTORY_ROAD_DECKS.keys.find { |id| BlueHoennPilot.qa6_at_map?(id) }
      return super unless key
      deck = VICTORY_ROAD_DECKS[key].find do |columns, rows|
        rows.key?(y) && (columns.begin - 1..columns.end + 1).cover?(x)
      end
      return super unless deck
      columns, rows = deck
      on_deck = -> { rows[y] && columns.cover?(x) && $game_map.data[x, y, 2] == rows[y] }
      target = x + (direction == 4 ? -1 : direction == 6 ? 1 : 0)
      up_ramp = key == 252 && [x, y, direction] == [21, 25, 8] &&
                $game_map.data[21, 25, 2] == 429 && $game_map.data[21, 24, 2] == rows[24]
      boarding = up_ramp || (!columns.cover?(x) && columns.cover?(target) &&
                            $game_map.data[target, y, 2] == rows[y])
      elevated = $PokemonGlobal.bridge == 2 && on_deck.call
      return super unless boarding || elevated
      pbBridgeOn(2) if boarding
      super
    ensure
      pbBridgeOff if (boarding || elevated) && !on_deck.call
    end
  end

  def self.wally_victory_road
    flags=state
    return false unless flags && $player && !$player.party.empty?
    _, maps = metadata
    return false unless $game_map && $game_map.map_id == maps[250]
    return true if flags["wally_road_defeated"]
    unless qa8_league_badges?
      pbMessage(_INTL("Wally: conquiste as oito insígnias de Hoenn antes do desafio final!"))
      return false
    end
    pbMessage(_INTL("Wally: desta vez vou mostrar tudo que aprendi!"))
    setBattleRule("canLose")
    unless TrainerBattle.start(:BLUE_HOENN_WALLY,"Wally",1025)
      $player.heal_party if $player.respond_to?(:heal_party)
      return false
    end
    flags["wally_road_defeated"]=true
    pbMessage(_INTL("Wally: boa sorte na Liga Pokémon!"))
    true
  end

  LEAGUE_NORTH_CORRIDORS = {
    94 => [26, 14], 95 => [45, 14], 96 => [64, 14], 97 => [83, 35]
  }.freeze

  # Each Elite chamber has its north door in the disconnected eastern copy.
  # Display the matching threshold in the playable chamber.
  def self.prepare_elite_door(map)
    return unless map && state && LEAGUE_NORTH_CORRIDORS.keys.any? { |key| metadata.last[key] == map.map_id }
    tiles = map.data
    return unless tiles[8, 4, 0] == 1065 && tiles[8, 4, 1] == 0 &&
                  tiles[29, 4, 0] == 1065 && tiles[29, 4, 1] == 1067
    tiles[8, 4, 1] = tiles[29, 4, 1]
  end

  module EliteDoors
    def setup(map_id)
      super.tap { BlueHoennPilot.prepare_elite_door(self) }
    end
  end

  # Southern thresholds allow retreat even for legacy saves missing a badge.
  LEAGUE_ENTRY_RETREATS = {
    [7, 14] => [[100, 93, 11, 4]],
    [26, 14] => [[100, 94, 8, 5]],
    [45, 14] => [[100, 95, 8, 5]],
    [64, 14] => [[100, 96, 8, 5]],
    [83, 35] => [[100, 97, 8, 5]],
    [8, 15] => [[94, 100, 7, 5], [95, 100, 26, 5], [96, 100, 45, 5], [97, 100, 64, 5]],
    [8, 14] => [[98, 100, 83, 5]],
    [9, 18] => [[99, 98, 8, 5]]
  }.freeze

  module LeagueEntryMovement
    def move_generic(direction, *args)
      return super if move_route_forcing || pbMapInterpreterRunning?
      if direction == 8 && x == 8 && y == 5
        room = LEAGUE_NORTH_CORRIDORS.keys.find { |key| BlueHoennPilot.qa9_at_league_map?(key) }
        if room && $game_map.data[8, 4, 1] == 1067
          name = STAGE10_ELITE[room - 94][1]
          ready = room == 97 ? BlueHoennPilot.qa9_champion_unlocked? : BlueHoennPilot.qa9_elite_unlocked?(room - 93)
          unless ready
            pbMessage(_INTL("Vença {1} para abrir a passagem ao norte.", name))
            return false
          end
          return BlueHoennPilot.stage10_transfer(room, 100, *LEAGUE_NORTH_CORRIDORS.fetch(room))
        end
      end
      if direction == 2 && (exits = LEAGUE_ENTRY_RETREATS[[x, y]])
        exit = exits.find { |source, *_| BlueHoennPilot.qa9_at_league_map?(source) }
        return BlueHoennPilot.stage9_transfer(*exit) if exit && $game_map.data[x, y + 1, 0] == 385
      end
      super
    end
  end

  def self.elite_four(index)
    flags=state
    return false unless flags && index.is_a?(Integer) && (0..3).cover?(index) &&
                        $player && !$player.party.empty?
    return false unless qa9_at_league_map?(94 + index)
    kind,name,version,key=STAGE10_ELITE[index]
    completed="elite_#{key}_defeated"
    return false unless qa9_elite_unlocked?(index)
    return true if flags[completed]
    pbMessage(_INTL("{1}: mostre a força de seu time!",name))
    setBattleRule("canLose")
    unless TrainerBattle.start(kind,name,version)
      $player.heal_party if $player.respond_to?(:heal_party)
      return false
    end
    flags[completed]=true
    pbMessage(_INTL("{1}: você venceu! A porta ao norte leva à próxima sala.",name))
    true
  end

  def self.champion_wallace
    flags=state
    return false unless flags && $player && !$player.party.empty?
    return false unless qa9_at_league_map?(98) && qa9_champion_unlocked?
    return true if flags["champion_wallace_defeated"]
    pbMessage(_INTL("Wallace: você conquistou o direito de me desafiar!"))
    setBattleRule("canLose")
    unless TrainerBattle.start(:BLUE_HOENN_CHAMPION,"Wallace",1098)
      $player.heal_party if $player.respond_to?(:heal_party)
      return false
    end
    flags["hoenn_hall_team"] = $player.party.map(&:clone)
    flags["champion_wallace_defeated"]=true
    pbMessage(_INTL("Wallace: parabéns! Entre no Hall of Fame e registre sua vitória."))
    true
  end

  # QA10: only the authored Hall event on source Map99 may commit Hoenn's
  # League victory. Never award on Wallace battle, on a source warp or in a
  # different region; never write native Decades badges/switches.
  def self.qa10_hall_ready?
    flags=state
    return false unless flags && qa9_at_league_map?(99) &&
                        qa9_champion_unlocked? && flags["champion_wallace_defeated"]
    return false unless defined?(BlueRegions) &&
                        BlueRegions.respond_to?(:complete_league) &&
                        BlueRegions.respond_to?(:unlocked)
    region=$PokemonGlobal.blue_regions
    region.is_a?(Hash) && region["leagues"].is_a?(Array) &&
      BlueRegions.unlocked(region).include?("HOENN")
  end

  def self.hoenn_hall_registered?(flags)
    flags["hoenn_hall_of_fame"] && $PokemonGlobal.blue_regions.fetch("leagues", []).include?("HOENN")
  end
  private_class_method :hoenn_hall_registered?

  def self.qa10_postgame_status
    flags=state
    return false unless flags && flags["hoenn_hall_of_fame"] &&
                        qa9_champion_unlocked?
    region=$PokemonGlobal.blue_regions
    return false unless region.is_a?(Hash) && region["leagues"].is_a?(Array) &&
                        region["leagues"].include?("HOENN") &&
                        defined?(BlueRegions) &&
                        BlueRegions.respond_to?(:neighbors) &&
                        BlueRegions.respond_to?(:unlocked)
    _,maps=metadata
    return false unless $game_map &&
                        [maps[99],maps[322]].include?($game_map.map_id)
    neighbors=BlueRegions.neighbors("HOENN")
    unlocked=BlueRegions.unlocked(region)
    return false unless neighbors.is_a?(Array) &&
                        neighbors.sort==%w[JOHTO SINNOH] &&
                        neighbors.all?{|key| unlocked.include?(key)}
    title=localized(
      "Hoenn League complete. Travel by starting-town NPC is already free for installed regions.",
      "Liga de Hoenn concluída. A viagem pelo NPC das cidades iniciais é livre entre regiões instaladas.")
    destinations=neighbors.map do |key|
      name=key.capitalize
      if defined?(BlueRegionTravel) && BlueRegionTravel.respond_to?(:destination) &&
         BlueRegionTravel.destination(region,key)
        localized(
          "{1}: arrival point detected. Travel from this Hoenn pilot still needs validation.",
          "{1}: ponto de chegada detectado. A viagem a partir deste piloto ainda precisa ser validada.",name)
      else
        localized(
          "{1}: no verified arrival point in this installation.",
          "{1}: esta instalação não tem um ponto de chegada verificado.",name)
      end
    end
    pbMessage(([title]+destinations).join("\n"))
    true
  end

  # Reuse the game's champion animation without writing Decades' Hall record,
  # native Hall statistics or the main credits/title scene.
  if defined?(HallOfFame_Scene) && defined?(HallOfFameScreen)
    class RegionalHallScene < HallOfFame_Scene
      def saveHallEntry
        team = BlueHoennPilot.state["hoenn_hall_team"] || $player.party
        @hallEntry = team.filter_map do |pkmn|
          pkmn.clone if !pkmn.egg? || self.class::ALLOW_EGGS
        end
      end

      def writeWelcome
        overlay = @sprites["overlay"].bitmap
        overlay.clear
        pbDrawTextPositions(overlay, [[BlueHoennPilot.localized("Hoenn Hall of Fame","Hall da Fama de Hoenn"),
          Graphics.width/2, Graphics.height-68, :center, self.class::TEXT_BASE_COLOR,
          self.class::TEXT_SHADOW_COLOR]])
      end

      def writeTrainerData
        @sprites["msgwindow"] ||= pbCreateMessageWindow(@viewport)
        pbMessageDisplay(@sprites["msgwindow"],
                         BlueHoennPilot.localized("Congratulations, {1}! You won the Hoenn League.",
                           "Parabéns, {1}! Você conquistou a Liga de Hoenn.",$player.name) + "\\^")
      end
    end
  end

  def self.present_regional_hall
    return false unless defined?(RegionalHallScene) && $player && !$player.party.empty?
    pbFadeOutIn do
      HallOfFameScreen.new(RegionalHallScene.new).pbStartScreenEntry
      regional_credits
    end
    true
  end

  def self.regional_credits
    if $game_system && File.file?("Audio/BGM/BLUE_HOENN_HallCredits.ogg")
      previous_bgm=$game_system.getPlayingBGM
      pbBGMPlay("BLUE_HOENN_HallCredits")
      changed_bgm=true
    end
    viewport=Viewport.new(0,0,Graphics.width,Graphics.height)
    viewport.z=99999
    card=BitmapSprite.new(Graphics.width,Graphics.height,viewport)
    bitmap=card.bitmap
    pbSetSystemFont(bitmap)
    pages=[
      [localized("Hoenn League","Liga de Hoenn"),"Pokémon Blue: Dessastre Paradoxal"],
      [localized("Hoenn maps","Mapas de Hoenn"),"The Pokémon World Project","SocomSeal"],
      [localized("Game engine","Motor do jogo"),"Pokémon Essentials • mkxp-z","Pokémon © Nintendo / Game Freak"]
    ]
    fg=Color.new(248,248,248)
    shadow=Color.new(12,29,48)
    pages.each do |lines|
      bitmap.fill_rect(0,0,Graphics.width,Graphics.height,Color.new(12,29,48))
      y=(Graphics.height-lines.length*30)/2
      text=lines.each_with_index.map{|line,i| [line,Graphics.width/2,y+i*30,:center,fg,shadow]}
      text << [localized("Confirm: next   Cancel: return","Confirmar: avançar   Cancelar: voltar"),
               Graphics.width/2,Graphics.height-42,:center,fg,shadow]
      pbDrawTextPositions(bitmap,text)
      started=System.uptime
      loop do
        Graphics.update
        Input.update
        return if Input.trigger?(Input::BACK)
        break if Input.trigger?(Input::USE) || System.uptime-started>=4.0
      end
    end
  ensure
    card&.dispose
    viewport&.dispose
    if changed_bgm
      previous_bgm ? pbBGMPlay(previous_bgm) : pbBGMStop
    end
  end

  def self.hall_of_fame_stage10
    return false unless qa10_hall_ready?
    flags=state
    region=$PokemonGlobal.blue_regions
    # Old QA saves may have a local flag only. Reconcile it only after
    # validating every win, badges and the physical Hall map.
    unless region["leagues"].include?("HOENN")
      return false unless BlueRegions.complete_league(region,"HOENN")
    end
    if flags["hoenn_hall_of_fame"]
      if !flags["hoenn_hall_presentation_seen"] && defined?(RegionalHallScene) &&
         pbConfirmMessage(localized("Watch the Hoenn Hall of Fame presentation?",
                                    "Quer ver a apresentação do Hall da Fama de Hoenn?"))
        flags["hoenn_hall_presentation_seen"]=true if present_regional_hall
      end
      return qa10_postgame_status
    end
    flags["hoenn_hall_team"] ||= $player.party.map(&:clone) if $player
    flags["hoenn_hall_of_fame"]=true
    flags["hoenn_hall_presentation_seen"]=true if present_regional_hall
    pbMessage(_INTL("Hall of Fame de Hoenn: sua vitória foi registrada neste save regional!"))
    qa10_postgame_status
    # Credits and presentation in the full private copy are validated separately.
    true
  end


  def self.heal
    return unless state
    if $player.party.empty?
      pbMessage(_INTL("Enfermeira: Traga seus Pokémon quando precisar de atendimento."))
      return
    end
    # Also register Oldale as the respawn Pokémon Center, not only heal HP.
    pbSetPokemonCenter
    $player.heal_party
    jingle = File.file?("Audio/ME/BLUE_HOENN_Recovery.ogg") ? "BLUE_HOENN_Recovery" : "Pkmn healing"
    pbMEPlay(jingle)
    pbMessage(_INTL("Enfermeira: Seus Pokémon estão recuperados. Boa viagem!"))
  end


  # === TESTAR HOENN: private pilot only, never Decades or another region ===
  TEST_STOPS_FILE = "Data/blue-hoenn-test-stops.txt".freeze

  def self.test_tools?
    return false unless File.file?("Hoenn pilot.json") &&
                        File.file?(MARKER) && File.file?(TEST_STOPS_FILE)
    return false if File.symlink?(TEST_STOPS_FILE)
    return false unless $PokemonGlobal && $PokemonGlobal.blue_regions.is_a?(Hash) &&
                        $PokemonGlobal.blue_regions["current"] == "HOENN"
    return false unless $game_map && $game_player && $game_temp && $scene &&
                        $scene.respond_to?(:transfer_player)
    return false if $game_temp.in_battle || $game_temp.player_transferring ||
                    $game_temp.transition_processing
    true
  end

  # Source MapIDs from the original Emerald donor, not native Blue/Decades IDs.
  # The installer derives coordinates from ACTUAL tile passages, away from all
  # authored NPCs, doors, pickups and obstacles. Reject injected/foreign IDs.
  def self.test_stops
    return [] unless File.file?(TEST_STOPS_FILE) && !File.symlink?(TEST_STOPS_FILE)
    return @test_stops if @test_stops
    rows = File.readlines(TEST_STOPS_FILE, chomp: true, encoding: "UTF-8")
    return [] unless rows.shift == "BLUE_HOENN_TEST_STOPS_V1"
    _, mapped = metadata
    return [] unless rows.length == mapped.length && mapped.length == 199
    seen = {}
    stops = []
    rows.each do |line|
      parts = line.split("|", 6)
      return [] unless parts.length == 6 && !parts[5].strip.empty?
      values = parts[0,5].map { |value| Integer(value, 10) rescue nil }
      return [] unless values.all? { |value| value.is_a?(Integer) }
      source_id, native_id, x, y, direction = values
      return [] unless mapped[source_id] == native_id && !seen[source_id] &&
                       x >= 0 && y >= 0 && [2,4,6,8].include?(direction) &&
                       pbRgssExists?(sprintf("Data/Map%03d.rxdata", native_id))
      seen[source_id] = true
      stops << [source_id, native_id, x, y, direction, parts[5]]
    end
    return [] unless seen.keys.sort == mapped.keys.sort
    @test_stops = stops.sort_by { |row| row[0] }
  rescue IOError, SystemCallError, ArgumentError
    []
  end

  def self.test_number
    rows = test_stops
    return nil if rows.empty?
    params = ChooseNumberParams.new
    params.setRange(0, 999)
    params.setInitialValue(0)
    params.setCancelValue(0)
    answer = pbMessageChooseNumber(_INTL("Digite o MapID ORIGINAL de Hoenn ou o ID remapeado (0 cancela)."), params)
    return nil if !answer || answer == 0
    rows.find { |row| row[0] == answer || row[1] == answer }
  end

  def self.test_search
    return nil unless respond_to?(:pbEnterText, true)
    word = pbEnterText(_INTL("Buscar mapa pelo nome ou número"), 0, 32)
    return nil unless word.is_a?(String) && !word.strip.empty?
    matches = test_stops.select do |row|
      row[0].to_s == word.strip || row[1].to_s == word.strip ||
        row[5].downcase.include?(word.strip.downcase)
    end
    if matches.empty?
      pbMessage(_INTL("Nenhum mapa de Hoenn corresponde a essa busca."))
      return nil
    end
    test_page_menu(matches, _INTL("Resultados para: {1}", word.strip))
  end

  def self.test_page_menu(rows, title = "Mapas de Hoenn")
    return nil if rows.empty?
    page = 0
    page_size = 7
    loop do
      pages = (rows.length + page_size - 1) / page_size
      portion = rows.slice(page * page_size, page_size)
      options = portion.map { |r| "#{r[0]} · #{r[5]}" }
      options += [_INTL("◀ Página anterior"), _INTL("Próxima página ▶"), _INTL("Voltar")]
      selection = pbMessage(_INTL("{1} ({2}/{3})", title, page + 1, pages), options, -1)
      return nil if !selection || selection < 0 || selection >= options.length ||
                    selection == portion.length + 2
      return portion[selection] if selection < portion.length
      page = (page + (selection == portion.length ? -1 : 1)) % pages
    end
  end

  def self.test_group
    rows = test_stops
    groups = [
      [1, 49], [50, 99], [100, 149],
      [150, 199], [200, 249], [250, 322]
    ]
    options = groups.map do |first, last|
      count = rows.count { |row| (first..last).cover?(row[0]) }
      "#{first}–#{last} (#{count} mapas)"
    end
    options << _INTL("Voltar")
    selection = pbMessage(_INTL("Selecione uma faixa de MapIDs originais."), options, -1)
    return nil unless selection && selection >= 0 && selection < groups.length
    first, last = groups[selection]
    test_page_menu(rows.select { |row| (first..last).cover?(row[0]) },
                   "Mapas #{first}–#{last}")
  end

  # Does NOT modify story flags, badges, money, Pokémon, League progress or
  # region state; test warps are intentionally outside the official campaign.
  def self.test_teleport(row)
    return false unless test_tools? && row.is_a?(Array) && row.length == 6
    allowed = test_stops.find { |entry| entry[0] == row[0] }
    return false unless allowed == row
    unless defined?(BlueRegionTravel) && BlueRegionTravel.respond_to?(:move_to)
      pbMessage(_INTL("Motor de transferência do Blue não disponível."))
      return false
    end
    if $player.nil? || $player.party.none? { |pokemon| !pokemon.egg? }
      pbMessage(_INTL("Escolha primeiro um Pokémon inicial antes dos teleportes de teste."))
      return false
    end
    source_id, native_id, x, y, direction, label = allowed
    return false unless pbConfirmMessage(
      _INTL("Teste: ir para {1} (mapa original {2})? Isso ignora bloqueios da história; salve em slot de teste.", label, source_id)
    )
    before = [$game_map.map_id, $game_player.x, $game_player.y,
              $game_player.direction]
    begin
      pbFadeOutIn { BlueRegionTravel.move_to([native_id,x,y,direction]) }
      @test_return_point = before
      pbMessage(_INTL("Teleporte de QA: {1}. Nenhuma insígnia ou missão foi concedida.", label))
      true
    rescue StandardError => error
      begin
        if $game_map.map_id != before[0]
          pbFadeOutIn { BlueRegionTravel.move_to(before) }
        end
      rescue StandardError
        # Never hide the original transfer error or grant progress as fallback.
      end
      pbMessage(_INTL("Falha no teleporte de Hoenn: {1}", error.message))
      false
    end
  end

  def self.test_return
    return false unless test_tools? && @test_return_point
    point = @test_return_point.dup
    _, mapped = metadata
    return false unless mapped.value?(point[0])
    begin
      old = [$game_map.map_id, $game_player.x, $game_player.y,
             $game_player.direction]
      pbFadeOutIn { BlueRegionTravel.move_to(point) }
      @test_return_point = old
      true
    rescue StandardError => error
      pbMessage(_INTL("Não foi possível voltar ao mapa de origem: {1}", error.message))
      false
    end
  end

  def self.test_menu
    return false unless test_tools?
    stops = test_stops
    if stops.length != 199
      pbMessage(_INTL("Catálogo de 199 mapas de Hoenn ausente ou inválido. Execute TESTAR_HOENN.bat novamente."))
      return false
    end
    loop do
      _, mapped = metadata
      original = mapped.key($game_map.map_id)
      choices = [
        _INTL("Lista completa (199 mapas)"),
        _INTL("Escolher faixa de MapIDs"),
        _INTL("Pesquisar nome do mapa"),
        _INTL("Digitar MapID (original/Blue)"),
        _INTL("Voltar ao mapa anterior"),
        _INTL("Sair")
      ]
      pos = original ? original.to_s : "?"
      choice = pbMessage(_INTL("Testar Hoenn — mapa atual: {1}. Teleporte não conclui eventos.", pos), choices, -1)
      break if !choice || choice < 0 || choice == 5
      selected = case choice
                 when 0 then test_page_menu(stops)
                 when 1 then test_group
                 when 2 then test_search
                 when 3 then test_number
                 when 4 then test_return; nil
                 end
      test_teleport(selected) if selected
    end
    true
  end

  module MeteorFallsCompilerMaps
    def compile_trainer_events(*args)
      maps = BlueRegionStart.hoenn_ready_manifest&.fetch("maps") if defined?(BlueRegionStart)
      return super unless maps && maps["191"] && maps["192"]

      # The engine's event migration may rewrite the paired Meteor Falls doors.
      # Keep the installed maps byte-for-byte so the audited path and its receipt survive.
      originals = %w[191 192].to_h do |source|
        path = sprintf("Data/Map%03d.rxdata", maps.fetch(source))
        [path, File.binread(path)]
      end
      begin
        super
      ensure
        originals.each do |path, contents|
          next if File.file?(path) && File.binread(path) == contents
          temp = path + ".blue-hoenn-compile"
          begin
            File.binwrite(temp, contents)
            File.rename(temp, path)
          ensure
            File.delete(temp) if File.file?(temp)
          end
        end
      end
    end
  end

  module LoadCurrentMaps
    def load_map
      previous_map = $map_factory.map
      previous_boulders = nil
      if BlueHoennPilot.state && defined?(BlueRegionStart) &&
         BlueRegionStart.hoenn_manifest&.fetch("seafloor_obstacles", nil) == 1
        maps = BlueHoennPilot.metadata.last
        if BlueHoennPilot::SEAFLOOR_STRENGTH_LANDINGS.keys.any? { |key| maps[key] == previous_map.map_id }
          previous_boulders = previous_map.events.values.select { |event| event.name.start_with?("HN_QA4_strength_") }
                                          .to_h { |event| [event.name, [event.x, event.y]] }
        end
      end
      reload_hoenn_map { super }.tap do
        BlueHoennPilot.prepare_elite_door($game_map)
        if previous_boulders && !previous_map.equal?($game_map)
          BlueHoennPilot.restore_seafloor_rocks(previous_boulders)
        end
        if BlueHoennPilot.state && defined?(BlueRegionStart) &&
           BlueRegionStart.hoenn_manifest&.fetch("seafloor_entry", nil) == 1
          BlueHoennPilot.repair_seafloor_strength_save
          BlueHoennPilot.prepare_seafloor_chamber
          _, maps = BlueHoennPilot.metadata
          key = BlueHoennPilot::SEAFLOOR_STAIR_LANDINGS.keys.find { |source| maps[source] == $game_map.map_id }
          landing = BlueHoennPilot::SEAFLOOR_STAIR_LANDINGS.fetch(key, {})[[$game_player.x, $game_player.y]]
          $game_player.moveto(*landing) if landing
        end
        if BlueHoennPilot.state
          maps = BlueHoennPilot.metadata.last
          floor = BlueHoennPilot::SKY_PILLAR_STAIRS.keys.find { |key| maps[key] == $game_map.map_id }
          landing = BlueHoennPilot.sky_pillar_stair_landing(floor, $game_player.x, $game_player.y)
          $game_player.moveto(*landing) if landing
          if $game_map.map_id == maps[87]
            if (29..39).cover?($game_player.x) && (8..23).cover?($game_player.y)
              $game_player.moveto(34, 25)
            elsif [$game_player.x, $game_player.y] == [10, 28]
              $game_player.moveto(10, 27)
            end
          end
          if ($game_map.map_id == maps[250] && [$game_player.x, $game_player.y] == [15, 17]) ||
             ($game_map.map_id == maps[251] && [[13, 8], [35, 30]].include?([$game_player.x, $game_player.y])) ||
             ($game_map.map_id == maps[252] && [$game_player.x, $game_player.y] == [37, 30])
            $game_player.moveto($game_player.x, $game_player.y + 1)
          end
          if BlueHoennPilot.sky_pillar_crack?($game_map, $game_player.x, $game_player.y)
            $game_player.moveto($game_player.x + 3, 4)
          end
        end
      end
    end

    private

    def reload_hoenn_map
      progress = BlueHoennPilot.state
      return yield unless progress
      presentation = progress["presentation_revision"] != 1 && File.file?("Audio/ME/BLUE_HOENN_Recovery.ogg")
      currents = progress["h14_currents_revision"] != 1 && defined?(BlueRegionStart) &&
                 BlueRegionStart.hoenn_manifest&.fetch("coast_currents", nil) == 1
      ship = progress["h14_ship_revision"] != 1 && defined?(BlueRegionStart) &&
             BlueRegionStart.hoenn_manifest&.fetch("abandoned_ship", nil) == 1
      map_id = $map_factory.map.map_id
      maps = BlueHoennPilot.metadata.last
      seafloor = [maps[227], maps[266]].include?(map_id) &&
                 progress["h15_seafloor_entry_revision"] != 1 && defined?(BlueRegionStart) &&
                 BlueRegionStart.hoenn_manifest&.fetch("seafloor_entry", nil) == 1
      crisis = [maps[83], maps[236], maps[238], maps[239], maps[240]].include?(map_id) &&
               progress["h15_sootopolis_revision"] != 1 && defined?(BlueRegionStart) &&
               BlueRegionStart.hoenn_manifest&.fetch("sootopolis_h15", nil) == 1
      obstacles = [maps[228], maps[229], maps[232], maps[233]].include?(map_id) &&
                  progress["h15_seafloor_obstacles_revision"] != 1 && defined?(BlueRegionStart) &&
                  BlueRegionStart.hoenn_manifest&.fetch("seafloor_obstacles", nil) == 1
      pillar = [maps[241], maps[243]].include?(map_id) &&
               progress["h16_pillar_entry_revision"] != 1 && defined?(BlueRegionStart) &&
               BlueRegionStart.hoenn_manifest&.fetch("sky_pillar_entry", nil) == 1
      gym_trainers = maps[87] == map_id && progress["h16_sootopolis_trainers_revision"] != 1 &&
                     defined?(BlueRegionStart) &&
                     BlueRegionStart.hoenn_manifest&.fetch("sootopolis_gym_trainers", nil) == 1
      ever_grande = [maps[92], maps[250]].include?(map_id) &&
                    ((progress["h17_ever_grande_map_revision"] || {})[map_id] != 1) &&
                    defined?(BlueRegionStart) && BlueRegionStart.hoenn_manifest&.fetch("ever_grande_south", nil) == 1
      b1f = maps[251] == map_id && progress["h17_b1f_revision"] != 1 &&
            defined?(BlueRegionStart) && BlueRegionStart.hoenn_manifest&.fetch("victory_road_b1f", nil) == 1
      b2f = maps[252] == map_id && progress["h17_b2f_revision"] != 1 &&
            defined?(BlueRegionStart) && BlueRegionStart.hoenn_manifest&.fetch("victory_road_b2f", nil) == 1
      road_fields = maps[252] == map_id && progress["h17_road_field_revision"] != 1 &&
                    defined?(BlueRegionStart) && BlueRegionStart.hoenn_manifest&.fetch("victory_road_field_moves", nil) == 1
      meteor_steven = maps[192] == map_id && progress["h18_meteor_steven_revision"] != 1 &&
                      defined?(BlueRegionStart) && BlueRegionStart.hoenn_manifest&.fetch("meteor_falls_steven", nil) == 1
      return yield unless presentation || currents || ship || seafloor || crisis || obstacles ||
                          pillar || gym_trainers || ever_grande || b1f || b2f || road_fields || meteor_steven
      prior_flag = $PokemonGlobal.safesave
      littleroot = $map_factory.map.map_id == BlueHoennPilot.metadata[1][7]
      x, y = $game_player.x, $game_player.y
      old_ground = presentation && littleroot && $map_factory.map.data[x, y, 1] == 0
      old_b1f_rocks = b1f && $map_factory.map.events.values.filter_map do |event|
        [event.name, [event.x, event.y]] if event.name.start_with?("HN_QA4_strength_251_")
      end.to_h
      begin
        # Saves include cached map events and audio. Use the engine's safe
        # reload path once so they pick up the current map files.
        $PokemonGlobal.safesave = true
        yield.tap do
          if old_ground && !$game_map.passableStrict?(x, y, 0, $game_player)
            positions = [[x, y-1], [x+1, y], [x, y+1], [x-1, y],
                         [x, y-2], [x+2, y], [x, y+2], [x-2, y]]
            safe = positions.find do |px, py|
              $game_map.passableStrict?(px, py, 0, $game_player) &&
                $game_map.events.values.none? { |event| event.at_coordinate?(px, py) && !event.through }
            end
            $game_player.moveto(*(safe || [5, 9]))
          end
          progress["presentation_revision"] = 1 if presentation
          progress["h14_currents_revision"] = 1 if currents
          progress["h14_ship_revision"] = 1 if ship
          progress["h15_seafloor_entry_revision"] = 1 if seafloor
          if crisis
            arrival = ORIGIN_STAIRS.find { |(_, target, px, py), _| maps[target] == map_id && [px,py] == [x,y] }
            $game_player.moveto(*arrival.last) if arrival
            progress["h15_sootopolis_revision"] = 1
          end
          if obstacles
            $game_player.moveto(14, 25) if map_id == maps[233] && x == 17 && (26..27).cover?(y)
            progress["h15_seafloor_obstacles_revision"] = 1
          end
          progress["h17_b2f_revision"] = 1 if b2f
          progress["h17_road_field_revision"] = 1 if road_fields
          if meteor_steven
            $game_player.moveto(22, 28) if [x, y] == [22, 27]
            progress["h18_meteor_steven_revision"] = 1
          end
          if b1f
            $game_map.events.each_value do |event|
              at = old_b1f_rocks[event.name]
              next unless at
              if event.name == "HN_QA4_strength_251_14_15" && at[0] == 14 && (16..18).cover?(at[1])
                at = [14, 15]
                $game_player.moveto(14, 14) if [x,y] == at
              end
              event.moveto(*at)
            end
            progress["h17_b1f_revision"] = 1
          end
          if ever_grande
            $game_player.moveto(x, y - 1) if (map_id == maps[92] && [x,y] == [9,10]) ||
                                             (map_id == maps[250] && [x,y] == [21,44])
            (progress["h17_ever_grande_map_revision"] ||= {})[map_id] = 1
          end
          if gym_trainers
            # Free a save standing where one of the new trainers was added.
            case [x, y]
            when [33, 24] then $game_player.moveto(34, 24)
            when [37, 26] then $game_player.moveto(37, 25)
            end
            progress["h16_sootopolis_trainers_revision"] = 1
          end
          if pillar
            if map_id == maps[243] && [8, 30].include?(x) && (15..16).cover?(y)
              $game_player.moveto(x, 14)
            elsif map_id == maps[241] && [x, y] == [14, 6]
              $game_player.moveto(14, 7)
            elsif map_id == maps[241] && [x, y] == [17, 14]
              $game_player.moveto(17, 15)
            end
            progress["h16_pillar_entry_revision"] = 1
          end
        end
      ensure
        $PokemonGlobal.safesave = prior_flag
      end
    end
  end

  module ConnectedMapDisplay
    def display_x=(value)
      return @display_x = value if blue_hoenn_neighbor_display?
      return super unless blue_hoenn_opening_scroll?(:x, value)
      @display_x = value
      $map_factory.setMapsInRange
    end

    def display_y=(value)
      return @display_y = value if blue_hoenn_neighbor_display?
      return super unless blue_hoenn_opening_scroll?(:y, value)
      @display_y = value
      $map_factory.setMapsInRange
    end

    private

    def blue_hoenn_neighbor_display?
      # Offsets place neighboring maps in the same world coordinate system.
      return false if !$game_map || equal?($game_map)
      maps = BlueHoennPilot.metadata[1]
      maps.value?(map_id) && maps.value?($game_map.map_id)
    end

    def blue_hoenn_opening_scroll?(axis, value)
      return false unless equal?($game_map) && $map_factory && metadata&.snap_edges
      sizes = [width, height]
      screen = [Graphics.width.to_f / Game_Map::TILE_WIDTH,
                Graphics.height.to_f / Game_Map::TILE_HEIGHT]
      a = axis == :x ? 0 : 1
      b = 1 - a
      origin = axis == :x ? value.to_f / Game_Map::REAL_RES_X : value.to_f / Game_Map::REAL_RES_Y
      return false if origin >= 0 && origin + screen[a] <= sizes[a]
      maps = BlueHoennPilot.metadata[1]
      opening = maps.values_at(7, 101, 12, 102, 103)
      return false unless opening.include?(map_id)
      lateral = axis == :x ? @display_y.to_f / Game_Map::REAL_RES_Y : @display_x.to_f / Game_Map::REAL_RES_X
      return false if lateral < 0 || lateral + screen[b] > sizes[b]
      # Borrow space only from a connected opening map that covers the whole
      # visible edge. At a corner or short connection, retain the normal clamp.
      MapFactoryHelper.eachConnectionForMap(map_id) do |first, ax, ay, second, bx, by|
        other, offset = if first == map_id
                          [second, [ax - bx, ay - by]]
                        else
                          [first, [bx - ax, by - ay]]
                        end
        next unless opening.include?(other)
        dims = MapFactoryHelper.getMapDims(other)
        next if lateral < offset[b] || lateral + screen[b] > offset[b] + dims[b]
        if origin < 0
          return true if offset[a] + dims[a] == 0 && origin >= offset[a]
        elsif offset[a] == sizes[a] && origin + screen[a] <= offset[a] + dims[a]
          return true
        end
      end
      false
    end
  end

  module Music
    private

    def pbGetTrainerBattleBGM(trainers)
      return super unless BlueHoennPilot.state
      return $PokemonGlobal.nextBattleBGM.clone if $PokemonGlobal.nextBattleBGM
      types = Array(trainers).map(&:trainer_type)
      blue_hoenn_battle_audio(types) || super
    end

    def pbGetTrainerBattleBGMFromType(type)
      return super unless BlueHoennPilot.state
      return $PokemonGlobal.nextBattleBGM.clone if $PokemonGlobal.nextBattleBGM
      blue_hoenn_battle_audio([type]) || super
    end

    def pbGetTrainerVictoryBGM(trainers)
      return super unless BlueHoennPilot.state
      return $PokemonGlobal.nextBattleVictoryBGM.clone if $PokemonGlobal.nextBattleVictoryBGM
      types = Array(trainers).map(&:trainer_type)
      blue_hoenn_battle_audio(types, victory: true) || super
    end

    def blue_hoenn_battle_audio(types, victory: false)
      label = case types.map(&:to_s).join(" ")
              when /BLUE_HOENN_CHAMPION/ then victory ? "ChampionVictory" : "Champion"
              when /BLUE_HOENN_ELITE/ then victory ? "GymVictory" : "Elite"
              when /BLUE_HOENN_(ROXANNE|BRAWLY|WATTSON|FLANNERY|NORMAN|WINONA|TATE_LIZA|JUAN)/ then victory ? "GymVictory" : "GymBattle"
              when /BLUE_HOENN_(ARCHIE|MAXIE)/ then victory ? "TeamVictory" : "TeamLeader"
              when /BLUE_HOENN_(AQUA|MAGMA|TABITHA|SHELLY|MATT)/ then victory ? "TeamVictory" : "TeamGrunt"
              when /RIVAL1|BLUE_HOENN_WALLY/ then victory ? "TrainerVictory" : "Rival"
              else victory ? "TrainerVictory" : "Trainer"
              end
      name = "BLUE_HOENN_#{label}"
      return nil unless File.file?("Audio/BGM/#{name}.ogg")
      pbResolveAudioFile(victory ? "../../Audio/BGM/#{name}" : name)
    end

    def pbGetWildBattleBGM(*args)
      if BlueHoennPilot.state && !$PokemonGlobal.nextBattleBGM &&
         File.file?("Audio/BGM/#{BlueHoennPilot::WILD_THEME}.ogg")
        return pbResolveAudioFile(BlueHoennPilot::WILD_THEME)
      end
      super
    end

    def pbGetWildVictoryBGM(*args)
      if BlueHoennPilot.state && !$PokemonGlobal.nextBattleVictoryBGM &&
         File.file?("Audio/BGM/#{BlueHoennPilot::VICTORY_THEME}.ogg")
        return pbResolveAudioFile("../../Audio/BGM/" + BlueHoennPilot::VICTORY_THEME)
      end
      super
    end
  end

  module Start
    def select_and_prepare
      # In the MAIN Decades/Kanto/Hoenn installation the real title picker
      # and BlueRegionStart choose the region. This legacy start override is
      # permitted ONLY inside the independent Hoenn QA copy.
      return super unless @new_game && $PokemonGlobal &&
        File.file?("Hoenn pilot.json") && File.file?(BlueHoennPilot::MARKER)
      start, = BlueHoennPilot.metadata
      $PokemonGlobal.blue_regions = BlueRegions.new_state("HOENN")
      $PokemonGlobal.blue_regions["hoenn_pilot"] = { "profile_pending" => true }
      BlueStory.choose_mode(:story)
      BlueCampaign.begin_journey(false)
      $PokemonGlobal.blue_traditional_starters = true
      $PokemonGlobal.blue_campaign_departure = false
      pbChangePlayer(1)
      $game_player.refresh_charset if $game_player.respond_to?(:refresh_charset)
      $game_player.transparent = false
      $data_system.start_map_id, $data_system.start_x, $data_system.start_y = start
    end
  end

  BlueRegionStart.singleton_class.prepend(Start)
  EventHandlers.add(:on_frame_update, :blue_hoenn_hide_starter_balls, proc do
    next unless BlueHoennPilot.starter && $map_factory
    route_id = BlueHoennPilot.metadata[1][101]
    route = $map_factory.maps.find { |map| map.map_id == route_id }
    BlueHoennPilot.hide_starter_balls(route)
  end)
  EventHandlers.add(:on_map_or_spriteset_change, :blue_hoenn_rusturf,
                    proc { |_scene, _changed| BlueHoennPilot.refresh_rusturf_events })
  EventHandlers.add(:on_player_step_taken, :blue_hoenn_lavaridge_steam,
                    proc { BlueHoennPilot.clear_lavaridge_steam_landing })
  EventHandlers.add(:on_map_or_spriteset_change, :blue_hoenn_victory_road_boulder,
                    proc { |_scene, _changed| BlueHoennPilot.restore_victory_road_boulder })
  EventHandlers.add(:on_map_or_spriteset_change, :blue_hoenn_meteor_falls,
                    proc { |_scene, _changed| BlueHoennPilot.refresh_meteor_falls })
  EventHandlers.add(:on_map_or_spriteset_change, :blue_hoenn_mauville_gym_entrance,
                    proc { |_scene, _changed| BlueHoennPilot.clear_mauville_gym_door })
  EventHandlers.add(:on_map_or_spriteset_change, :blue_hoenn_dewford_light,
                    proc { |_scene, _changed| BlueHoennPilot.refresh_dewford_light })
  EventHandlers.add(:on_map_or_spriteset_change, :blue_hoenn_h11,
                    proc { |_scene, _changed| BlueHoennPilot.refresh_h11_events })
  EventHandlers.add(:on_map_or_spriteset_change, :blue_hoenn_lilycove,
                    proc { |_scene, _changed| BlueHoennPilot.refresh_lilycove_rival })
  EventHandlers.add(:on_map_or_spriteset_change, :blue_hoenn_pyre_story,
                    proc { |_scene, _changed| BlueHoennPilot.refresh_pyre_story })
  EventHandlers.add(:on_map_or_spriteset_change, :blue_hoenn_mossdeep_story,
                    proc { |_scene, _changed| BlueHoennPilot.refresh_mossdeep_space })
  EventHandlers.add(:on_map_or_spriteset_change, :blue_hoenn_aqua_hideout,
                    proc { |_scene, _changed| BlueHoennPilot.refresh_aqua_hideout })
  EventHandlers.add(:on_enter_map, :blue_hoenn_eon_route,
                    proc { |old_map| BlueHoennPilot.eon_route_entry(old_map) })
  EventHandlers.add(:on_wild_species_chosen, :blue_hoenn_eon_encounter,
                    proc { |encounter| BlueHoennPilot.choose_eon_encounter(encounter) })
  EventHandlers.add(:on_calling_wild_battle, :blue_hoenn_eon_battle,
                    proc { |pokemon, handled| BlueHoennPilot.eon_wild_battle(pokemon, handled) })
  EventHandlers.add(:on_enter_map, :blue_hoenn_music, proc do |_old_map|
    Object.prepend(Music) unless Object.ancestors.include?(Music)
  end)
end

if defined?(Game_Event)
  module BlueHoennFortreeGateInteraction
    def over_trigger?
      return false if name.start_with?("HN11_WinonaGate_")
      super
    end
  end
  Game_Event.prepend(BlueHoennFortreeGateInteraction)
end

if defined?(PokemonRegionMapScreen)
  module BlueHoennFlyScreen
    def pbStartFlyScreen
      return BlueHoennPilot.h11_fly_menu if BlueHoennPilot.state
      super
    end
  end
  PokemonRegionMapScreen.prepend(BlueHoennFlyScreen)
end

# Essentials walks and breeds the currently selected Day Care. Keep the
# ordinary and other regions' instances untouched in the same save.
if defined?(PokemonGlobalMetadata) && defined?(DayCare)
  module BlueHoennDayCareMetadata
    def day_care
      region = respond_to?(:blue_regions) ? blue_regions : nil
      return super unless region.is_a?(Hash) && region["current"] == "HOENN"
      @blue_hoenn_day_care ||= begin
        care = DayCare.new
        care.gain_exp = true
        care.share_egg_moves = false
        care
      end
    end
  end
  PokemonGlobalMetadata.prepend(BlueHoennDayCareMetadata)
end

if defined?(DayCare::EggGenerator) && DayCare::EggGenerator.respond_to?(:generate_basic_egg) &&
   DayCare::EggGenerator.method(:generate_basic_egg).arity == 2
  DayCare::EggGenerator.singleton_class.prepend(BlueHoennPilot::DayCareEggCompatibility)
end

if defined?(Game_Player)
  Game_Player.prepend(BlueHoennPilot::Route111DesertMovement)
  Game_Player.prepend(BlueHoennPilot::BikeMovement)
  Game_Player.prepend(BlueHoennPilot::SkyPillarBikeMovement)
  Game_Player.prepend(BlueHoennPilot::SootopolisGymExit)
  Game_Player.prepend(BlueHoennPilot::LeagueEntryMovement)
  Game_Player.prepend(BlueHoennPilot::VictoryRoadSouthBridge)
  GameData::MapMetadata.prepend(BlueHoennPilot::SkyPillarBikeMetadata)
  Game_Player.prepend(BlueHoennPilot::CoastalCurrentMovement)
  Game_Player.prepend(BlueHoennPilot::SeafloorCurrentMovement)
end
PBAnimation.prepend(BlueHoennPilot::BattleAnimationTiming) if defined?(PBAnimation)
GameData::Item.singleton_class.prepend(BlueHoennPilot::BikeIcons) if defined?(Game_Player)
if defined?(Game_Map)
  Game_Map.prepend(BlueHoennPilot::CyclingRoadPassability)
  Game_Map.prepend(BlueHoennPilot::SkyPillarCrackPassability)
  Game_Map.prepend(BlueHoennPilot::EliteDoors)
  Game_Map.prepend(BlueHoennPilot::ConnectedMapDisplay)
end
if defined?(BlueStory)
  BlueStory.singleton_class.prepend(BlueHoennPilot::PostgameWildSpecies)
end
Game_Temp.attr_accessor(:hoenn_roamer_encounter) if defined?(Game_Temp)
Game.singleton_class.prepend(BlueHoennPilot::LoadCurrentMaps) if defined?(Game)
if defined?(Compiler) && Compiler.respond_to?(:compile_trainer_events, true)
  Compiler.singleton_class.prepend(BlueHoennPilot::MeteorFallsCompilerMaps)
end

if defined?(Spriteset_Global)
  Spriteset_Global.prepend(BlueHoennPilot::CrisisSprites)
end

if defined?(MenuHandlers)
  MenuHandlers.add(:pause_menu, :blue_hoenn_seafloor_reset, {
    "name" => _INTL("Repor pedras"),
    "order" => 55,
    "condition" => proc { |_menu| BlueHoennPilot.seafloor_reset_available? },
    "effect" => proc do |menu|
      menu.pbHideMenu
      room = BlueHoennPilot.seafloor_strength_room
      reset = room && pbConfirmMessage(_INTL("Repor as pedras e voltar à entrada deste salão?")) &&
              BlueHoennPilot.reset_seafloor_strength(room)
      menu.pbShowMenu unless reset
      !!reset
    end
  })

  MenuHandlers.add(:pause_menu, :blue_hoenn_pokenav, {
    "name" => _INTL("PokéNav"),
    "order" => 54,
    "condition" => proc { |_menu| BlueHoennPilot.pokenav_available? },
    "effect" => proc do |menu|
      menu.pbHideMenu
      BlueHoennPilot.pokenav
      menu.pbShowMenu
      false
    end
  })

  # The teleport debug tool remains exclusive to the isolated test copy.
  MenuHandlers.add(:pause_menu, :blue_hoenn_test_teleport, {
    "name" => _INTL("Testar Hoenn · Teleporte"),
    "order" => 72,
    "condition" => proc { |_menu| BlueHoennPilot.test_tools? },
    "effect" => proc do |menu|
      menu.pbHideMenu
      BlueHoennPilot.test_menu
      menu.pbShowMenu
      false
    end
  })
end

PokemonMapFactory.prepend(BlueHoennPilot::StoryBorderGates) if defined?(PokemonMapFactory)
