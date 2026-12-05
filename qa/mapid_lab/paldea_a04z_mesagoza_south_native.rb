# A04z QA-only physical paired gate witness. No persistent world mutation.
load "Data/paldea_a04_roundtrip_native.rb"

module PaldeaA04zSouthGate
  WALK=PaldeaA04ReciprocalNative
  MARKER="MAPID_PALDEA_A04Z_MESAGOZA_SOUTH_NATIVE_WIN_LOSS_ROUNDTRIP_OK"
  GATE=301
  CAP=1668
  ENDS={
    8012=>[8002,28,1,28,0,26,42,8,8].freeze,
    8002=>[8012,26,42,26,43,28,1,2,2].freeze
  }.freeze
  KEYS={8012=>[1,2,301].freeze,8002=>[301].freeze}.freeze
  EXPECTED={"fuecoco_win"=>1,"quaxly_loss"=>2}.freeze

  def self.need(ok,why)
    raise "A04z south gate: #{why}" unless ok
  end

  def self.profile_check(profile,nonce)
    saves=File.realpath(File.join(profile,"saves"))
    need(ENV.fetch("BLUE_PALDEA_A04Z_SOUTH_GATE","0")=="1" &&
         File.basename(profile).casecmp?("blue-paldea-nemona-fight-profile") &&
         nonce.match?(/\A[0-9a-f]{24}\z/) && File.dirname(saves).casecmp?(profile) &&
         File.realpath(SaveData::SAVE_DIR).casecmp?(saves) && Dir.empty?(saves),
         "not the exact disposable fixture")
    saves
  end

  def self.raw_table
    map=$game_map.instance_variable_get(:@map)
    need(map.is_a?(RPG::Map) && map.data.is_a?(Table),"no owned native map data")
    map.data
  end

  def self.event_check(mid,hot=false)
    row=ENDS.fetch(mid)
    academy=(mid==8002 && ENV.fetch("BLUE_PALDEA_A04AB_ACADEMY","0")=="1")
    keys=academy ? [301,302] : KEYS.fetch(mid)
    need($game_map.map_id==mid && $game_map.events.keys.sort==keys,"wrong fixture map or event inventory")
    event=$game_map.events.fetch(GATE)
    want=[0,row[0],row[5],row[6],row[8],0]
    key=[mid,GATE,"D"]
    commands=hot ? [[111,0,[12,"PaldeaA04zSouthGate.approve_real_touch?"]],[201,1,want],[412,0,[]],[0,0,[]]] : [[0,0,[]]]
    need([event.x,event.y]==row[3,2] && event.trigger==(hot ? 1 : 0) && event.character_name.to_s.empty? &&
         $game_self_switches[key]==hot && event.list.map { |c| [c.code,c.indent,c.parameters] }==commands,
         "gate event's cold or exact guarded hot page changed")
    event
  end

  def self.approve_real_touch?
    return false unless @ticket && @leg && !@consumed
    return false if $DEBUG || $game_player.through || $game_temp.player_transferring || $game_temp.in_battle
    from=@leg
    row=ENDS.fetch(from)
    return false unless WALK.position==[from,row[3],row[4]] &&
                        $game_player.direction==row[7] &&
                        $player.object_id==@ticket[:hero] &&
                        $player.party.map(&:object_id)==@ticket[:party] &&
                        [1,2].include?(@ticket[:outcome]) && $game_self_switches[[8012,2,"A"]]
    interp=pbMapInterpreter
    event=event_check(from,true)
    return false unless interp.running? && interp.instance_variable_get(:@event_id)==GATE &&
                        interp.get_self.equal?(event)
    @consumed=true
  end

  def self.probe_closed(profile,phase)
    need(!@ticket && !@leg && WALK.position==[8012,28,1],"cold gate at wrong location or armed")
    event=event_check(8012)
    need(raw_table[28,0,1]==CAP && !event.starting && !approve_real_touch?,
         "cold or resealed gate was authorized")
    trace=WALK.walk(profile,phase,[[8,28,1,false]])
    need(trace==[0,1] && !event.starting && !$game_temp.player_transferring,
         "closed cap allowed a movement or an interpreter request")
    @denials=(@denials || 0)+1
  end

  def self.no_other_city_gate
    # These checks inspect the original barriers and native passability, not a scripted jump to them.
    [[1,26,0,26,4],[52,26,53,26,6],[26,9,26,8,8]].each do |sx,sy,cx,cy,dir|
      need(raw_table[cx,cy,1]==CAP && raw_table[cx,cy,2]==0 &&
           !$game_player.passable?(sx,sy,dir),"a gate outside the south pair opened")
    end
  end

  def self.cross(profile,from)
    to,ax,ay,cx,cy,tx,ty,dir,arrive=ENDS.fetch(from)
    event=event_check(from)
    need(@ticket && !@leg && WALK.position==[from,ax,ay] &&
         !event.starting && !pbMapInterpreter.running? && !$game_temp.player_transferring,
         "wrong pre-touch approach, another event is running, or native receipt is cold")
    table=raw_table
    need(table[cx,cy,1]==CAP && table[cx,cy,2]==0,"start cap is not the one verified barrier")
    note=File.join(profile,"walk-stage.txt")
    File.binwrite(note,"A04z owned touch #{from} (#{cx},#{cy}) -> #{to}")
    flag=[from,GATE,"D"]
    actual_switches=$game_self_switches.instance_variable_get(:@data)
    need(actual_switches.is_a?(Hash) && !actual_switches.key?(flag),"arena used a prior temporary flag")
    @leg=from
    @consumed=false
    begin
      $game_self_switches[flag]=true
      event.refresh
      need(event_check(from,true).equal?(event),"activated another event")
      table[cx,cy,1]=0
      WALK.move(dir,cx,cy)
      need(event.starting,"normal movement did not start Player Touch")
      interp=pbMapInterpreter
      interp.setup_starting_event
      need(interp.running? && interp.instance_variable_get(:@event_id)==GATE && interp.get_self.equal?(event),
           "a neighboring event was selected")
      end_at=System.uptime+4
      until $game_temp.player_transferring
        interp.update
        need(interp.running? && System.uptime<end_at,"exact touch did not issue native command 201")
        Graphics.update
      end
      want=[to,tx,ty]
      need(@consumed && [$game_temp.player_new_map_id,$game_temp.player_new_x,$game_temp.player_new_y]==want,
           "unowned authorization or transfer target")
    ensure
      table[cx,cy,1]=CAP
      actual_switches.delete(flag)
      event.refresh
      @leg=nil
      @consumed=false
    end
    need(event_check(from).equal?(event),"origin did not return to its cold page")
    $scene.transfer_player
    interp.update
    need(WALK.position==want && !$game_temp.player_transferring && !interp.running? &&
         $game_player.direction==arrive && !$game_map.events.values.any?(&:starting),
         "native touch did not arrive safely or caused an immediate second event")
    event_check(to)
    1
  end

  def self.prove(profile,nonce,label,track,party_ids)
    saves=profile_check(profile,nonce)
    want=EXPECTED.fetch(label)
    need(@denials==2 && !@ticket && !@leg && WALK.position==[8012,28,1] &&
         track[:result]==want && track[:invoked]==1 && track[:starts]==1 && track[:commands]>0 &&
         track[:ended]==[[want,true]] && track[:raw_scene_decisions]==[[want,want]] &&
         track[:tera]==[[:PAWMI,:ELECTRIC]] &&
         $game_self_switches[[8012,2,"A"]] && $player.party.map(&:object_id)==party_ids &&
         $player.able_pokemon_count==1 && !pbMapInterpreter.running?,
         "no independently witnessed actual end of the owned Nemona event")
    guard=proc { Marshal.dump([$player.money,$stats.battle_money_gained,$stats.battle_money_lost,
      $bag,$player.party,$player.badge_count,
      [$PokemonGlobal.pokecenterMapId,$PokemonGlobal.pokecenterX,$PokemonGlobal.pokecenterY,$PokemonGlobal.pokecenterDirection]]) }
    before=guard.call
    @ticket={hero:$player.object_id,party:party_ids.freeze,outcome:want}.freeze
    count=cross(profile,8012)
    no_other_city_gate
    if ENV.fetch("BLUE_PALDEA_A04AB_ACADEMY","0")=="1"
      PaldeaA04abAcademy.prove(profile,nonce,label,want,party_ids)
      no_other_city_gate
    end
    count+=cross(profile,8002)
    @ticket=nil
    probe_closed(profile,"A04z verify return cap resealed")
    need(count==2 && @denials==3 && guard.call==before && Dir.empty?(saves) &&
         $player.party.map(&:object_id)==party_ids && !approve_real_touch? &&
         $game_self_switches[[8012,2,"A"]] && track[:invoked]==1,
         "reciprocal walk changed party, wallet, bag, respawn, saves or scene receipt")
    File.binwrite(File.join(profile,"south-#{label}.txt"),
      [nonce,MARKER,label,want,2,3,"8012,28,1","sealed_again","same_party_wallet_bag_respawn","no_save"].join("\n")+"\n")
    puts "#{MARKER} #{label} result=#{want} physical_touch_transfers=2 closed_denials=3 resealed=1"
  ensure
    @ticket=nil
    @leg=nil
    @consumed=false
  end
end
