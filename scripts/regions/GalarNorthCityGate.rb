# Exact candidate-only Hammerlocke city gate. The hills guard and Bede have
# separate story receipts; neither is a player battle or an automatic teleport.
module BlueGalarNorthCityGate
  PINS={}.freeze
  SCOPE=:hammerlocke_north
  IDS={north_city_gate:7557,city_to_hills:7558}.freeze
  def self.prepare(cohort:,seats:,maps:,story:,owner:,attest:,contact:)
    return nil unless PINS.key?(cohort)&&seats.is_a?(Hash)&&seats.keys.sort==IDS.keys.sort&&
      maps.is_a?(Hash)&&maps.keys.sort==[7005,7055]&&maps.values.all?{|v|v.is_a?(String)&&v.match?(/\A[a-f0-9]{64}\z/)}&&
      [owner,attest,contact].all?{|s|s.is_a?(Proc)}&&[:next_event,:observe,:allow?].all?{|m|story.respond_to?(m)}
    rows=seats.to_h do |k,r|
      return nil unless r.is_a?(Hash)&&r.keys.sort==[:cap,:face,:id,:map,:stand,:target]&&
        r[:id]==IDS[k]&&[r[:stand],r[:cap]].all?{|xy|xy.is_a?(Array)&&xy.size==2&&xy.all?{|n|n.is_a?(Integer)&&n>=0}}&&
        r[:stand].first==r[:cap].first&&r[:target].is_a?(Array)&&r[:target].size==4
      [k,r.transform_values{|v|v.is_a?(Array) ? v.dup.freeze : v}.freeze]
    end.freeze
    a,b=rows.values_at(:north_city_gate,:city_to_hills)
    return nil unless a.values_at(:map,:cap,:stand,:face)==[7055,[28,2],[28,3],8]&&
      b[:map]==7005&&b[:stand][0]==47&&b[:cap]==[47,b[:stand][1]+1]&&b[:face]==2&&
      a[:target]==[7005,*b[:stand],8]&&b[:target]==[7055,*a[:stand],2]
    lines=rows.sort.map{|k,v|[k,v[:map],v[:id],*v[:cap],*v[:stand],v[:face],*v[:target]].join(",")}+
      maps.sort.map{|k,v|[k,v].join(",")}
    return nil unless PINS[cohort]==BlueGalarRailEngineEnvelope.sha256((["galar:hammerlocke:north:v1"]+lines).join("\n"))
    Binding.new(cohort,rows,maps.dup.freeze,story,owner,attest,contact)
  end
  def self.publish!(b)
    return false if @active||!b.is_a?(Binding)||!b.register!
    @active=b
    true
  end
  def self.authorize!(key,i)
    @active&&@active.authorize!(key,i)==true
  end
  class Binding
    def initialize(cohort,rows,maps,story,owner,attest,contact)
      @cohort,@rows,@maps,@story,@owner,@attest,@contact=cohort,rows,maps,story,owner,attest,contact
    end
    def register!
      BlueGalarNativeActionTransit.configure!(scope:SCOPE,cohort:@cohort,
        verify:method(:verify_phase).to_proc,accepted:method(:arrived).to_proc)
    end
    def authorize!(k,i)
      who=identity
      row=@rows[k]
      return false unless row&&who&&physical?(k,i)&&attested?(:contact,who,k)
      if k==:north_city_gate
        step=@story.next_event
        if [:badge_guard,:bede].include?(step)
          issued=@contact.call(step,i,who)
          return false unless issued&&issued.frozen?&&identity==who&&physical?(k,i)&&@story.observe(step,issued)==true
          # Consume a dialogue contact but do not skip directly through its
          # same action page; speaking again is the normal export affordance.
          return false
        end
        return false unless @story.allow?(:city_gate)==true
      elsif @story.allow?(:vault_arrival_prerequisite)!=true
        return false
      end
      t={key:k,source:$game_map,identity:who,interpreter:i,target:row[:target]}.freeze
      BlueGalarNativeActionTransit.arm(SCOPE,t)==true
    end
    private
    def identity
      o=@owner.call
      o if $PokemonGlobal&&$player&&o.is_a?(Array)&&o.size==4&&o[0].equal?($PokemonGlobal)&&
        o[1].equal?($player)&&o[2]==$player.id&&o[3].is_a?(Integer)
    end
    def attested?(phase,who,key)
      map=$game_map
      map&&@maps.key?(map.map_id)&&@attest.call(phase,map,@maps.fetch(map.map_id),key,who)==true
    end
    def physical?(k,i)
      r=@rows[k];m=$game_map
      return false unless r&&m&&m.map_id==r[:map]&&i&&$game_system&&i.equal?($game_system.map_interpreter)&&i.running?&&
        $game_player&&[$game_player.x,$game_player.y,$game_player.direction]==[*r[:stand],r[:face]]
      e=m.events[r[:id]]
      e&&e.equal?(i.get_self)&&e.id==r[:id]&&e.map_id==r[:map]&&[e.x,e.y]==r[:cap]&&e.trigger==0&&
        e.name=="GALAR_HAMMERLOCKE_NORTH_"+k.to_s.upcase&&e.list.equal?(i.instance_variable_get(:@list))
    end
    def verify_phase(phase,t,o)
      row=@rows[t[:key]]
      return false unless row&&o==identity&&t[:target]==row[:target]&&attested?(phase,o,t[:key])
      phase==:arrival ? $game_map.map_id==row[:target][0] : physical?(t[:key],t[:interpreter])
    end
    def arrived(cue)
      o=identity
      t=cue[:ticket]
      row=t&&@rows[t[:key]]
      return false unless o&&row&&cue[:scope]==SCOPE&&cue[:cohort]==@cohort&&
        cue[:owner]==o&&cue[:native_map].equal?($game_map)&&cue[:at]==row[:target]
      return true if t[:key]==:city_to_hills||@story.next_event!=:hammerlocke_arrival
      @story.observe(:hammerlocke_arrival,{map:7005,kind: :native_arrival,owner:o[2],starter:o[3],
        from:7055,story_path: :north_city_gate,native_transfer:true,native_cue:cue}.freeze)==true
    end
  end
  private_constant :Binding
end
