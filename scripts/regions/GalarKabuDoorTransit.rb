# Candidate-only command-201 gateway for Kabu's three exact physical paths.
module BlueGalarKabuDoorTransit
  PINS={}.freeze
  SCOPE=:kabu_mission_transit
  POSES={
    lobby_to_mission:[7101,7340,[12,2],[12,3,8],"GALAR_CEREMONY_LOBBY_ARENA"],
    mission_to_lobby:[nil,7363,[16,27],[16,26,2],"GALAR_KABU_MISSION_ENTRY"],
    mission_to_arena:[nil,7364,[16,0],[16,1,8],"GALAR_KABU_MISSION_FINISH"]
  }.transform_values{|r|r.map{|v|v.nil?||v.is_a?(Integer) ? v : v.freeze}.freeze}.freeze
  SOURCE_KEYS={lobby_main: :lobby_to_mission,mission_retreat: :mission_to_lobby,mission_finish: :mission_to_arena}.freeze
  def self.prepare(cohort:,mission:,map_pins:,policy:,owner:,phase:,verify:,on_arrival:,entry_action:)
    return nil unless PINS.key?(cohort)&&mission.is_a?(Integer)&&mission.between?(7940,7959)&&
      map_pins.is_a?(Hash)&&map_pins.keys.sort==[7101,7103,mission].sort&&
      map_pins.values.all?{|v|v.is_a?(String)&&v.match?(/\A[a-f0-9]{64}\z/)}&&
      policy.respond_to?(:request)&&[owner,phase,verify,on_arrival,entry_action].all?{|v|v.is_a?(Proc)}
    geometry={lobby_to_mission:[7101,mission,16,26,8],mission_to_lobby:[mission,7101,12,3,2],
      mission_to_arena:[mission,7103,19,27,8]}.transform_values(&:freeze).freeze
    rows=geometry.sort.map{|k,v|[k,*v].join(",")}+map_pins.sort.map{|k,v|[k,v].join(",")}
    return nil unless PINS[cohort]==BlueGalarRailEngineEnvelope.sha256((["galar:kabu:doors:v1"]+rows).join("\n"))
    Binding.new(cohort,mission,map_pins.transform_values{|v|v.dup.freeze}.freeze,geometry,
      policy,owner,phase,verify,on_arrival,entry_action)
  end
  def self.publish!(b)
    return false if @active||!b.is_a?(Binding)||!b.register!
    @active=b
    true
  end
  def self.handles?(k)
    @active&&@active.handles?(k)==true
  end
  def self.authorize!(k,i)
    @active&&@active.authorize!(k,i)==true
  end
  class Binding
    def initialize(cohort,mission,pins,geo,policy,owner,phase,verify,arrive,action)
      @cohort,@mission,@pins,@geo,@policy,@owner,@phase,@verify,@arrive,@action=
        cohort,mission,pins,geo,policy,owner,phase,verify,arrive,action
    end
    def register!
      BlueGalarNativeActionTransit.configure!(scope:SCOPE,cohort:@cohort,qualified_routes:@geo,
        verify:method(:verify_phase).to_proc,accepted:method(:arrived).to_proc)
    end
    def handles?(k)
      o=identity
      k==:lobby_main&&o&&$game_map.map_id==7101&&@phase.call(o)==:fire_challenge
    end
    def authorize!(k,i)
      key=SOURCE_KEYS[k]
      o=identity
      return false unless o&&key&&physical?(key,i)
      t={key:key,source:$game_map,identity:o,owner:o,interpreter:i,target:@geo[key][1,4].freeze}.freeze
      # At the same authored south contact, the room host can start the
      # mission or return a real user choice to retreat, never both.
      return false if k==:mission_retreat&&@action.call(o,i)!=:retreat
      return false unless @policy.request(k,t)==key&&identity==o&&physical?(key,i)
      BlueGalarNativeActionTransit.arm(SCOPE,t)==true
    end
    private
    def identity
      o=@owner.call
      o if $game_map&&$PokemonGlobal&&$player&&o.is_a?(Array)&&o.size==4&&
        o[0].equal?($PokemonGlobal)&&o[1].equal?($player)&&o[2]==$player.id&&o[3].is_a?(Integer)
    end
    def physical?(k,i)
      id,event,cap,pose,name=POSES.fetch(k)
      m=$game_map
      return false unless m&&m.map_id==(id||@mission)&&i&&$game_system&&i.equal?($game_system.map_interpreter)&&
        i.running?&&$game_player&&[$game_player.x,$game_player.y,$game_player.direction]==pose
      e=m.events[event]
      !!(e&&e.equal?(i.get_self)&&e.id==event&&e.map_id==m.map_id&&[e.x,e.y]==cap&&e.trigger==0&&e.name==name&&
        e.list.equal?(i.instance_variable_get(:@list)))
    end
    def verify_phase(phase,t,o)
      g=@geo[t[:key]]
      return false unless g&&o==identity&&t[:target]==g[1,4]&&@phase.call(o)==:fire_challenge
      mid=phase==:arrival ? g[1] : g[0]
      $game_map.map_id==mid&&@verify.call(phase,$game_map,mid,@pins.fetch(mid),t,o)==true&&
        (phase==:arrival||t[:source].equal?($game_map)&&physical?(t[:key],t[:interpreter]))
    end
    def arrived(cue)
      o=identity
      key=cue[:ticket][:key]
      g=@geo[key]
      o&&g&&cue[:scope]==SCOPE&&cue[:cohort]==@cohort&&cue[:owner]==o&&
        cue[:native_map].equal?($game_map)&&cue[:at]==g[1,4]&&@arrive.call(key,cue,o)==true
    end
  end
  private_constant :Binding
end
