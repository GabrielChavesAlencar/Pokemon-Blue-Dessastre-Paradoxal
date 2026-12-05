# Not a production plugin. No runner calls this parked probe before review.
module PaldeaA03lHomeNative
  WALK = PaldeaA04ReciprocalNative
  PROFILE = "blue-paldea-home-8027-disposable-profile"
  BRANCH = "refs/heads/qa/mapid-paldea-a03l-player-home-native-draft"
  MARKER = "MAPID_PALDEA_A03L_HOME_NATIVE_ROUNDTRIP_NO_OWNER_OK"
  ROWS = {
    401 => [8027,16,19,6,17,19,8027,26,4,2,394,391].freeze,
    402 => [8027,26,4,8,26,3,8027,16,19,4,394,391].freeze,
    403 => [8027,26,24,2,26,25,8000,10,12,2,394,0].freeze,
    404 => [8000,10,12,8,10,11,8027,26,24,8,1994,0].freeze,
  }.freeze
  KEYS = {8027 => [401,402,403].freeze, 8000 => [404].freeze}.freeze

  def self.need(ok, message)
    raise "A03l home: #{message}" unless ok
  end

  def self.intro_ids
    return [] unless ENV["GITHUB_REPOSITORY"]=="GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal" &&
      ENV["GITHUB_ACTIONS"]=="true" && ENV["RUNNER_ENVIRONMENT"]=="github-hosted"
    case ENV["GITHUB_REF"]
    when "refs/heads/qa/mapid-paldea-a03p-first-mom-native-draft"
      return [451] if ENV["BLUE_PALDEA_A03P_FIRST_MOM"]=="1" && ENV["BLUE_PALDEA_A03Q_CLAVELL"]!="1" &&
        ENV["BLUE_PALDEA_A03R_EQUIPMENT"]!="1"
    when "refs/heads/qa/mapid-paldea-a03q-clavell-source"
      return [451,452] if ENV["BLUE_PALDEA_A03Q_CLAVELL"]=="1" && ENV["BLUE_PALDEA_A03P_FIRST_MOM"]!="1" &&
        ENV["BLUE_PALDEA_A03R_EQUIPMENT"]!="1"
    when "refs/heads/qa/mapid-paldea-a03r-equipment-desk-source"
      return [451,452,453] if ENV["BLUE_PALDEA_A03R_EQUIPMENT"]=="1" && ENV["BLUE_PALDEA_A03Q_CLAVELL"]!="1" &&
        ENV["BLUE_PALDEA_A03P_FIRST_MOM"]!="1"
    end
    []
  end

  def self.event_for(key,hot=false)
    mid,_x,_y,_d,cx,cy,to,tx,ty,dir=ROWS.fetch(key)
    keys=KEYS.fetch(mid)
    if mid==8027
      intro_ids.each do |id|
        e=$game_map.events[id]
        ax,ay={451=>[22,8],452=>[22,16],453=>[9,5]}.fetch(id)
        need(e && [e.x,e.y,e.trigger,e.tile_id]==[ax,ay,0,0] &&
          e.character_name.to_s.empty? && !e.starting && !$game_self_switches[[mid,id,"C"]] &&
          e.list.map { |op| [op.code,op.indent,op.parameters] }==[[0,0,[]]],
          "prologue cold page #{id} does not match the exact house fixture")
      end
      keys=keys+intro_ids
    end
    need($game_map.map_id==mid && $game_map.events.keys.sort==keys,"incorrect room/event owner")
    e=$game_map.events.fetch(key)
    required=hot ? [[111,0,[12,"PaldeaA03lHomeNative.approve_real_touch?"]],
                    [201,1,[0,to,tx,ty,dir,0]],[412,0,[]],[0,0,[]]] : [[0,0,[]]]
    need([e.x,e.y]==[cx,cy] && e.trigger==(hot ? 1 : 0) &&
         e.character_name.to_s.empty? && $game_self_switches[[mid,key,"D"]]==hot &&
         e.list.map { |c| [c.code,c.indent,c.parameters] }==required,"unexpected cold/hot door logic")
    e
  end

  def self.approve_real_touch?
    return false unless @identity && @leg && !@consumed && !$DEBUG && !$game_player.through &&
                        !$game_temp.player_transferring && !$game_temp.in_battle
    mid,_x,_y,key_dir,cx,cy=ROWS.fetch(@leg)
    return false unless WALK.position==[mid,cx,cy] && $game_player.direction==key_dir &&
       $player.object_id==@identity[0] && $player.party.map(&:object_id)==@identity[1]
    interp=pbMapInterpreter
    e=event_for(@leg,true)
    return false unless interp.running? && interp.instance_variable_get(:@event_id)==@leg && interp.get_self.equal?(e)
    @consumed=true
  end

  def self.table
    map=$game_map.instance_variable_get(:@map)
    need(map.is_a?(RPG::Map) && map.data.is_a?(Table),"native table missing")
    map.data
  end

  def self.deny(profile,key)
    mid,x,y,d,cx,cy,_to,_tx,_ty,_dir,block,upper=ROWS.fetch(key)
    e=event_for(key)
    need(WALK.position==[mid,x,y] && !@leg && !approve_real_touch? &&
         table[cx,cy,1]==block && table[cx,cy,2]==upper && !e.starting,"cold sealed geometry drift")
    need(WALK.walk(profile,"A03l cold cap #{key}",[[d,x,y,false]])==[0,1] &&
         !e.starting && !$game_temp.player_transferring,"a cold attempt transferred")
    1
  end

  def self.cross(profile,key)
    mid,x,y,d,cx,cy,to,tx,ty,dir,block,upper=ROWS.fetch(key)
    e=event_for(key)
    source=table
    flags=$game_self_switches.instance_variable_get(:@data)
    flag=[mid,key,"D"]
    need(@identity && !@leg && WALK.position==[mid,x,y] && flags.is_a?(Hash) &&
         !flags.key?(flag) && source[cx,cy,1]==block && source[cx,cy,2]==upper &&
         !e.starting && !pbMapInterpreter.running?,"wrong pre-door pose, cap or flags")
    File.binwrite(File.join(profile,"walk-stage.txt"),"A03l field fixture cap #{key}")
    @leg=key
    @consumed=false
    begin
      $game_self_switches[flag]=true
      e.refresh
      need(event_for(key,true).equal?(e),"active event lost identity")
      source[cx,cy,1]=0
      WALK.move(d,cx,cy)
      need(e.starting,"ordinary field movement did not start Player Touch")
      interp=pbMapInterpreter
      interp.setup_starting_event
      need(interp.running? && interp.instance_variable_get(:@event_id)==key && interp.get_self.equal?(e),
           "another event executed instead of the guarded cap")
      stop=System.uptime+4
      until $game_temp.player_transferring
        interp.update
        need(interp.running? && System.uptime<stop,"native command 201 did not run")
        Graphics.update
      end
      want=[to,tx,ty]
      need(@consumed && [$game_temp.player_new_map_id,$game_temp.player_new_x,$game_temp.player_new_y]==want,
           "unauthorized or wrong destination")
    ensure
      source[cx,cy,1]=block
      flags.delete(flag)
      e.refresh
      @leg=nil
      @consumed=false
    end
    need(event_for(key).equal?(e),"origin did not close again")
    $scene.transfer_player
    interp.update
    need(WALK.position==want && $game_player.direction==dir &&
         !$game_temp.player_transferring && !interp.running? && !$game_map.events.values.any?(&:starting),
         "wrong arrival or instant retrigger")
    1
  end

  def self.walk_to_first_mom(profile)
    need(intro_ids.include?(451) && ENV["BLUE_PALDEA_HOME_PROLOGUE_QA"]=="1" &&
      File.basename(profile).casecmp?("blue-paldea-prologue-action-profile") &&
      WALK.position==[8027,9,6] && $player.party.empty? && !@identity && !@leg,
      "not the isolated physical start of the Mom route")
    fixture=load_data("Data/blue-paldea-home-native-route.dat")
    needed=(5..9).map { |y| [2,26,y,true] }+(22..25).to_a.reverse.map { |x| [4,x,9,true] }
    need(fixture[0]==ROWS && fixture[1].fetch("down")[1].take(9)==needed,
      "route to first Mom differs from A03l")
    @identity=[$player.object_id,$player.party.map(&:object_id).freeze].freeze
    up=WALK.walk(profile,"A03p bedroom to upper stair",fixture[1].fetch("up")[1])
    refusals=deny(profile,401)
    touches=cross(profile,401)
    refusals+=deny(profile,402)
    down=WALK.walk(profile,"A03p floor to kitchen",needed)
    $game_player.turn_generic(8)
    need(up==[20,0] && down==[9,0] && touches==1 && refusals==2 &&
      WALK.position==[8027,22,9] && $game_player.direction==8 && !pbMapInterpreter.running? &&
      !$game_temp.player_transferring && !$game_map.events.values.any?(&:starting),
      "first Mom approach was not walked in the engine")
    [29,touches,refusals]
  ensure
    @identity=nil
    @leg=nil
    @consumed=false
  end

  def self.reverse_stair_for_desk(profile)
    need(intro_ids==[451,452,453] && ENV["BLUE_PALDEA_HOME_PROLOGUE_QA"]=="1" &&
      File.basename(profile).casecmp?("blue-paldea-prologue-action-profile") &&
      WALK.position==[8027,26,4] && $player.party.empty? && !@identity && !@leg,
      "not the isolated route back to the equipment desk")
    @identity=[$player.object_id,$player.party.map(&:object_id).freeze].freeze
    refusals=deny(profile,402)
    stair=cross(profile,402)
    refusals+=deny(profile,401)
    need(WALK.position==[8027,16,19] && stair==1 && refusals==2 && !pbMapInterpreter.running?,
      "the verified reverse Player Touch stair did not reach upstairs")
    [stair,refusals]
  ensure
    @identity=nil
    @leg=nil
    @consumed=false
  end

  def self.prove(profile,nonce)
    profile=File.realpath(profile)
    saves=File.realpath(File.join(profile,"saves"))
    need(ENV["GITHUB_ACTIONS"]=="true" && ENV["RUNNER_ENVIRONMENT"]=="github-hosted" &&
         ENV["GITHUB_REPOSITORY"]=="GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal" &&
         ENV["GITHUB_REF"]==BRANCH && ENV["BLUE_PALDEA_HOME_8027_QA"]=="1" &&
         File.basename(profile).casecmp?(PROFILE) && nonce.match?(/\A[0-9a-f]{24}\z/) &&
         File.dirname(saves).casecmp?(profile) && File.realpath(SaveData::SAVE_DIR).casecmp?(saves) &&
         Dir.empty?(saves) && WALK.position==[8027,9,6] && $scene.is_a?(Scene_Map) &&
         !$DEBUG && !$game_player.through && !@identity && !@leg,
         "not the separately staged no-save renderer profile")
    fixture=load_data("Data/blue-paldea-home-native-route.dat")
    need(fixture[0]==ROWS && fixture[1].keys.sort==%w[down porch up],"wrong light route proof")
    routes=fixture[1]
    snapshot=proc { Marshal.dump([$player.money,$bag,$player.party,$player.badge_count,$PokemonGlobal.blue_regions,
      [$PokemonGlobal.pokecenterMapId,$PokemonGlobal.pokecenterX,$PokemonGlobal.pokecenterY,$PokemonGlobal.pokecenterDirection]]) }
    initial=snapshot.call
    @identity=[$player.object_id,$player.party.map(&:object_id).freeze].freeze
    up=WALK.walk(profile,"A03l upstairs",routes.fetch("up")[1])
    caps=deny(profile,401)
    touches=cross(profile,401)
    caps+=deny(profile,402)
    down=WALK.walk(profile,"A03l entryway",routes.fetch("down")[1])
    caps+=deny(profile,403)
    touches+=cross(profile,403)
    caps+=deny(profile,404)
    porch=WALK.walk(profile,"A03l outside",routes.fetch("porch")[1])
    porch_back=WALK.walk(profile,"A03l front of house",routes.fetch("porch")[2])
    touches+=cross(profile,404)
    caps+=deny(profile,403)
    down_back=WALK.walk(profile,"A03l return downstairs",routes.fetch("down")[2])
    touches+=cross(profile,402)
    caps+=deny(profile,401)
    up_back=WALK.walk(profile,"A03l return upstairs",routes.fetch("up")[2])
    need([up,down,porch,porch_back,down_back,up_back]==[[20,0],[28,0],[5,0],[5,0],[28,0],[20,0]] &&
         touches==4 && caps==6 && Dir.empty?(saves) && snapshot.call==initial &&
         WALK.position==[8027,9,6] && !approve_real_touch?,
         "native proof diverged, created state or wrote a save")
    File.binwrite(File.join(profile,"home-8027-ok.txt"),
     [nonce,MARKER,"106","4","6","2 floors","no_owner_change","no_save"].join("\n")+"\n")
  ensure
    @identity=nil
    @leg=nil
    @consumed=false
  end
end
