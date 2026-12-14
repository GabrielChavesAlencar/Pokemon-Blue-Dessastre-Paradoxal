# Route 5 -> Hulbury stock Action witness. No map pages are registered here.
# The only campaign write is an in-memory same-owner verified arrival record.
module BlueGalarHulburyArrival
  SOURCE=7015
  DESTINATION=7004
  PORT=:route5_to_hulbury
  SCOPE=:hulbury_approach
  TARGET=[7004,1,31,6].freeze
  STAND=[82,14,6].freeze
  RETURN_KEY=:hulbury_to_route5
  RETURN_TARGET=[7015,82,14,4].freeze
  RETURN_STAND=[1,31,4].freeze
  KEY=:@blue_galar_hulbury_arrival_v1

  def self.prepare(cohort:,owner:,verify_role:,action:,route_leave:,outer_ready:,return_action:nil)
    return nil unless cohort.is_a?(String)&&cohort.match?(/\A[a-f0-9]{64}\z/)&&
      [owner,verify_role,action,route_leave,outer_ready].all?{|f|f.is_a?(Proc)}
    return nil unless return_action.nil?||return_action.is_a?(Proc)
    Bridge.new(cohort,owner,verify_role,action,route_leave,outer_ready,return_action)
  end

  # Activation belongs to the isolated, signed host; loading source cannot
  # enable the east exit. A missing host leaves the compiled page inert.
  def self.publish!(bridge)
    return false unless !@published&&bridge.is_a?(Bridge)&&bridge.bound?
    @published=bridge
    true
  end

  def self.authorize!(interpreter)
    @published && @published.authorize!(interpreter)==true
  end

  def self.return_west!(interpreter)
    @published && @published.return_west!(interpreter)==true
  end

  class Bridge
    def initialize(pin,owner,role,action,departure,outer,return_action)
      @pin,@owner,@role,@action,@departure,@outer,@return=pin.dup.freeze,owner,role,action,departure,outer,return_action
    end

    def bound?;@bound==true;end

    def bind!
      return false if @bound||!defined?(BlueGalarNativeActionTransit)
      @bound=BlueGalarNativeActionTransit.configure!(scope:SCOPE,cohort:@pin,
        verify:method(:verify_transit).to_proc,accepted:method(:accept).to_proc)==true
    end

    # Called only by the host's signed Route 5 exit page. No load or title
    # callback may call it. The native witness, not this method, performs
    # all actual stock travel and attests the arriving Game_Map.
    def authorize!(i)
      @ticket=nil
      who=current
      return false unless @bound&&who&&signed_departure?(i,who)
      origin=$game_map
      ticket={key:PORT,source:origin,target:TARGET,identity:who,interpreter:i}.freeze
      @ticket=ticket
      unless BlueGalarNativeActionTransit.arm(SCOPE,ticket)==true
        @ticket=nil
        return false
      end
      true
    end

    def return_west!(i)
      @ticket=nil
      who=current
      return false unless @bound&&who&&signed_return?(i,who)
      @ticket={key:RETURN_KEY,source:$game_map,target:RETURN_TARGET,identity:who,interpreter:i}.freeze
      return true if BlueGalarNativeActionTransit.arm(SCOPE,@ticket)==true
      @ticket=nil
      false
    end

    # Used by Nessa after the legitimate transfer and by cold Continue;
    # never creates/repairs receipt simply because the player is in Hulbury.
    def arrived?(id)
      who=current
      return false unless who&&same?(id,who)&&$game_map&&$game_map.map_id==DESTINATION&&
        @role.call($game_map,:hulbury,@pin)==true
      who[0].instance_variable_get(KEY)==receipt(who)
    end

    private
    def current
      return nil unless @outer.call==true&&defined?(BlueRegions)&&BlueRegions.snapshot&.fetch("current",nil)=="GALAR"
      w=@owner.call
      return nil unless w.is_a?(Array)&&w.size==4&&w[0]&&w[1]&&w[0].equal?($PokemonGlobal)&&
        w[1].equal?($player)&&w[2].is_a?(Integer)&&w[2]==$player.id&&w[3].is_a?(Integer)&&w[3].between?(0,0xffff_ffff)
      w.dup.freeze
    end

    def same?(a,b)
      a.is_a?(Array)&&a.size==4&&b&&a[0].equal?(b[0])&&a[1].equal?(b[1])&&a[2,2]==b[2,2]
    end

    def signed_departure?(i,who)
      return false unless $game_map&&$game_map.map_id==SOURCE&&
        $game_player&&[$game_player.x,$game_player.y,$game_player.direction]==STAND&&
        $game_system&&i&&i.equal?($game_system.map_interpreter)&&i.running?&&
        @role.call($game_map,:route5,@pin)==true&&@action.call(i,$game_map,who)==true
      proof={map:SOURCE,to:DESTINATION,owner:who[2],starter:who[3],kind: :physical_door,
             interpreter:i}.freeze
      @departure.call(DESTINATION,proof)==true
    end

    def signed_return?(i,who)
      @return&&arrived?(who)&&$game_player&&
        [$game_player.x,$game_player.y,$game_player.direction]==RETURN_STAND&&
        $game_system&&i&&i.equal?($game_system.map_interpreter)&&i.running?&&
        @return.call(i,$game_map,who)==true
    end

    def verify_transit(step,ticket,who)
      return false unless @ticket.equal?(ticket)&&same?(who,current)
      returning=ticket[:key]==RETURN_KEY
      case step
      when :arm,:depart
        $game_map.equal?(ticket[:source])&&(returning ? signed_return?(ticket[:interpreter],who) : signed_departure?(ticket[:interpreter],who))
      when :arrival
        $game_map&&$game_map.map_id==ticket[:target][0]&&@role.call($game_map,(returning ? :route5 : :hulbury),@pin)==true
      else false
      end
    end

    def receipt(who)
      {schema:1,cohort:@pin,owner:who[2],starter:who[3],from:SOURCE,via:PORT}.freeze
    end

    def accept(cue)
      pending,@ticket=@ticket,nil
      who=current
      return false unless pending&&cue.is_a?(Hash)&&cue[:ticket].equal?(pending)&&
        cue[:scope]==SCOPE&&cue[:cohort]==@pin&&same?(cue[:owner],who)&&cue[:source].equal?(pending[:source])&&
        cue[:role]==pending[:target][0]&&cue[:at]==pending[:target]&&$game_map&&cue[:native_map].equal?($game_map)
      if pending[:key]==RETURN_KEY
        return @role.call($game_map,:route5,@pin)==true&&who[0].instance_variable_get(KEY)==receipt(who)
      end
      return false unless @role.call($game_map,:hulbury,@pin)==true
      own=who[0]
      saved=receipt(who)
      return own.instance_variable_get(KEY)==saved if own.instance_variable_defined?(KEY)
      own.instance_variable_set(KEY,saved)
      true
    end
  end
  private_constant :Bridge
end
