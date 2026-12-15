# This source only emits a sealed Wyndon Road intent; it never transfers or unlocks trains.
module BlueGalarWyndonRoadWitness
  PINS={}.freeze
  PORTS={
    route_to_wyndon:[7020,7618,[26,0],[26,1,8],[7010,27,28,8]],
    wyndon_to_route:[7010,7619,[27,29],[27,28,2],[7020,26,1,2]]
  }.transform_values{|row|row.map{|v|v.is_a?(Array) ? v.freeze : v}.freeze}.freeze
  def self.install!(cohort:,source_pins:,owner:,white_hill:,entered_wyndon:,under_scratch:,verify:)
    return false if @witness||!PINS.key?(cohort)||PINS[cohort]!=source_pins||
      ![owner,white_hill,entered_wyndon,under_scratch,verify].all?{|f|f.is_a?(Proc)}||under_scratch.call!=true
    @witness=Witness.new(PINS.fetch(cohort),owner,white_hill,entered_wyndon,under_scratch,verify)
    true
  end
  def self.offer(key,i)
    @witness&.offer(key,i)
  end
  class Witness
    def initialize(pins,owner,white_hill,entered,scratch,verify)
      @pins,@owner,@white_hill,@entered,@scratch,@verify=pins,owner,white_hill,entered,scratch,verify
    end
    def offer(key,i)
      p=PORTS[key]
      return nil unless p
      who=@owner.call
      return nil unless eligible?(key,p,i,who)
      m=$game_map
      token={key:key,source:m,owner:who[2],starter:who[3],action:p[1],actor:i.get_self,
             interpreter:i,arrival:p[4]}.freeze
      return nil unless @verify.call(:first_walk_boundary,token,who)==true &&
        $game_map.equal?(m)&&same?(who,@owner.call)&&eligible?(key,p,i,who)
      token
    end
    private
    def same?(a,b)
      b.is_a?(Array)&&b.size==4&&a[0].equal?(b[0])&&a[1].equal?(b[1])&&a[2,2]==b[2,2]
    end
    def eligible?(key,p,i,who)
      return false unless who.is_a?(Array)&&who.size==4&&who[0].equal?($PokemonGlobal)&&
        who[1].equal?($player)&&$player&&$player.id==who[2]&&who[3].is_a?(Integer)&&@scratch.call==true&&
        @white_hill.call(who)==true&&(key!=:wyndon_to_route||@entered.call(who)==true)&&
        $game_map&&$game_map.map_id==p[0]&&@verify.call(:map_digest,$game_map,@pins.fetch(p[0]))==true&&
        $game_player&&[$game_player.x,$game_player.y,$game_player.direction]==p[3]&&
        $game_temp&&!$game_temp.in_battle&&!$game_temp.player_transferring&&
        i&&$game_system&&$game_system.map_interpreter.equal?(i)&&i.running?
      actor=i.get_self
      actor&&actor.equal?($game_map.events[p[1]])&&actor.map_id==p[0]&&actor.id==p[1]&&
        actor.name=="GALAR_WYNDON_ROAD_"+key.to_s.upcase&&[actor.x,actor.y]==p[2]&&actor.trigger==0&&
        actor.list.equal?(i.instance_variable_get(:@list))
    end
  end
  private_constant :Witness
end
