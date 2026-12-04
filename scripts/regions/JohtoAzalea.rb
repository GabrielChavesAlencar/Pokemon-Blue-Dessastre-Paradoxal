# Johto phase 06/16 -- Azalea / Slowpoke Well / Bugsy story only.
# Not loaded in native Decades or Kanto. These handlers become available
# only when the isolated Johto pilot installs reviewed RMXP maps and PBS.
module BlueJohtoAzalea
  REGION = "JOHTO".freeze
  BADGE = "HIVE".freeze
  PREVIOUS_BADGE = "ZEPHYR".freeze
  READY_FILE = "Data/blue-johto-azalea-ready.txt".freeze
  READY_VALUE = "BLUE_JOHTO_AZALEA_V1_READY".freeze
  GRUNT_TYPE = :BLUE_JOHTO_ROCKET_GRUNT
  EXECUTIVE_TYPE = :BLUE_JOHTO_ROCKET_PROTON
  BUGSY_TYPE = :BLUE_JOHTO_BUGSY
  RIVAL_TYPE = :BLUE_JOHTO_AZALEA_RIVAL
  GRUNT_VERSIONS = [0, 1].freeze
  MART_STOCK = [:POKEBALL, :POTION, :SUPERPOTION, :ANTIDOTE, :PARALYZEHEAL,
                :AWAKENING, :REPEL, :ESCAPEROPE].freeze
  BUGSY_TM_CANDIDATES = [:TM89, :TM089, :TM60, :TM060].freeze

  def self.record
    return nil unless defined?(BlueJohtoPilot)
    BlueJohtoPilot.regional_state
  end

  def self.progress
    return nil unless record
    BlueJohtoPilot.progress
  end

  def self.earned?(key)
    state = record
    return false unless state && defined?(BlueRegions)
    BlueRegions.local_achievements(state, REGION).include?(key)
  end

  def self.hive_earned?
    earned?(BADGE)
  end

  def self.trainers_ready?
    File.file?(READY_FILE) && !File.symlink?(READY_FILE) &&
      [READY_VALUE, READY_VALUE + "\n", READY_VALUE + "\r\n"].include?(
        File.binread(READY_FILE, READY_VALUE.bytesize + 3)) &&
      defined?(TrainerBattle) && TrainerBattle.respond_to?(:start)
  rescue IOError, SystemCallError
    false
  end

  def self.registered_item(key)
    return nil unless defined?(GameData::Item) && GameData::Item.respond_to?(:try_get)
    GameData::Item.try_get(key)
  end

  # Use the existing service and save/healing functions, never touch parties
  # or item bags belonging to a player currently in another region.
  def self.center_clerk
    return false unless progress
    BlueJohtoPilot.heal
  end

  def self.mart
    return false unless progress
    stock = MART_STOCK.select { |key| registered_item(key) }
    return false if stock.empty?
    pbPokemonMart(stock)
    true
  end

  def self.claim_kurt_ball
    flags = progress
    return false unless flags && flags["slowpoke_well_cleared"] == true && !flags["azalea_kurt_fast_ball"]
    return false unless registered_item(:FASTBALL)
    unless pbReceiveItem(:FASTBALL)
      pbMessage(_INTL("Kurt: Deixe espaço na Bolsa e volte para pegar a Fast Ball."))
      return false
    end
    flags["azalea_kurt_fast_ball"] = true
    true
  end

  def self.claim_bugsy_tm
    flags = progress
    return false unless flags && hive_earned? && !flags["azalea_bugsy_u_turn"]
    item = BUGSY_TM_CANDIDATES.find do |key|
      entry = registered_item(key)
      entry && entry.respond_to?(:move) && entry.move == :UTURN
    end
    return false unless item
    unless pbReceiveItem(item)
      pbMessage(_INTL("Bugsy: Deixe espaço na Bolsa e volte para receber a TM de U-turn."))
      return false
    end
    flags["azalea_bugsy_u_turn"] = true
    true
  end

  def self.arrive
    flags = progress
    return false unless flags
    unless earned?(PREVIOUS_BADGE)
      pbMessage(_INTL("Azalea fica depois de Violet. Conquiste a Zephyr Badge primeiro."))
      return false
    end
    if flags["azalea_visited"]
      pbMessage(_INTL("Azalea Town: Kurt e o Poco Slowpoke esperam por voce."))
      return false
    end
    flags["azalea_visited"] = true
    pbMessage(_INTL("Bem-vindo a Azalea Town! Alguns Slowpoke desapareceram perto do poco."))
    true
  end

  def self.kurt
    flags = progress
    return false unless flags
    unless earned?(PREVIOUS_BADGE)
      pbMessage(_INTL("Kurt: Converse comigo quando terminar seu desafio em Violet."))
      return false
    end
    arrive unless flags["azalea_visited"]
    if flags["slowpoke_well_cleared"] == true
      if flags["azalea_kurt_thanked"]
        pbMessage(_INTL("Kurt: Obrigado por ajudar os Slowpoke!"))
        claim_kurt_ball
        return false
      end
      flags["azalea_kurt_thanked"] = true
      pbMessage(_INTL("Kurt: Você salvou os Slowpoke! Volte sempre a Azalea."))
      claim_kurt_ball
      return true
    end
    if flags["azalea_kurt_met"] == true
      pbMessage(_INTL("Kurt: A Equipe Rocket ainda esta no Poco Slowpoke."))
      return false
    end
    flags["azalea_kurt_met"] = true
    pbMessage(_INTL("Kurt: A Equipe Rocket esta machucando os Slowpoke. Preciso de ajuda!"))
    true
  end

  def self.move_in_authored_well(source, target, x, y, direction)
    return false unless progress && $game_map && $game_map.map_id == source
    return false unless defined?(BlueRegionTravel) && BlueRegionTravel.respond_to?(:move_to)
    return false unless [source, target, x, y, direction].all? { |n| n.is_a?(Integer) } &&
                        source != target && (1..999).cover?(target) &&
                        x >= 0 && y >= 0 && [2, 4, 6, 8].include?(direction)
    pbFadeOutIn { BlueRegionTravel.move_to([target, x, y, direction]) }
    $game_map && $game_map.map_id == target
  end

  def self.enter_authored_well(source, target, x, y, direction)
    flags = progress
    return false unless flags && $game_map && $game_map.map_id == source
    unless earned?(PREVIOUS_BADGE) && flags["azalea_kurt_met"] == true
      pbMessage(_INTL("Fale com Kurt e conquiste a Insígnia Zephyr antes de entrar no poço."))
      return false
    end
    return false unless move_in_authored_well(source, target, x, y, direction)
    well_entrance unless flags["azalea_well_entered"] == true || flags["slowpoke_well_cleared"] == true
    true
  end

  def self.descend_authored_well(source, target, x, y, direction)
    flags = progress
    return false unless flags && $game_map && $game_map.map_id == source
    unless flags["slowpoke_well_cleared"] == true ||
           (flags["azalea_well_entered"] == true && grunt_defeated?(0))
      pbMessage(_INTL("Um Rocket está bloqueando o caminho para o fundo do poço."))
      return false
    end
    move_in_authored_well(source, target, x, y, direction)
  end

  def self.well_entrance
    flags = progress
    return false unless flags
    unless earned?(PREVIOUS_BADGE) && flags["azalea_kurt_met"] == true
      pbMessage(_INTL("Fale com Kurt e conquiste a Zephyr Badge antes de entrar no poco."))
      return false
    end
    if flags["slowpoke_well_cleared"] == true
      pbMessage(_INTL("Os Slowpoke estao em seguranca. A Equipe Rocket recuou."))
      return false
    end
    return false if flags["azalea_well_entered"] == true
    flags["azalea_well_entered"] = true
    pbMessage(_INTL("Poco Slowpoke: derrote os Rockets para proteger os Pokemon!"))
    true
  end

  def self.grunt_history(flags)
    return [] unless flags.key?("slowpoke_grunts")
    rows = flags["slowpoke_grunts"]
    return nil unless rows.is_a?(Array) && rows.length <= GRUNT_VERSIONS.length &&
                      rows.all? { |n| n.is_a?(Integer) } &&
                      rows == GRUNT_VERSIONS.take(rows.length)
    rows
  end

  def self.grunt_defeated?(number)
    flags = progress
    history = flags && grunt_history(flags)
    number.is_a?(Integer) && history && history.include?(number)
  end

  def self.rocket_grunt(number)
    flags = progress
    return false unless flags
    return false unless number.is_a?(Integer) && GRUNT_VERSIONS.include?(number)
    history = grunt_history(flags)
    return false unless history
    unless earned?(PREVIOUS_BADGE) && flags["azalea_kurt_met"] == true &&
           flags["azalea_well_entered"] == true
      pbMessage(_INTL("A missao no Poco Slowpoke ainda nao foi iniciada."))
      return false
    end
    if flags["slowpoke_well_cleared"] == true || grunt_defeated?(number)
      pbMessage(_INTL("Rocket: Minha missao aqui acabou."))
      return false
    end
    # Explicit order means a later Rocket cannot be skipped via another event.
    if number > 0 && !grunt_defeated?(number - 1)
      pbMessage(_INTL("O caminho ainda esta bloqueado por outro Rocket."))
      return false
    end
    unless trainers_ready?
      pbMessage(_INTL("Os treinadores Rocket ainda nao estao instalados no piloto."))
      return false
    end
    won = TrainerBattle.start(GRUNT_TYPE, "Rocket", number)
    return false unless won == true
    flags["slowpoke_grunts"] = history + [number]
    pbMessage(_INTL("Rocket: Nao esperava perder!"))
    true
  end

  def self.rocket_executive
    flags = progress
    return false unless flags
    if flags["slowpoke_well_cleared"] == true
      pbMessage(_INTL("Os Rockets foram expulsos de Azalea."))
      return false
    end
    unless earned?(PREVIOUS_BADGE) && flags["azalea_kurt_met"] == true &&
           flags["azalea_well_entered"] == true && GRUNT_VERSIONS.all? { |number| grunt_defeated?(number) }
      pbMessage(_INTL("Derrote primeiro todos os Rockets do Poco Slowpoke."))
      return false
    end
    unless trainers_ready?
      pbMessage(_INTL("O comandante Rocket ainda nao foi instalado no piloto."))
      return false
    end
    won = TrainerBattle.start(EXECUTIVE_TYPE, "Proton", 0)
    return false unless won == true
    flags["slowpoke_well_cleared"] = true
    pbMessage(_INTL("Proton: A Equipe Rocket vai voltar!"))
    true
  end

  def self.bugsy
    state = record
    flags = progress
    return false unless state && flags
    if hive_earned?
      pbMessage(_INTL("Bugsy: Você já conquistou a Insígnia Hive!"))
      claim_bugsy_tm
      return false
    end
    unless earned?(PREVIOUS_BADGE) && flags["slowpoke_well_cleared"] == true
      pbMessage(_INTL("Bugsy: Ajude primeiro os Slowpoke e conclua Violet."))
      return false
    end
    unless trainers_ready?
      pbMessage(_INTL("A equipe de Bugsy ainda nao esta instalada no piloto de Johto."))
      return false
    end
    version = (defined?(BlueStory) && BlueStory.respond_to?(:stage) && BlueStory.stage == 3) ? 1 : 0
    won = TrainerBattle.start(BUGSY_TYPE, "Bugsy", version)
    return false unless won == true
    unless defined?(BlueRegions) && BlueRegions.award(state, REGION, BADGE) == true
      pbMessage(_INTL("Nao foi possivel registrar a Hive Badge. Verifique o save regional."))
      return false
    end
    flags["azalea_bugsy_defeated"] = true
    pbMessage(_INTL("Bugsy: Parabéns! Esta é a Insígnia Hive de Johto."))
    claim_bugsy_tm
    true
  end

  # Battle after the gym, at the Ilex Forest access point. No new PBS content
  # is inferred from the map pack: three custom rival versions must be compiled.
  def self.azalea_rival
    flags = progress
    return false unless flags
    unless hive_earned? && BlueJohtoPilot.starter
      pbMessage(_INTL("O rival aguarda sua vitoria no Ginasio de Azalea."))
      return false
    end
    if flags["azalea_rival_defeated"]
      pbMessage(_INTL("Rival: Ainda vou me tornar mais forte!"))
      return false
    end
    unless trainers_ready?
      pbMessage(_INTL("As equipes do rival de Azalea ainda nao estao prontas."))
      return false
    end
    won = TrainerBattle.start(RIVAL_TYPE, "Rival", BlueJohtoPilot.rival_version)
    return false unless won == true
    flags["azalea_rival_defeated"] = true
    pbMessage(_INTL("Rival: Vou treinar e te encontrar novamente!"))
    true
  end

  def self.cut_allowed?(tool_ready = false)
    state = record
    return false unless state && defined?(BlueRegions)
    # No HM is handed out here. The existing field move implementation
    # verifies both the regional HIVE badge and actual tool availability.
    BlueRegions.field_access(state, REGION, "CUT", tool_ready) == :allowed
  end
end
