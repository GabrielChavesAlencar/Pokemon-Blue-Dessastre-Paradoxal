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
end
