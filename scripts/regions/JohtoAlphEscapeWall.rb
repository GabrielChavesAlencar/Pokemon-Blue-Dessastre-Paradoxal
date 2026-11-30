# Physical inscription for the optional Kabuto side chamber. No item handler.
module BlueJohtoAlphEscapeWall
  KEY = "ruins_alph_escape_wall_v1".freeze
  EVENT = "JH_J19_ALPH_ESCAPE_WALL".freeze

  def self.actor(source, eid, x, y, target)
    return nil unless defined?(BlueJohtoAlphKabuto) && BlueJohtoAlphKabuto.in_chamber? &&
                      BlueJohtoAlphKabuto.mid?(target) && target != source &&
                      $game_map && $game_map.map_id == source && $game_player &&
                      $game_player.respond_to?(:pbFacingEvent) &&
                      defined?(BlueRegionTravel) && BlueRegionTravel.respond_to?(:move_to) &&
                      respond_to?(:pbRgssExists?, true) && pbRgssExists?(format("Data/Map%03d.rxdata", target))
    evt = $game_map.events[eid]
    return nil unless evt && evt.id == eid && evt.name == EVENT && [evt.x, evt.y] == [x, y] &&
                      ($game_player.x - x).abs + ($game_player.y - y).abs == 1 &&
                      $game_player.pbFacingEvent(true).equal?(evt)
    exp = "BlueJohtoAlphEscapeWall.interact(#{source},#{eid},#{x},#{y},#{target})"
    ops = evt.list
    return nil unless ops.is_a?(Array) && ops.size == 2 && ops.all? &&
                      ops[0].code == 355 && ops[0].parameters == [exp] && ops[1].code == 0
    evt
  end

  def self.interact(source, eid, x, y, target)
    return false unless actor(source, eid, x, y, target) && $game_self_switches
    local = BlueJohtoAlphKabuto.flags
    chamber = BlueJohtoAlphKabuto.receipt(local)
    return false unless chamber && chamber["chamber"] == true && !local.frozen?
    token = [source, target]
    if local[KEY] == token
      reached = false
      pbFadeOutIn do
        next unless actor(source, eid, x, y, target) && BlueJohtoAlphKabuto.flags.equal?(local)
        BlueRegionTravel.move_to([target, 5, 7, 8])
        reached = $game_map && $game_player && [$game_map.map_id, $game_player.x, $game_player.y] == [target, 5, 7]
      end
      return !!reached
    end
    return false if local.key?(KEY)
    pbMessage(_INTL("A inscrição diz: ESCAPE. Há uma fenda para prender uma corda."))
    return false unless defined?(GameData::Item) && GameData::Item.respond_to?(:try_get) &&
                        $bag && $bag.respond_to?(:has?) && $bag.respond_to?(:remove_all)
    rope = GameData::Item.try_get(:ESCAPEROPE)
    return false unless rope && rope.id == :ESCAPEROPE && !rope.is_important?
    unless $bag.has?(:ESCAPEROPE)
      pbMessage(_INTL("Você vai precisar de uma Corda de Fuga para abrir esta passagem."))
      return false
    end
    return false unless pbConfirmMessage(_INTL("Usar uma Corda de Fuga nesta inscrição?"))
    return false unless actor(source, eid, x, y, target) && BlueJohtoAlphKabuto.flags.equal?(local) &&
                        !local.frozen? && !local.key?(KEY) && $bag.remove_all(:ESCAPEROPE, 1) == true
    local[KEY] = token
    $game_self_switches[[source, eid, "A"]] = true
    pbMessage(_INTL("As pedras cederam. A passagem secreta está aberta."))
    true
  end

  def self.inscription(mid, eid)
    return false unless $game_map && $game_map.map_id == mid && $game_player &&
                        $game_player.respond_to?(:pbFacingEvent)
    evt = $game_map.events[eid]
    return false unless evt && evt.name == "JH_J19_ALPH_ESCAPE_TABLET" &&
                        $game_player.pbFacingEvent(true).equal?(evt)
    pbMessage(_INTL("A passagem oculta leva até aqui. A mesma trilha leva de volta à câmara."))
    true
  end

  private_class_method :actor
end
