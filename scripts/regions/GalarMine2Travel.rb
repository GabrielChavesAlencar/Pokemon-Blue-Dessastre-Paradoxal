# Stock Action/Command201 bridge for the detached second Mine corridor.
# Never teleports or writes a save. Activation requires a signed world and host.
module BlueGalarMine2Travel
  SCOPE=:mine2_outskirts
  ROUTES={
    hulbury_to_mine: [7004,7680,[55,45],[54,45,6],[7027,12,1,2],:entered],
    mine_to_hulbury: [7027,7681,[12,0],[12,1,8],[7004,54,45,4],nil],
    mine_to_outskirts: [7027,7682,[29,47],[29,46,2],[7028,58,11,2],:outskirts],
    outskirts_to_mine: [7028,7683,[58,10],[58,11,8],[7027,29,46,8],nil],
    outskirts_to_motostoke: [7028,7684,[0,15],[1,15,4],[7002,70,13,4],:motostoke],
    motostoke_to_outskirts: [7002,7685,[71,13],[70,13,6],[7028,1,15,6],nil]
  }.transform_values{|r|r.map{|v|v.is_a?(Array) ? v.freeze : v}.freeze}.freeze
  PINS={}.freeze
  MAP_PINS={}.freeze

  def self.prepare(revision:,cohort:,story:,owner:,verify:,post_hop:)
    return nil unless cohort.is_a?(String)&&cohort.match?(/\A[a-f0-9]{64}\z/)&&
      PINS[revision]==cohort&&MAP_PINS.keys.sort==[7002,7004,7027,7028]&&[owner,verify,post_hop].all?{|p|p.is_a?(Proc)}&&
      [:next_event,:travel_permitted?,:observe].all?{|k|story.respond_to?(k)}
    Binding.new(cohort.dup.freeze,story,owner,verify,post_hop)
  end

  def self.publish!(candidate)
    return false if @active || !candidate.is_a?(Binding) || !candidate.register!
    @active=candidate
    true
  end

  def self.authorize!(key,interpreter)
    @active && @active.authorize!(key,interpreter)==true
  end

  class Binding
    def initialize(cohort,story,owner,verify,post_hop)
      @cohort,@story,@owner,@verify,@post_hop=cohort,story,owner,verify,post_hop
    end
    def register!
      BlueGalarNativeActionTransit.configure!(scope:SCOPE,cohort:@cohort,
        verify:method(:verify_phase).to_proc,accepted:method(:arrived).to_proc)
    end
    def authorize!(key,i)
      row=ROUTES[key]
      o=identity
      return false unless row&&o
      t={key:key,source:$game_map,identity:o,interpreter:i,target:row[4]}.freeze
      BlueGalarNativeActionTransit.arm(SCOPE,t)==true
    end
    private
    def identity
      o=@owner.call
      return nil unless $PokemonGlobal&&$player&&o.is_a?(Array)&&o.size==4&&
        o[0].equal?($PokemonGlobal)&&o[1].equal?($player)&&o[2]==$player.id&&o[3].is_a?(Integer)
      o.dup.freeze
    end
    def verify_phase(phase,t,o)
      key=t[:key]
      row=ROUTES[key]
      return false unless row&&o==identity&&@verify.call(phase,t,o,row,@cohort,MAP_PINS.fetch(phase==:arrival ? row[4][0] : row[0]))==true
      return true if phase==:arrival
      return false unless [:arm,:depart].include?(phase)&&$game_map.equal?(t[:source])&&
        $game_map.map_id==row[0]&&t[:target]==row[4]&&$game_player&&
        [$game_player.x,$game_player.y,$game_player.direction]==row[3]&&
        event_bound?(key,t[:interpreter],row)
      return false if key==:hulbury_to_mine&&@post_hop.call(o)!=true
      @story.travel_permitted?(key,{map:row[0],to:row[4][0],owner:o[2],starter:o[3],
        native_contact:true,kind: :physical_door,native_ticket:t}.freeze)==true
    end
    def event_bound?(key,i,row)
      return false unless i&&i.respond_to?(:get_self)&&$game_system&&
        i.equal?($game_system.map_interpreter)&&i.running?
      e=$game_map.events[row[1]]
      e&&e.equal?(i.get_self)&&e.id==row[1]&&e.map_id==row[0]&&e.trigger==0&&
        [e.x,e.y]==row[2]&&e.name=="GALAR_MINE2_ROUTE_"+key.to_s.upcase&&
        e.list.equal?(i.instance_variable_get(:@list))
    end
    def arrived(cue)
      t=cue[:ticket]; key=t[:key]; row=ROUTES[key]; o=cue[:owner]
      return false unless row&&cue[:scope]==SCOPE&&cue[:cohort]==@cohort&&
        o==identity&&cue[:at]==row[4]&&cue[:native_map].equal?($game_map)
      arrival=row[5]
      return true if !arrival || @story.next_event!=arrival
      @story.observe(arrival,{map:row[4][0],from:row[0],via:key,arrival_checked:true,
        owner:o[2],starter:o[3],kind: :native_arrival,native_cue:cue}.freeze)==true
    end
  end
  private_constant :Binding
end
