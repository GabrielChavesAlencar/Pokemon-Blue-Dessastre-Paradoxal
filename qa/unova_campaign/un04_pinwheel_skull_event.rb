module BlueUnovaPinwheelSkull
  SKULL=:UNOVA_QA_DRAGON_SKULL
  MOON=:MOONSTONE
  HELD="PINWHEEL_DRAGON_SKULL_RECOVERED".freeze
  GORM="PINWHEEL_GORM_REPELLED".freeze
  RETURNED="PINWHEEL_DRAGON_SKULL_RETURNED".freeze
  POINTS=[[9,7],[10,8],[12,8]].map(&:freeze).freeze

  def self.play(index)
    gate=BlueUnovaPinwheelGate
    return false if @playing || $DEBUG || !index.is_a?(Integer) || !(0...POINTS.size).cover?(index) ||
      !gate.table($game_map) || !gate.open? || !$bag || !$game_player ||
      POINTS[index]!=[$game_player.x,$game_player.y] || $game_player.direction!=8
    records=BlueUnovaFennelCut.regional_state.fetch("field_events")
    marks=records.fetch("UNOVA",[])
    return false unless BlueUnovaPinwheelGrunts::STEPS.all? { |step| marks.include?(BlueUnovaPinwheelGrunts.flag(step)) }
    @playing=true
    begin
      case index
      when 0
        return false if [HELD,GORM,RETURNED].any? { |flag| marks.include?(flag) } || $bag.quantity(SKULL)!=0
        return false unless $bag.add_all(SKULL,1)
        records["UNOVA"]=marks+[HELD]
        pbMessage("Recruta Plasma: Está bem. Pode levar a caveira.")
      when 1
        return false unless marks.include?(HELD) && !marks.include?(GORM) &&
                            !marks.include?(RETURNED) && $bag.quantity(SKULL)==1
        records["UNOVA"]=marks+[GORM]
        pbMessage("Gorm: Devolva a caveira à Equipe Plasma.")
        pbMessage("Burgh: Não vamos deixar que a levem outra vez.")
      when 2
        return false unless marks.include?(HELD) && marks.include?(GORM) &&
                            !marks.include?(RETURNED) && $bag.quantity(SKULL)==1
        return false unless $bag.add_all(MOON,1)
        unless $bag.remove_all(SKULL,1)
          raise "Moon Stone rollback failed" unless $bag.remove_all(MOON,1)
          return false
        end
        records["UNOVA"]=marks+[RETURNED]
        pbMessage("Lenora: Vou devolver a caveira ao museu. Aceite esta Pedra da Lua pelo que fez.")
      end
      true
    ensure
      @playing=false
    end
  end
end
