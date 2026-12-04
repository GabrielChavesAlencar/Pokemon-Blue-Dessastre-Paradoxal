# KA17 initial crisis only. No state here can re-enable Lumiose or the generator.
module BlueKalosPowerPlant
  READY_FILE = "Data/blue-kalos-power-plant-ready.txt".freeze
  READY_VALUE = "BLUE_KALOS_POWER_PLANT_V1_READY".freeze
  PASS = "r13_power_plant_pass".freeze
  PASS_ROCK = [2602, "KALOS_POWER_PASS_ROCK", 18, 9].freeze
  TRAINERS = {
    bridge: [:BLUE_KALOS_POWER_FLARE_M, 0, "r13_power_flare_won"],
    entrance: [:BLUE_KALOS_POWER_FLARE_M, 1, "power_plant_entrance_won"],
    corridor: [:BLUE_KALOS_POWER_FLARE_F, 2, "power_plant_corridor_won"]
  }.freeze

  def self.flags
    return nil unless defined?(BlueKalosCoumarineGym) && BlueKalosCoumarineGym.plant_open?
    BlueKalosCoumarineGym.flags
  end

  def self.ready?
    File.file?(READY_FILE) && !File.symlink?(READY_FILE) &&
      File.read(READY_FILE).strip == READY_VALUE
  rescue IOError, SystemCallError
    false
  end

  def self.access_open?
    local = flags
    !!(local && ready? && local[TRAINERS[:bridge][2]] == true && local[PASS] == true)
  end

  def self.access_blocked
    return unless flags
    pbMessage(_INTL("A porta da usina exige o Passe da Usina. Procure com a Equipe Flare nas Terras Áridas."))
  end

  def self.hall_open?
    local = flags
    !!(local && access_open? && local[TRAINERS[:entrance][2]] == true)
  end

  def self.hall_blocked
    return unless flags
    pbMessage(_INTL("O recruta na portaria está bloqueando o acesso à próxima ala."))
  end

  def self.north_sign
    return unless flags
    pbMessage(_INTL("A usina fica no trecho sul das Terras Áridas. Para voltar a Coumarine, siga ao norte."))
  end

  def self.lumiose_sign
    return unless flags
    pbMessage(_INTL("Via de Lumiose interditada. A energia ainda não foi restabelecida."))
  end

  def self.pass_rock_contact?(map, actor)
    return false unless map && $game_map.equal?(map) && map.respond_to?(:events) &&
                        actor && $game_player.equal?(actor) && actor.respond_to?(:pbFacingEvent)
    events = map.events
    return false unless events.is_a?(Hash)
    id, name, x, y = PASS_ROCK
    rock = events[id]
    !!(rock && rock.id == id && rock.map_id == map.map_id && rock.name == name &&
       [rock.x, rock.y] == [x, y] && actor.pbFacingEvent(true).equal?(rock))
  end

  def self.recover_pass
    local = flags
    return false unless local && ready? && local[TRAINERS[:bridge][2]] == true
    return false if local[PASS] == true
    return false unless pass_rock_contact?($game_map, $game_player)
    # Regional story permission; no fabricated item in the shared bag/PBS.
    # Record before the message yields so the same rock cannot claim twice.
    local[PASS] = true
    pbMessage(_INTL("Você achou o Passe da Usina atrás da rocha."))
    true
  end

  def self.crisis_phase
    local = flags
    return :unavailable unless local
    return :entry_corridor_secured if local[TRAINERS[:corridor][2]] == true && hall_open?
    return :entry_corridor_contested if hall_open?
    return :lobby_contested if access_open?
    :power_cut
  end

  def self.crisis_panel
    return unless flags
    text = crisis_phase == :entry_corridor_secured ?
      _INTL("Ala de acesso liberada. Os geradores continuam sem sinal. A sala principal está trancada.") :
      _INTL("Energia desviada. A Equipe Flare ainda bloqueia a ala.")
    pbMessage(text)
  end

  def self.battle(key)
    local = flags
    info = TRAINERS[key]
    return false unless local && info && ready?
    kind, version, achievement = info
    return false if local[achievement] == true
    return false if key == :entrance && !access_open?
    return false if key == :corridor && !hall_open?
    return false unless defined?(TrainerBattle) && TrainerBattle.respond_to?(:start_core) &&
                        defined?(BattleCreationHelperMethods) &&
                        BattleCreationHelperMethods.respond_to?(:skip_battle?) &&
                        BlueKalosOpening.has_partner? && $game_temp &&
                        $game_temp.battle_rules.empty? && !BattleCreationHelperMethods.skip_battle?
    setBattleRule("single", "nopartner", "cannotLose", "outcome", -1)
    begin
      outcome = TrainerBattle.start_core(kind, "Recruta", version)
    rescue StandardError
      $game_temp.clear_battle_rules
      raise
    end
    return false unless outcome == 1 && flags.equal?(local)
    local[achievement] = true
    if key == :bridge
      pbMessage(_INTL("Recruta: Meu passe caiu atrás daquela rocha perto da ponte!"))
    end
    true
  end
end
