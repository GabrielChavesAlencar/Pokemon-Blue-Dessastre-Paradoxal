# Portable adapters for the previously proven FirstRailJourney controller.
# This is not a boot observer and cannot assign the unallocated Wild Area MapID.
module BlueGalarFirstRailPort
  def self.prepare(outer_ready:,attest_map:,read_starter:,read_band:)
    return nil unless [outer_ready,attest_map,read_starter,read_band].all?{|v|v.is_a?(Proc)}
    ready=->(meta){outer_ready.call==true&&meta&&meta.equal?($PokemonGlobal)&&$player&&
      defined?(BlueRegions)&&BlueRegions.snapshot&.fetch("current",nil)=="GALAR"}
    starter=->(meta){
      next nil unless ready.call(meta)
      proof=read_starter.call(meta)
      if proof.is_a?(Hash)&&proof[:owner_id].eql?($player.id)&&proof[:personal_id].is_a?(Integer)&&
        proof[:personal_id].between?(0,0xffff_ffff)
        proof.dup.freeze
      end
    }
    band=->(meta){
      who=starter.call(meta)
      who && read_band.call(meta)=={schema:1,owner_id:who[:owner_id],starter_personal_id:who[:personal_id],
        item: :BLUE_GALAR_DYNAMAXBAND,source: :magnolia_exchange}
    }
    map=->(value,role,sha){ready.call($PokemonGlobal)&&attest_map.call(value,role,sha)==true}
    # Visibility data only: keep the early actor until this same owner
    # completes the real exchange, and never mutate a switch or a save here.
    station_leon_release=->(town,actor,sha){
      town && town.equal?($game_map) && town.map_id==7001 && town.events[2].equal?(actor) &&
        actor && actor.map_id==7001 && actor.name=="GALAR_B01_LEON_STATION" &&
        [actor.x,actor.y]==[14,41] && map.call(town,:city,sha) && band.call($PokemonGlobal)==true
    }
    {same_starter:starter,legitimate_band:band,attest_map:map,station_leon_release:station_leon_release}.freeze
  end
  # Called only by an attested Windows scratch host after it signs the two
  # stock pages. The switch is virtual only for the exact actor's refresh;
  # no saved or temporary self-switch is written.
  LEON_SWITCH=[7001,2,"A".freeze].freeze

  def self.install_leon_visibility!(city_sha:,verify_pages:,attest_city:,release:)
    return false if @leon_binding || !defined?(Game_Event) || !defined?(Game_SelfSwitches) ||
      !city_sha.is_a?(String) || !city_sha.match?(/\A[a-f0-9]{64}\z/) ||
      ![verify_pages,attest_city,release].all?{|p|p.is_a?(Proc)} ||
      !Game_Event.method_defined?(:refresh) || !Game_SelfSwitches.method_defined?(:[])
    Game_Event.prepend(LeonRefresh)
    Game_SelfSwitches.prepend(LeonRead)
    @leon_binding=[city_sha.dup.freeze,verify_pages,attest_city,release].freeze
    true
  end

  def self.with_leon_refresh(actor)
    thread=Thread.current
    previous=thread[:blue_galar_rail_leon_refresh]
    thread[:blue_galar_rail_leon_refresh]=nil
    if @leon_binding && (town=$game_map) && town.map_id==7001 &&
       town.events[2].equal?(actor) && actor.map_id==7001 && actor.id==2 &&
       actor.name=="GALAR_B01_LEON_STATION" && [actor.x,actor.y]==[14,41] &&
       $game_self_switches.is_a?(Game_SelfSwitches)
      sha,pages,attest,release=@leon_binding
      if attest.call(town,sha)==true && pages.call(actor)==true
        bit=(release.call(town,actor,sha)==true)
        thread[:blue_galar_rail_leon_refresh]=[$game_self_switches,bit].freeze
      end
    end
    yield
  ensure
    thread[:blue_galar_rail_leon_refresh]=previous if thread
  end

  # Map setup can refresh events before the factory selects the new map.
  # Refresh this single certified actor again at the verified entry edge.
  # The Magnolia controller may call the same method after it awards the band.
  def self.attach_leon_entry_refresh!
    return false unless @leon_binding && !@leon_entry && defined?(EventHandlers)
    EventHandlers.add(:on_enter_map,:blue_galar_station_leon_refresh,proc{|_previous|refresh_current_leon!})
    @leon_entry=true
  end

  def self.refresh_current_leon!
    return false if Thread.current[:blue_galar_rail_leon_refresh] || !@leon_binding
    town=$game_map
    return false unless town && town.map_id==7001
    actor=town.events[2]
    return false unless actor.is_a?(Game_Event) && actor.id==2 && actor.map_id==7001 &&
      actor.name=="GALAR_B01_LEON_STATION" && [actor.x,actor.y]==[14,41]
    sha,pages,attest,_release=@leon_binding
    return false unless attest.call(town,sha)==true && pages.call(actor)==true
    actor.refresh
    true
  end

  module LeonRefresh
    def refresh(*args,&block)
      BlueGalarFirstRailPort.with_leon_refresh(self){super(*args,&block)}
    end
  end

  module LeonRead
    def [](key)
      frame=Thread.current[:blue_galar_rail_leon_refresh]
      return frame[1] if frame && frame[0].equal?(self) && key==LEON_SWITCH
      super
    end
  end
end
