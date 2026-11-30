# Optional source: nothing registers itself on load.
module BlueJohtoRoute32Frieda
  ROUTE = 629
  NAME = "JH_ROUTE32_FRIEDA".freeze
  KEY = "route32_frieda_poison_barb_received".freeze
  HOOK = :blue_johto_route32_frieda

  def self.bind_visibility(mid, eid, x, y, sx, sy)
    return false unless mid == ROUTE && eid.is_a?(Integer) && eid > 0 &&
                        [x, y, sx, sy].all? { |v| v.is_a?(Integer) && v >= 0 } &&
                        (x - sx).abs + (y - sy).abs == 1 &&
                        defined?(EventHandlers) && EventHandlers.respond_to?(:add) &&
                        respond_to?(:pbGetTimeNow, true)
    proposal = [mid, eid, x, y, sx, sy].freeze
    return @binding == proposal if @binding
    @binding = proposal
    EventHandlers.add(:on_enter_map, HOOK, proc { refresh_presence })
    EventHandlers.add(:on_frame_update, HOOK, proc { refresh_presence })
    refresh_presence
    true
  end

  def self.actor(args)
    return nil unless @binding == args && $game_map && $game_map.map_id == ROUTE
    mid, eid, x, y, sx, sy = args
    evt = $game_map.events[eid]
    return nil unless evt && evt.name == NAME && evt.id == eid && [evt.x, evt.y] == [x, y]
    script = "BlueJohtoRoute32Frieda.interact(#{mid},#{eid},#{x},#{y},#{sx},#{sy})"
    ops = evt.list
    return nil unless ops.is_a?(Array) && ops.length == 2 && ops.all? &&
                      ops[0].code == 355 && ops[0].parameters == [script] && ops[1].code == 0
    evt
  end

  def self.regional_flags
    return nil unless defined?(BlueJohtoPilot)
    record = BlueJohtoPilot.regional_state
    flags = record && record["johto_pilot"]
    flags if flags.is_a?(Hash)
  end

  def self.friday?
    now = pbGetTimeNow
    now && now.respond_to?(:friday?) && now.friday?
  end

  def self.refresh_presence
    return unless @binding && $game_map && $game_map.map_id == ROUTE
    evt = actor(@binding)
    return unless evt && evt.respond_to?(:opacity=) && evt.respond_to?(:through=)
    visible = regional_flags && friday? && $game_player &&
              [$game_player.x, $game_player.y] != [evt.x, evt.y]
    opacity = visible ? 255 : 0
    through = !visible
    evt.opacity = opacity if evt.opacity != opacity
    evt.through = through if evt.through != through
  end

  def self.interact(mid, eid, x, y, sx, sy)
    npc = actor([mid, eid, x, y, sx, sy])
    flags = regional_flags
    return false unless npc && npc.opacity == 255 && !npc.through && flags && !flags.frozen? &&
                        $game_player && [$game_player.x, $game_player.y] == [sx, sy] &&
                        $game_player.respond_to?(:pbFacingEvent) &&
                        $game_player.pbFacingEvent(true).equal?(npc) && friday?
    if flags[KEY] == true
      pbMessage(_INTL("Frieda: Meu presente fortalece os golpes de veneno de quem o segura."))
      return false
    end
    return false if flags.key?(KEY)
    return false unless defined?(GameData::Item) && GameData::Item.respond_to?(:try_get) &&
                        $bag && $bag.respond_to?(:add_all)
    item = GameData::Item.try_get(:POISONBARB)
    return false unless item && item.id == :POISONBARB
    unless $bag.add_all(:POISONBARB, 1) == true
      pbMessage(_INTL("Frieda: Sua Bolsa está cheia. Posso guardar o presente para outra sexta."))
      return false
    end
    flags[KEY] = true
    pbMessage(_INTL("Frieda: Feliz sexta-feira! Receba {1}.", item.name))
    true
  end

  private_class_method :actor, :regional_flags, :friday?, :refresh_presence
end
