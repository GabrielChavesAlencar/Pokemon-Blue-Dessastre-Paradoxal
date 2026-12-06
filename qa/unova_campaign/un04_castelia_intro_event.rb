module BlueUnovaCasteliaIntro
  INTRO="CASTELIA_GYM_INTRO_DONE".freeze
  PIER="CASTELIA_PRIME_PIER_REPORT_DONE".freeze
  POINTS=[[10,16],[31,32]].map(&:freeze).freeze
  LINES=[
    ["Cheren: Acabei de enfrentar o Burgh. O ginásio é logo aqui.",
     "Burgh: A Equipe Plasma voltou. Encontre-me no Prime Pier."].freeze,
    ["Iris: A Bianca pediu ajuda. A Equipe Plasma levou a Munna dela.",
     "Bianca: Eu vi para onde correram, perto da rua do ginásio.",
     "Burgh: Vou atrás deles. Encontre-me no prédio do outro lado da rua."].freeze
  ].freeze

  def self.play(index)
    return false if @playing || $DEBUG || !index.is_a?(Integer) || !(0...POINTS.size).cover?(index) ||
      !$game_map || $game_map.map_id!=4010 || !$game_player || $game_player.direction!=8 ||
      POINTS[index]!=[$game_player.x,$game_player.y] || !BlueUnovaPinwheelGate.open?
    records=BlueUnovaFennelCut.regional_state.fetch("field_events")
    local=records.fetch("UNOVA",[])
    return false unless local.include?("PINWHEEL_DRAGON_SKULL_RETURNED")
    flag=[INTRO,PIER].fetch(index)
    return false if local.include?(flag) || (index==1 && !local.include?(INTRO)) || (index==0 && local.include?(PIER))
    @playing=true
    begin
      LINES.fetch(index).each { |line| pbMessage(line) }
      records["UNOVA"]=local+[flag]
      true
    ensure
      @playing=false
    end
  end
end
