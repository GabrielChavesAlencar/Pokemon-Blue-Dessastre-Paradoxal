# Disposable A04o route observer. No transfer shortcuts or campaign logic.
load "Data/paldea_a04_roundtrip_native.rb"

module PaldeaA04oNativeRoad
  WALK=PaldeaA04ReciprocalNative
  MARKER="MAPID_PALDEA_A04O_NATIVE_LOS_PLATOS_NEMONA_TOUCH_RETURN_OK"
  SEED=[8001,27,11].freeze
  LINKS=[
    [8001,8012,3,[21,1],[21,0],[36,27],8,8],
    [8012,8001,103,[36,27],[36,28],[21,1],2,2]
  ].freeze
  LOCAL_KEYS={8001=>[1,2,3],8012=>[1,2,101,102,103]}.freeze

  def self.need(ok,why); raise "A04o native road: #{why}" unless ok; end

  def self.sealed_input
    a=load_data("Data/blue-paldea-a04o-native-route.dat")
    need(a.is_a?(Array) && a.length==6 && [a[1],a[4]]==LINKS &&
         [a[0],a[2],a[3],a[5]].map(&:length)==[16,34,33,16],
         "wrong endpoints or unaudited paths")
    a
  end

  def self.trail(profile,name,rows)
    trace=WALK.walk(profile,name,rows.map { |r| [*r,true] })
    need(trace==[rows.length,0],"physical movement proof changed")
    trace[0]
  end

  def self.local_keys(map)
    base=LOCAL_KEYS.fetch(map)
    return [*base,201] if map==8001 && ENV.fetch("BLUE_PALDEA_A04R_WITH_NURSE","0")=="1"
    base
  end

  def self.cross(row,profile)
    from,to,eid,approach,cap,destination,d,arrive_facing=row
    File.binwrite(File.join(profile,"walk-stage.txt"),"A04o touch #{from} event #{eid} -> #{to}")
    need(WALK.position==[from,*approach] && $game_map.events.keys.sort==local_keys(from),
         "old road/event owner is missing")
    event=$game_map.events.fetch(eid)
    need(event.trigger==1 && [event.x,event.y]==cap && !event.starting &&
         event.list.map(&:code)==[201,0],"crossing is not the exact original Player Touch")
    WALK.move(d,*cap)
    need(event.starting,"physical walk did not touch crossing")
    interpreter=pbMapInterpreter
    need(!interpreter.running?,"a competing event started first")
    interpreter.setup_starting_event
    need(interpreter.running? && interpreter.instance_variable_get(:@event_id)==eid,
         "a competing event was selected")
    deadline=System.uptime+4
    until $game_temp.player_transferring
      interpreter.update
      need(interpreter.running? && System.uptime<deadline,"never issued the real transfer")
      Graphics.update
    end
    want=[to,*destination]
    need([$game_temp.player_new_map_id,$game_temp.player_new_x,$game_temp.player_new_y]==want,
         "wrong native arrival request")
    $scene.transfer_player
    interpreter.update
    need(WALK.position==want && !$game_temp.player_transferring && !interpreter.running? &&
         $game_player.direction==arrive_facing && $game_map.events.keys.sort==local_keys(to) &&
         !$game_map.events.values.any?(&:starting),"wrong arrival or retrigger")
    1
  end

  def self.before_battle(profile,path)
    need(WALK.position==SEED,"wrong Los Platos seed; no scripted jump permitted")
    until_gate=trail(profile,"town outbound",path[0])+cross(path[1],profile)+
        trail(profile,"Area One approach",path[2])
    need(until_gate==51 && WALK.position==[8012,28,1],"wrong physical path to the closed gate")
    until_gate
  end

  def self.after_battle(profile,path,first_count,nonce)
    need(first_count==51 && WALK.position==[8012,28,2],"battle or revisita teleported the player")
    moves=first_count+3+trail(profile,"Area One return",path[3])+cross(path[4],profile)+
          trail(profile,"Los Platos final return",path[5])
    need(moves==104 && WALK.position==SEED,"failed physical roundtrip with battle and quiet revisit")
    File.binwrite(File.join(profile,"roundtrip-ok.txt"),[nonce,MARKER,moves,2,2].join(","))
  end
end
