# A04ab uses the proven A04z runtime and native Player Touch on a separate
# door. No school actor, save command, campaign state, or persistent opening.
module PaldeaA04abAcademy
  SOUTH=PaldeaA04zSouthGate
  WALK=PaldeaA04ReciprocalNative
  MARKER="MAPID_PALDEA_A04AB_ACADEMY_NATIVE_TWO_WAY_NO_SCENE_OK"
  DOOR=302
  ROWS={
    8002=>[8031,26,9,26,8,15,22,8,8,1668,[301,302].freeze].freeze,
    8031=>[8002,15,22,15,23,26,9,2,2,394,[302].freeze].freeze
  }.freeze

  def self.need(ok,why)
    raise "A04ab Academy: #{why}" unless ok
  end

  def self.event_check(mid,hot=false)
    to,ax,ay,cx,cy,tx,ty,dir,face,barrier,keys=ROWS.fetch(mid)
    need($game_map.map_id==mid && $game_map.events.keys.sort==keys,"wrong academy event inventory")
    e=$game_map.events.fetch(DOOR)
    flag=[mid,DOOR,"D"]
    required=hot ? [[111,0,[12,"PaldeaA04abAcademy.approve_real_touch?"]],
      [201,1,[0,to,tx,ty,face,0]],[412,0,[]],[0,0,[]]] : [[0,0,[]]]
    need([e.x,e.y]==[cx,cy] && e.trigger==(hot ? 1 : 0) &&
         e.character_name.to_s.empty? && $game_self_switches[flag]==hot &&
         e.list.map { |c| [c.code,c.indent,c.parameters] }==required,"unexpected gate command/page")
    e
  end

  def self.approve_real_touch?
    return false unless @ticket && @leg && !@consumed
    return false if $DEBUG || $game_player.through || $game_temp.player_transferring || $game_temp.in_battle
    from=@leg
    _to,_ax,_ay,cx,cy,_tx,_ty,dir=ROWS.fetch(from)
    return false unless WALK.position==[from,cx,cy] && $game_player.direction==dir &&
       $player.object_id==@ticket[:actor] && $player.party.map(&:object_id)==@ticket[:party] &&
       $game_self_switches[[8012,2,"A"]]
    interp=pbMapInterpreter
    ev=event_check(from,true)
    return false unless interp.running? && interp.instance_variable_get(:@event_id)==DOOR &&
                       interp.get_self.equal?(ev)
    @consumed=true
  end

  def self.deny(profile,mid)
    _to,ax,ay,cx,cy,_tx,_ty,dir,_face,wall,_keys=ROWS.fetch(mid)
    e=event_check(mid)
    need(!@leg && !approve_real_touch? && WALK.position==[mid,ax,ay] &&
         SOUTH.raw_table[cx,cy,1]==wall && SOUTH.raw_table[cx,cy,2]==0 && !e.starting,
         "cold door missing or authorized")
    need(WALK.walk(profile,"A04ab cold door #{mid}",[[dir,ax,ay,false]])==[0,1] &&
         !e.starting && !$game_temp.player_transferring,"cold Player Touch attempted a transfer")
    1
  end

  def self.cross(profile,from)
    to,ax,ay,cx,cy,tx,ty,dir,face,wall,_keys=ROWS.fetch(from)
    event=event_check(from)
    need(@ticket && !@leg && WALK.position==[from,ax,ay] &&
         !event.starting && !pbMapInterpreter.running? && !$game_temp.player_transferring,
         "wrong pre-door pose or existing interpreter request")
    table=SOUTH.raw_table
    flag=[from,DOOR,"D"]
    raw_flags=$game_self_switches.instance_variable_get(:@data)
    need(raw_flags.is_a?(Hash) && !raw_flags.key?(flag) &&
         table[cx,cy,1]==wall && table[cx,cy,2]==0,"cold geometry or switch guard missing")
    File.binwrite(File.join(profile,"walk-stage.txt"),"A04ab owned Academy Player Touch #{from} -> #{to}")
    @leg=from
    @consumed=false
    begin
      $game_self_switches[flag]=true
      event.refresh
      need(event_check(from,true).equal?(event),"hot page changed identity")
      table[cx,cy,1]=0
      WALK.move(dir,cx,cy)
      need(event.starting,"ordinary field movement did not trigger the door")
      interp=pbMapInterpreter
      interp.setup_starting_event
      need(interp.running? && interp.instance_variable_get(:@event_id)==DOOR &&
           interp.get_self.equal?(event),"a competing event ran")
      stop=System.uptime+4
      until $game_temp.player_transferring
        interp.update
        need(interp.running? && System.uptime<stop,"no native command 201")
        Graphics.update
      end
      want=[to,tx,ty]
      need(@consumed && [$game_temp.player_new_map_id,$game_temp.player_new_x,$game_temp.player_new_y]==want,
           "wrong or unauthorized Academy transfer")
    ensure
      table[cx,cy,1]=wall
      raw_flags.delete(flag)
      event.refresh
      @leg=nil
      @consumed=false
    end
    need(event_check(from).equal?(event),"origin did not reseal")
    $scene.transfer_player
    interp.update
    need(WALK.position==want && $game_player.direction==face &&
         !$game_temp.player_transferring && !interp.running? &&
         !$game_map.events.values.any?(&:starting),"wrong academy arrival, facing or immediate retrigger")
    event_check(to)
    1
  end

  def self.prove(profile,nonce,label,outcome,party_ids)
    saves=SOUTH.profile_check(profile,nonce)
    need(ENV.fetch("BLUE_PALDEA_A04AB_ACADEMY","0")=="1" && !@ticket && !@leg &&
         SOUTH::EXPECTED[label]==outcome && WALK.position==[8002,26,42] &&
         $game_player.direction==8 && $player.party.map(&:object_id)==party_ids &&
         $game_self_switches[[8012,2,"A"]],"not the exact same-session south-gate arrival")
    snapshot=proc { Marshal.dump([$player.money,$stats.battle_money_gained,$stats.battle_money_lost,
      $bag,$player.party,$player.badge_count,
      [$PokemonGlobal.pokecenterMapId,$PokemonGlobal.pokecenterX,$PokemonGlobal.pokecenterY,$PokemonGlobal.pokecenterDirection]]) }
    original=snapshot.call
    @ticket={actor:$player.object_id,party:party_ids.freeze,outcome:outcome}.freeze
    trace=WALK.walk(profile,"A04ab plaza and six stair tiles",(9..41).to_a.reverse.map { |y| [8,26,y,true] })
    denials=deny(profile,8002)
    touches=cross(profile,8002)
    denials+=deny(profile,8031)
    [[7,3],[8,3],[9,3],[22,3],[23,3],[24,3]].each do |x,y|
      need(SOUTH.raw_table[x,y,1]==394 && SOUTH.raw_table[x,y,2]==391 &&
           !$game_player.passable?(x,y+1,8),"unauthorized school stair")
    end
    inside=WALK.walk(profile,"A04ab to reception without a school event",(9..21).to_a.reverse.map { |y| [8,15,y,true] })
    inside_back=WALK.walk(profile,"A04ab back to inner entrance",(10..22).map { |y| [2,15,y,true] })
    touches+=cross(profile,8031)
    denials+=deny(profile,8002)
    SOUTH.no_other_city_gate
    back=WALK.walk(profile,"A04ab back to south approach",(10..42).map { |y| [2,26,y,true] })
    counts=[trace,inside,inside_back,back]
    need(counts==[[33,0],[13,0],[13,0],[33,0]] && touches==2 && denials==3 &&
         snapshot.call==original && Dir.empty?(saves) && !$game_temp.player_transferring &&
         WALK.position==[8002,26,42] && !approve_real_touch?,"same session or closed state changed")
    File.binwrite(File.join(profile,"academy-#{label}.txt"),
      [nonce,MARKER,label,outcome,92,touches,denials,"8002,26,42","resealed",
       "same_party_wallet_bag_respawn","no_save","no_school_scene"].join("\n")+"\n")
  ensure
    @ticket=nil
    @leg=nil
    @consumed=false
  end
end
