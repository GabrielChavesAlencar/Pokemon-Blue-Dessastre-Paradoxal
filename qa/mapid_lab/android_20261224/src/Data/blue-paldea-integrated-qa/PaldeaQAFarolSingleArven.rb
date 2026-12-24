# One physical Arven at the lighthouse: facade before the lab, duel after it.
module PaldeaQAFarolSingleArven
  MID=8028
  OWNERS={
    9=>[25,9,"Paldea: Arven at lighthouse facade [QA]"],
    15=>[22,12,"Paldea: Legends story duel [QA]"]
  }.freeze
  def self.owned?(event)
    return false unless event && event.map_id==MID
    row=OWNERS[event.id]
    !!(row && [event.x,event.y,event.name]==row)
  end
  def self.active_id(global)
    return 9 unless global && PaldeaLegendsTrail.ready?(global)
    seen=PaldeaTreasureHunt::A.current_state(global)[PaldeaLegendsTrail::LAB]
    seen==PaldeaLegendsTrail.edition(global).to_s ? 15 : 9
  end
  def self.sync
    map=$game_map
    return unless map && map.map_id==MID && $PokemonGlobal
    both=OWNERS.keys.map{|id|map.events[id]}
    return unless both.all?{|e|owned?(e)}
    if !@pair || !@pair.zip(both).all?{|left,right|left.equal?(right)}
      @pair=both
      @defaults=both.map{|e| page=e.instance_variable_get(:@page); page && page.respond_to?(:through) ? page.through : false}
      @previous=nil
    end
    wanted=active_id($PokemonGlobal)
    both.each_with_index do |e,i|
      display=e.id==wanted
      e.transparent=!display
      e.through=display ? @defaults[i] : true
    end
    if @previous!=wanted
      Paldea02.note("FAROL_QA_ONE_ARVEN active=#{wanted} visible=#{both.count{|e|!e.transparent}}")
      @previous=wanted
    end
  end
  module Starts
    def start(*args,&block)
      if $game_map && $game_map.map_id==PaldeaQAFarolSingleArven::MID &&
        PaldeaQAFarolSingleArven.owned?(self) &&
        [$game_map.events[9],$game_map.events[15]].all?{|e|PaldeaQAFarolSingleArven.owned?(e)} &&
        PaldeaQAFarolSingleArven.active_id($PokemonGlobal)!=id
        return nil
      end
      super
    end
  end
end
if BlueKalosAndroidBoot.owned?
  Game_Event.prepend(PaldeaQAFarolSingleArven::Starts)
  EventHandlers.add(:on_enter_map,:paldea_qa_farol_one_arven,proc { PaldeaQAFarolSingleArven.sync })
  EventHandlers.add(:on_frame_update,:paldea_qa_farol_one_arven,proc { PaldeaQAFarolSingleArven.sync })
end
