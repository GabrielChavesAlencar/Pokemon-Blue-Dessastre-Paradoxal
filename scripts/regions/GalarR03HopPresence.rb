# Event 7344 stays invisible and traversable until authentic ceremony state.
module BlueGalarR03HopPresence
  MAP=7002
  ACTOR=7344
  def self.bind!(verify:)
    return false if @verify || !verify.is_a?(Proc) || !defined?(EventHandlers)
    @verify=verify
    EventHandlers.add(:on_enter_map,:blue_galar_hop_after_ceremony,proc{|*_| refresh!})
    true
  end
  def self.refresh!
    return false unless @verify && $game_map && $game_map.map_id==MAP && $game_self_switches
    event=$game_map.events[ACTOR]
    return false unless event && event.map_id==MAP && event.name=="GALAR_CEREMONY_R03_HOP" &&
      [event.x,event.y]==[2,12] && @verify.call($game_map,event)==true
    chapter=defined?(BlueGalarMotostokeCeremony)&&BlueGalarMotostokeCeremony.active
    show=!!(chapter && chapter.played? && !chapter.r03_entry_permitted?)
    slot=[MAP,ACTOR,"A"]
    if $game_self_switches[slot]!=show
      $game_self_switches[slot]=show
      $game_map.need_refresh=true
    end
    show
  end
end
