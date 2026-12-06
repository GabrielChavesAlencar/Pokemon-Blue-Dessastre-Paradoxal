module BlueUnovaCasteliaHideout
  RAID="CASTELIA_PLASMA_GATE_DEFEATED".freeze
  RESCUE="CASTELIA_MUNNA_RETURNED".freeze
  BALL="CASTELIA_HIDEOUT_SMOKE_BALL".freeze
  YACHE="CASTELIA_IRIS_YACHE".freeze
  POINTS={rescue:[17,45],ball:[23,49],yache:[31,32]}.freeze
  def self.field
    return nil unless BlueUnovaPinwheelGate.open?
    BlueUnovaFennelCut.regional_state.fetch("field_events")
  end
  def self.enter?
    return false unless $game_map && $game_map.map_id==4010 && $game_player &&
      [$game_player.x,$game_player.y]==[17,16]
    records=field
    return false unless records
    flags=records.fetch("UNOVA",[])
    [BlueUnovaCasteliaIntro::INTRO,BlueUnovaCasteliaIntro::PIER,RAID].all? { |k| flags.include?(k) }
  end
  def self.play(kind)
    return false if @running || $DEBUG || !POINTS.key?(kind) || !$game_map || $game_map.map_id!=4010 ||
      !$game_player || [$game_player.x,$game_player.y]!=POINTS[kind] || !$bag
    return false if kind!=:ball && $game_player.direction!=8
    records=field
    return false unless records
    flags=records.fetch("UNOVA",[])
    return false unless [BlueUnovaCasteliaIntro::INTRO,BlueUnovaCasteliaIntro::PIER,RAID].all? { |k| flags.include?(k) }
    @running=true
    begin
      case kind
      when :rescue
        return false if flags.include?(RESCUE)
        pbMessage("Ghetsis: Há uma história antiga por trás dos nossos planos, mas não é hora de discuti-la.")
        pbMessage("Ghetsis: Devolvam Munna e saiam daqui.")
        pbMessage("Bianca: Munna, você está bem! Obrigada por me ajudarem.")
        records["UNOVA"]=flags+[RESCUE]
      when :ball
        return false unless flags.include?(RESCUE) && !flags.include?(BALL) && $bag.add_all(:SMOKEBALL,1)
        records["UNOVA"]=flags+[BALL]
      when :yache
        return false unless flags.include?(RESCUE) && !flags.include?(YACHE) && $bag.add_all(:YACHEBERRY,1)
        records["UNOVA"]=flags+[YACHE]
        pbMessage("Iris: Fique com essa Yache Berry. Obrigada por ajudar a Bianca.")
      end
      true
    ensure
      @running=false
    end
  end
end
