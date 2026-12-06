# BW1 opening only: the Shadow Triad brings N's warning, not N's exit battle.
module BlueUnovaChargestoneOpening
  INTRO="CHARGESTONE_TRIAD_N_WARNING".freeze
  GIFT="CHARGESTONE_JUNIPER_LUCKY_EGG".freeze
  WARN_LINES=[
    "Tríade Sombria: N quer falar com você.",
    "N: A Equipe Plasma espera mais adiante. Quero saber como você vai enfrentar esse desafio."
  ].freeze
  ITEM=BlueUnovaChargestoneBW1::GIFT

  def self.local(point)
    return nil if @running || $DEBUG || !$game_map || $game_map.map_id!=4014 ||
      !$game_player || [$game_player.x,$game_player.y]!=point
    state=BlueUnovaFennelCut.regional_state
    return nil unless state && BlueRegions.local_achievements(state,"UNOVA").include?("QUAKE")
    flags=state.fetch("field_events")
    flags if flags.fetch("UNOVA",[]).include?(BlueUnovaDriftveilClayReward::PAID)
  end

  def self.warn_party
    flags=local([19,26])
    return false unless flags
    region=flags.fetch("UNOVA",[])
    return false if region.include?(INTRO)
    @running=true
    begin
      WARN_LINES.each { |line| pbMessage(line) }
      flags["UNOVA"]=region+[INTRO]
      true
    ensure
      @running=false
    end
  end

  def self.juniper
    return false unless $game_player && $game_player.direction==8 && $bag && GameData::Item.exists?(ITEM)
    flags=local([19,17])
    return false unless flags
    region=flags.fetch("UNOVA",[])
    return false unless region.include?(INTRO) && !region.include?(GIFT)
    @running=true
    begin
      return false unless $bag.add_all(ITEM,1)
      flags["UNOVA"]=region+[GIFT]
      pbMessage("Juniper: Estou aqui para estudar Klink. Leve este Lucky Egg.")
      true
    ensure
      @running=false
    end
  end
end
