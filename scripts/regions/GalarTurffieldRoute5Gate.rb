# Source-only guarded access between Turffield and Route 5.
# The host must provide qualified owner, exact role hashes, and Route 5 ledger.
module BlueGalarTurffieldRoute5Gate
  SCOPE=:turffield_route5
  PINS={}.freeze
  SEATS={
    turffield_to_route5:[7003,7526,[61,33],[60,33,6],[7015,1,12,6]],
    route5_to_turffield:[7015,7516,[0,12],[1,12,4],[7003,60,33,4]]
  }.transform_values{|l|l.map(&:freeze).freeze}.freeze
  def self.prepare(cohort:,owner:,attest:,is_isolated:,route5:)
    return nil if @active||!cohort.is_a?(String)||!PINS.key?(cohort)||
      ![owner,attest,is_isolated].all?{|f|f.is_a?(Proc)}||
      ![:enter_from_turffield?,:leave?].all?{|f|route5.respond_to?(f)}
    Gate.new(cohort,owner,attest,is_isolated,route5)
  end
  def self.publish!(ready)
    return false if @active||!ready.is_a?(Gate)||!ready.ready?
    @active=ready
    true
  end
  def self.authorize!(key,interpreter)
    @active&&@active.arm(key,interpreter)==true
  end
  class Gate
    def initialize(cohort,owner,attest,isolated,route5)
      @cohort,@owner,@attest,@is_isolated,@route5=cohort,owner,attest,isolated,route5
      @pins=PINS.fetch(cohort)
    end
    def ready?
      return false unless @is_isolated.call==true&&defined?(BlueGalarNativeActionTransit)&&BlueGalarNativeActionTransit.installed?
      @bound ||= BlueGalarNativeActionTransit.configure!(scope:SCOPE,cohort:@cohort,
        verify:method(:phase).to_proc,accepted:method(:accept).to_proc)
      @bound==true
    end
    def arm(key,i)
      who=identity
      row=SEATS[key]
      return false unless who&&row&&ready?&&origin_valid?(key,i,who)
      t={key:key,source:$game_map,target:row[4],identity:who,interpreter:i}.freeze
      prev,@ticket=@ticket,t
      return true if BlueGalarNativeActionTransit.arm(SCOPE,t)==true
      @ticket=prev
      false
    end
    private
    def identity
      w=@owner.call
      return nil unless @is_isolated.call==true&&w.is_a?(Array)&&w.size==4&&w[0]&&w[1]&&w[0].equal?($PokemonGlobal)&&
        w[1].equal?($player)&&w[2].is_a?(Integer)&&w[2]==$player.id&&w[3].is_a?(Integer)&&
        defined?(BlueRegions)&&BlueRegions.snapshot&.fetch("current",nil)=="GALAR"
      w.dup.freeze
    end
    def origin_valid?(key,i,who)
      mid,eid,at,stand,target=SEATS.fetch(key)
      return false unless $game_map&&$game_map.map_id==mid&&@attest.call($game_map,mid,@pins.fetch(mid))==true&&
        $game_system&&i&&i.equal?($game_system.map_interpreter)&&i.running?&&$game_player&&
        [$game_player.x,$game_player.y,$game_player.direction]==stand
      e=i.get_self
      return false unless e&&e.equal?($game_map.events[eid])&&e.id==eid&&e.map_id==mid&&
        e.name=="GALAR_FIELD_ROAD_"+key.to_s.upcase&&e.trigger==0&&[e.x,e.y]==at&&e.list.equal?(i.instance_variable_get(:@list))
      proof={map:mid,to:target[0],owner:who[2],starter:who[3],kind: :physical_door,interpreter:i}.freeze
      key==:turffield_to_route5 ? @route5.enter_from_turffield?(proof) : @route5.leave?(target[0],proof)
    end
    def phase(step,t,who)
      return false unless @ticket.equal?(t)&&identity==who
      case step
      when :arm,:depart
        $game_map.equal?(t[:source])&&origin_valid?(t[:key],t[:interpreter],who)
      when :arrival
        $game_map&&$game_map.map_id==t[:target][0]&&@attest.call($game_map,t[:target][0],@pins.fetch(t[:target][0]))==true
      else false
      end
    end
    def accept(cue)
      before,@ticket=@ticket,nil
      before&&cue[:scope]==SCOPE&&cue[:cohort]==@cohort&&cue[:ticket].equal?(before)&&
        cue[:owner]==identity&&cue[:at]==before[:target]&&cue[:native_map].equal?($game_map)
    end
  end
  private_constant :Gate
end
