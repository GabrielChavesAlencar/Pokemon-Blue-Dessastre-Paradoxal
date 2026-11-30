# J17.2: five real native fights. A completed streak is only a receipt.
module BlueJohtoKimonoChallenges
  KEY = "ecruteak_kimono_challenges_authored_v1".freeze
  PREFIX = "JH_J17_KIMONO_BATTLE_".freeze
  TRAINER = :BLUE_JOHTO_KIMONO_AUTHORED
  ORDER = ["Zuki", "Naoko", "Miki", "Sayo", "Kuni"].freeze

  def self.register(theater, actors)
    return false unless defined?(BlueJohtoKimonoInvite) && BlueJohtoKimonoInvite.theater_map?(theater) &&
                        defined?(pbRgssExists?) && pbRgssExists?(format("Data/Map%03d.rxdata", theater)) &&
                        defined?(EventHandlers) && EventHandlers.respond_to?(:add)
    return false unless actors.is_a?(Array) && actors.size == ORDER.size && actors.all? { |pair|
      pair.is_a?(Array) && pair.size == 2 && pair[0].is_a?(Integer) && pair[0].positive? &&
        BlueJohtoKimonoInvite.point?(pair[1], 2)
    }
    return false unless actors.map(&:first).uniq.size == ORDER.size && actors.map(&:last).uniq.size == ORDER.size
    proposal = [theater, actors.map { |id, pos| [id, pos.dup.freeze].freeze }.freeze].freeze
    return @binding == proposal if @binding
    @binding = proposal
    EventHandlers.add(:on_map_or_spriteset_change, :blue_johto_kimono_challengers,
                      proc { |_scene, _changed| sync })
    EventHandlers.add(:on_step_taken, :blue_johto_kimono_stage_after_invite,
                      proc { |actor| sync if actor.equal?($game_player) && theater_here? })
    true
  end

  def self.active?
    !!(@binding && BlueJohtoKimonoInvite.invited?)
  end

  def self.theater_here?
    !!(@binding && $game_map && $game_map.map_id == @binding[0])
  end

  def self.flags
    return nil unless active?
    data = BlueJohtoKimonoInvite.flags
    data if data.is_a?(Hash)
  end

  def self.receipt(local)
    return nil unless local
    return {} unless local.key?(KEY)
    data = local[KEY]
    return nil unless data.is_a?(Hash) && data.keys.sort_by(&:to_s) == ["tier", "wins"] &&
                      ["normal", "master"].include?(data["tier"]) && data["wins"].is_a?(Integer) &&
                      (1..ORDER.size).cover?(data["wins"])
    data
  end

  def self.same?(local, data)
    return false unless flags.equal?(local)
    check = receipt(local)
    check && (data.empty? ? check.empty? : check.equal?(data))
  end

  def self.complete?
    data = receipt(flags)
    !!(data && data["wins"] == ORDER.size)
  end

  def self.completion_tier
    data = receipt(flags)
    data["tier"].dup if data && data["wins"] == ORDER.size
  end

  def self.actor(index)
    return nil unless theater_here?
    id, position = @binding[1][index]
    ev = $game_map.events[id]
    ev if ev && ev.respond_to?(:name) && ev.name == PREFIX + ORDER[index] && [ev.x, ev.y] == position
  end

  def self.facing?(ev)
    return false unless ev && $game_player
    offset = {2 => [0, 1], 4 => [-1, 0], 6 => [1, 0], 8 => [0, -1]}[$game_player.direction]
    offset && [$game_player.x + offset[0], $game_player.y + offset[1]] == [ev.x, ev.y]
  end

  def self.sync
    return false unless theater_here? && $game_self_switches && $game_player
    visible = !!receipt(flags)
    stage = ORDER.each_index.map { |i| actor(i) }
    return false unless stage.all?
    stage.each do |ev|
      # If acceptance and the next movement coincide with an actor's
      # upcoming tile, wait until the player is off the tile before making it solid.
      key = [$game_map.map_id, ev.id, "A"]
      currently = !!$game_self_switches[key]
      next if visible && !currently && [$game_player.x, $game_player.y] == [ev.x, ev.y]
      next if visible == currently
      $game_self_switches[key] = visible
      ev.refresh if ev.respond_to?(:refresh)
    end
    true
  end

  def self.tier
    defined?(BlueStory) && BlueStory.respond_to?(:stage) && BlueStory.stage == 3 ? "master" : "normal"
  end

  def self.debug?
    $DEBUG && defined?(Input::CTRL) && Input.press?(Input::CTRL)
  end

  def self.restart(local, data, ev)
    return false unless data["wins"] && data["wins"] < ORDER.size && !@busy && !debug?
    @busy = true
    begin
      return false unless pbConfirmMessage(_INTL("Zuki: Reiniciar esta série incompleta e voltar à primeira luta?"))
      return false unless same?(local, data) && actor(0).equal?(ev) && facing?(ev) && !local.frozen? && !debug?
      local.delete(KEY)
      pbMessage(_INTL("Zuki: A série foi reiniciada. Fale comigo quando estiver pronto."))
      true
    ensure
      @busy = false
    end
  end

  def self.native_battle_ready?(name, version)
    return false unless !debug? && defined?(GameData::Trainer) && GameData::Trainer.respond_to?(:try_get) &&
                        defined?(TrainerBattle) && TrainerBattle.respond_to?(:start_core) &&
                        $player && $player.party.any? { |p| p && p.respond_to?(:able?) && p.able? } &&
                        $game_temp && !$game_temp.in_battle && !$game_temp.waiting_trainer &&
                        $game_temp.battle_rules.is_a?(Hash) && $game_temp.battle_rules.empty? &&
                        $PokemonGlobal && !$PokemonGlobal.partner
    native = GameData::Trainer.try_get(TRAINER, name, version)
    native && native.id == [TRAINER, name, version]
  end

  def self.talk(index)
    return false unless active? && index.is_a?(Integer) && (0...ORDER.size).cover?(index) && !@busy && !debug?
    ev = actor(index)
    return false unless facing?(ev) && $game_self_switches && $game_self_switches[[$game_map.map_id, ev.id, "A"]] == true
    local = flags
    data = receipt(local)
    return false unless data && !local.frozen?
    won = data.fetch("wins", 0)
    if won == ORDER.size
      pbMessage(_INTL("{1}: Você venceu os cinco desafios. O resultado já está registrado.", ORDER[index]))
      return true
    end
    if index != won
      return restart(local, data, ev) if index == 0 && won.positive?
      pbMessage(_INTL("{1}: O próximo desafio é com {2}.", ORDER[index], ORDER[won]))
      return false
    end
    current = tier
    if !data.empty? && data["tier"] != current
      pbMessage(_INTL("Esta série começou em outra dificuldade. Volte a ela ou procure Zuki para reiniciar."))
      return false
    end
    version = current == "master" ? 1 : 0
    name = ORDER[index]
    return false unless native_battle_ready?(name, version)
    @busy = true
    begin
      return false unless pbConfirmMessage(_INTL("Enfrentar {1}, desafio {2} de 5?", ORDER[index], index + 1))
      return false unless same?(local, data) && tier == current && actor(index).equal?(ev) && facing?(ev) &&
                          !local.frozen? && native_battle_ready?(name, version)
      # Only the native single opponent may advance the order; any other
      # result leaves earlier valid wins and the explicit reset unchanged.
      outcome = TrainerBattle.start_core(TRAINER, name, version)
      return false unless outcome.instance_of?(Integer) && outcome == 1 && same?(local, data) &&
                          tier == current && actor(index).equal?(ev) && facing?(ev) && !local.frozen?
      local[KEY] = { "tier" => current, "wins" => index + 1 }
      if index + 1 == ORDER.size
        pbMessage(_INTL("Kuni: Os cinco desafios foram concluídos. Obrigada por participar."))
      else
        pbMessage(_INTL("O próximo desafio é com {1}. Você pode se preparar antes de continuar.", ORDER[index + 1]))
      end
      true
    ensure
      @busy = false
    end
  end
end
