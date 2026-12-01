# Physical donor façade and bounded HGSS first-guard timing, no battle or award.
load "Data/blue-johto-burned-b1f-helper.rb"
module JohtoEcruteakGymVestibuleCheck
  O=JohtoOpeningNativeCheck
  H=JohtoEcruteakBurnedVestibuleCheck
  PHASE="Data/blue-johto-azalea-phase.txt".freeze
  ECR="Data/blue-johto-r36-r37-ecruteak.rb".freeze
  LF=10.chr.freeze
  AWAKEN="burned_tower_beasts_awakened".freeze
  RULE='!$game_self_switches[[$game_map.map_id,2,"A"]] && BlueJohtoEcruteak.progress&.fetch("burned_tower_beasts_awakened",false)!=true'.freeze
  HOME=[37,61].freeze
  DOOR=[25,55].freeze
  STREET=[25,56].freeze
  LAND=[16,52].freeze
  GUARD=[16,51].freeze
  POINT=[16,50].freeze
  EXIT=[16,53].freeze

  def self.need(ok,msg); O.require!(ok,"Ecruteak Gym QA: #{msg}"); end
  def self.phase(name); File.binwrite(PHASE,name); end

  def self.decode(raw)
    a=raw.split(LF,-1)
    need(raw.bytesize<=240 && a.size==4 && a[0]=="JOHTO_ECR_GYM_CONFIG_V1" &&
         a[3]=="" && a[1].bytesize==24 && a[1].delete("0123456789abcdef").empty?,"Wire inválido")
    ids=O.integers(a[2],3)
    need(ids.uniq.size==3 && ids.all? { |i| (800...1000).cover?(i) },"IDs fora da fixture")
    [a[1],ids]
  end

  def self.transfer(scene,map,id,xy,target,dest,dir)
    result=O.cross(scene,{"source"=>map,"event"=>id,"threshold"=>xy,"destination"=>target,"arrival"=>dest},dry:true)
    need(O.position==[target,*dest] && $game_player.direction==dir &&
         $map_factory.maps.compact.map(&:map_id)==[target],"Chegada nativa divergiu")
    [result["steps"],[*result["touched"],*result["arrived"]]]
  end

  def self.assert_gym(city,room)
    need($game_map.map_id==room && [$game_map.width,$game_map.height]==[22,55] &&
         $game_map.events.sort.map { |id,e| [id,e.x,e.y] }==[[1,*EXIT],[2,*GUARD]],
         "Vestíbulo contém saída/NPC indevido")
    e=$game_map.events.fetch(2); ret=$game_map.events.fetch(1)
    need(e.trigger==1 && e.through && e.list.map(&:code)==[111,123,201,0,412,0] &&
         e.list[0].parameters==[12,RULE] && e.list[1].parameters==["A",0] &&
         e.list[2].parameters==[0,city,*STREET,2,0] &&
         ret.list.map(&:code)==[201,0] && ret.list[0].parameters==[0,city,*STREET,2,0],
         "Regra da primeira expulsão ou saída normal divergiu")
  end

  def self.enter(scene,city,room)
    ev=$game_map.events.fetch(2)
    need($game_map.events.keys.sort==[1,2] && ev.list.map(&:code)==[201,0] &&
         ev.list[0].parameters==[0,room,*LAND,8,0],"Fachada não usa a porta incondicional")
    out=transfer(scene,city,2,DOOR,room,LAND,8)
    assert_gym(city,room)
    out
  end

  def self.guard_without_transfer(room,dir)
    steps=H.step_check(dir,[room,*GUARD])
    H.interpret_without_transfer($game_map.events.fetch(2))
    steps
  end

  def self.scenario(city,room,post)
    # Second independent New Game: stock unload, then stock Game.start_new.
    SaveData.mark_values_as_unloaded if post
    O.start_new
    need(O.position==[city,*HOME] && $PokemonGlobal.blue_regions.nil? &&
         $player.party.empty? && ($player.autosave_steps||0)==0 && !$game_switches[96] &&
         $game_self_switches.instance_variable_get(:@data)=={} && Dir.empty?(SaveData::SAVE_DIR),
         "Perfil sintético de uma fase contaminou outra")
    story=BlueJohtoEcruteak
    state=BlueRegions.new_state("JOHTO")
    $PokemonGlobal.blue_regions=state
    flags=story.progress
    need(flags.empty? && BlueRegions.award(state,"JOHTO","PLAIN"),"Contexto regional incompatível")
    flags.merge!("ecruteak_visited"=>true,"burned_tower_entered"=>true,"burned_tower_rival_defeated"=>true)
    flags[AWAKEN]=true if post # Actual V29 receipt only; not a newly played awakening.
    expected=flags.dup
    need(story.earned?("PLAIN") && !story.fog_earned? && !story.trainers_ready? &&
         !File.exist?(story::READY_FILE) && !File.exist?(story::SURF_REWARD_FILE),"Guardas ou backend adiantados")
    bag=Marshal.dump($bag); switches=Marshal.dump($game_switches)
    badges=$player.badges.dup; cash=$player.money; distance=$stats.distance_walked
    scene=Scene_Map.new
    $scene=scene
    scene.createSpritesets
    Graphics.transition(0)
    O.begin_autosave_audit(0)
    legs=[O.dry_walk([city,*STREET])]
    steps,entered=enter(scene,city,room)
    legs<<steps
    if post
      phase("ECRUTEAK_GYM_POSTAWAKENING_NATIVE_CHECKPOINT")
      legs<<guard_without_transfer(room,8)
      legs<<H.step_check(8,[room,*POINT])
      need(!$game_player.passable?(*POINT,8) && !$game_player.passable?(*POINT,4) &&
           !$game_player.passable?(*POINT,6) && !$game_self_switches[[room,2,"A"]],"Outro recinto foi liberado")
      checkpoint=[*O.position,($game_self_switches[[room,2,"A"]] ? 1 : 0),(flags[AWAKEN]==true ? 1 : 0)]
      legs<<guard_without_transfer(room,2)
      phase("ECRUTEAK_GYM_NATIVE_RETURN")
      steps,out=transfer(scene,room,1,EXIT,city,STREET,2)
      legs<<steps
      legs<<O.dry_walk([city,*HOME])
      need(O.position==[city,*HOME] && legs==[17,1,1,1,1,2,17],"Ida/volta pós-despertar mudou")
      witness=[legs,entered,checkpoint,out]
      self_switches={}
    else
      phase("ECRUTEAK_GYM_FIRST_NATIVE_EJECTION")
      steps,ejected=transfer(scene,room,2,GUARD,city,STREET,2)
      legs<<steps
      need($game_self_switches[[room,2,"A"]] && !flags[AWAKEN],"Sem a recusa original única")
      phase("ECRUTEAK_GYM_PREAWAKENING_REENTRY_NO_DUPLICATE")
      legs<<enter(scene,city,room)[0]
      legs<<guard_without_transfer(room,8)
      reentry=[*O.position,($game_self_switches[[room,2,"A"]] ? 1 : 0),(flags[AWAKEN]==true ? 1 : 0)]
      legs<<transfer(scene,room,1,EXIT,city,STREET,2)[0]
      need(legs==[17,1,1,1,1,2],"Primeira recusa/reentrada mudou")
      witness=[legs,entered,ejected,reentry]
      self_switches={[room,2,"A"]=>true}
    end
    audit=O.autosave_audit
    need([audit[:steps],audit[:walk],$stats.distance_walked-distance,$player.autosave_steps]==[legs.sum]*4 &&
         [audit[:thresholds],audit[:landings],audit[:bumps]]==[[],[],[]],"Passos nativos não batem")
    need(flags==expected && story.earned?("PLAIN") && !story.fog_earned? &&
         !story.surf_allowed?(true) && !story.trainers_ready? &&
         Marshal.dump($bag)==bag && Marshal.dump($game_switches)==switches &&
         $player.badges==badges && $player.money==cash && $player.party.empty? &&
         $game_self_switches.instance_variable_get(:@data)==self_switches &&
         Dir.empty?(SaveData::SAVE_DIR) && $game_system.save_count==audit[:save_count],
         "Ensaio alterou rival, badge, item, campo ou save")
    O.on_foot!
    witness
  ensure
    O.instance_variable_set(:@autosave_audit,nil)
    scene.dispose if scene
  end

  def self.run(cfg,result)
    token,(city,_tower,room)=decode(File.binread(cfg,241))
    phase("ECRUTEAK_GYM_NATIVE_FACADE_FIRST")
    need([$data_system.start_map_id,$data_system.start_x,$data_system.start_y]==[city,*HOME] &&
         !defined?(BlueRegions) && !defined?(BlueJohtoEcruteak) && !$DEBUG,"Spawn fora da revisão")
    %w[registry regions pilot].each { |n| load "Data/blue-johto-well-#{n}.rb" }
    load ECR
    need([:morty,:legendary_awakening].all? { |n|
         File.realpath(BlueJohtoEcruteak.method(n).source_location.first)==File.realpath(ECR) },
         "Roteiro original ausente")
    music=EventHandlers.remove(:on_enter_map,:blue_johto_battle_music)
    need(music.is_a?(Proc) && File.basename(music.source_location[0])=="blue-johto-well-pilot.rb" &&
         !Object.ancestors.include?(BlueJohtoPilot::BattleMusic),"Música opcional fora da revisão")
    early=scenario(city,room,false)
    phase("ECRUTEAK_GYM_AFTER_AWAKENING_FRESH_NATIVE_ENTRY")
    after=scenario(city,room,true)
    data=[*early,*after,[early[0].sum,after[0].sum,Dir.children(SaveData::SAVE_DIR).size]]
    File.binwrite(result,(["JOHTO_ECR_GYM_RESULT_V1",token]+data.map { |r| r.join(",") }).join(LF)+LF)
  end
end
