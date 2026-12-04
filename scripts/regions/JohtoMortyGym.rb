# Original lamp puzzle and Morty only; no water, movement or other region patches.
module BlueJohtoMortyGym
  MORTY = :BLUE_JOHTO_LEADER_MORTY_AUTHORED
  SHADOW_BALL = [:TM30, :TM030, :TM114].freeze
  CHECKPOINT = "JH_MORTY_AUTHORED_CHECKPOINT".freeze
  STORY_FLAGS = %w[ecruteak_visited burned_tower_rival_defeated burned_tower_beasts_awakened
                   dance_theater_rocket_defeated ecruteak_surf_rewarded].freeze

  def self.context(map_id)
    return nil unless defined?(BlueJohtoEcruteak) && $game_map && $game_map.map_id == map_id
    BlueJohtoEcruteak.progress
  end

  def self.story_ready?(flags)
    flags && BlueJohtoEcruteak.earned?("PLAIN") &&
      STORY_FLAGS.all? { |key| flags[key] == true }
  end

  def self.guide(map_id)
    return false unless context(map_id)
    pbMessage(_INTL("Guia: Siga as luzes até Morty. Um passo no escuro leva você de volta à entrada."))
    true
  end

  def self.return_to_start(map_id, x, y)
    flags = context(map_id)
    return false unless flags && $game_player && x.is_a?(Integer) && y.is_a?(Integer) &&
                        x >= 0 && y >= 0
    flags.delete("ecruteak_morty_lamp_path") unless flags["ecruteak_morty_defeated"] == true
    pbMessage(_INTL("Você pisou fora da trilha iluminada e voltou à entrada."))
    $game_player.moveto(x, y)
    true
  end

  def self.finish_path(map_id)
    flags = context(map_id)
    return false unless story_ready?(flags) && $game_player
    checkpoints = $game_map.events.values.select { |event| event.name == CHECKPOINT }
    return false unless checkpoints.size == 1 &&
                        [$game_player.x, $game_player.y] == [checkpoints[0].x, checkpoints[0].y]
    flags["ecruteak_morty_lamp_path"] = true
    true
  end

  def self.tm(flags)
    return false unless BlueJohtoEcruteak.fog_earned? && !flags["ecruteak_shadow_ball_received"]
    return false unless defined?(GameData::Item) && GameData::Item.respond_to?(:try_get)
    tm = SHADOW_BALL.find do |key|
      entry = GameData::Item.try_get(key)
      entry && entry.respond_to?(:move) && entry.move == :SHADOWBALL
    end
    return false unless tm
    unless pbReceiveItem(tm) == true
      pbMessage(_INTL("Morty: Sua TM fica reservada. Volte com espaço na Bolsa."))
      return false
    end
    flags["ecruteak_shadow_ball_received"] = true
    true
  end

  def self.battle(map_id)
    flags = context(map_id)
    return false unless flags
    if BlueJohtoEcruteak.fog_earned?
      return tm(flags)
    end
    unless story_ready?(flags) && flags["ecruteak_morty_lamp_path"] == true
      pbMessage(_INTL("Morty: Conclua a Torre Queimada, ajude no teatro e atravesse a trilha iluminada."))
      return false
    end
    version = (defined?(BlueStory) && BlueStory.respond_to?(:stage) && BlueStory.stage == 3) ? 1 : 0
    unless defined?(GameData::Trainer) && GameData::Trainer.respond_to?(:exists?) &&
           GameData::Trainer.exists?(MORTY, "Morty", version) &&
           defined?(TrainerBattle) && TrainerBattle.respond_to?(:start) && $player &&
           $player.party.any? { |p| p && p.respond_to?(:able?) && p.able? }
      pbMessage(_INTL("Morty: Volte com sua equipe pronta para o desafio."))
      return false
    end
    return false if $DEBUG && defined?(Input::CTRL) && Input.press?(Input::CTRL)
    return false unless pbConfirmMessage(_INTL("Desafiar Morty?"))
    return false unless TrainerBattle.start(MORTY, "Morty", version) == true && context(map_id).equal?(flags)
    return false unless defined?(BlueRegions) &&
                        BlueRegions.award(BlueJohtoEcruteak.record, "JOHTO", "FOG") == true
    flags["ecruteak_morty_defeated"] = true
    pbMessage(_INTL("Morty: Você ganhou a Insígnia Fog de Johto. Com o golpe e a ferramenta adequados, pode usar Surf na água."))
    tm(flags)
    true
  end
end
