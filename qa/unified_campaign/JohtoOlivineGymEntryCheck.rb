# Only the original Jasmine entrance callback is authorized; unbuilt upper hall stays sealed.
load "Data/blue-johto-lighthouse-2f-v57-verified.rb"
module JohtoOlivineGymEntryCheck
  Q=JohtoOlivineLighthouse2FCleanCheck
  O=Q::O
  LF=Q::LF
  SCRIPT="Data/blue-johto-olivine-jasmine-qa.rb".freeze
  CALL="JohtoOlivineGymEntryCheck.native_gate".freeze
  CURE="olivine_ampharos_healed".freeze
  ENTERED="olivine_gym_entered".freeze
  DENY="Jasmine espera que Ampharos se recupere e que voce conclua Cianwood.".freeze
  OPEN="Ginasio de Olivine: Jasmine esta pronta para batalhar.".freeze
  MSG=[DENY,DENY,OPEN].freeze
  def self.need(ok,msg); O.require!(ok,"Olivine Gym QA: #{msg}"); end
  def self.messages; @messages; end

  module StoryUI
    def pbMessage(msg,*args)
      q=JohtoOlivineGymEntryCheck
      q.need(msg==q::MSG[q.messages.size] && args.empty?,"Mensagem não é a fonte original")
      q.messages<<msg
      nil
    end
  end

  def self.decode(raw)
    ls=raw.split(LF,-1)
    need(ls.size==4 && ls[0]=="JOHTO_OLIVINE_GYM_ENTRY_CONFIG_V1" && ls[3]=="" &&
         ls[1].bytesize==24 && ls[1].delete("0123456789abcdef").empty?,"Wire inválido")
    ids=O.integers(ls[2],2)
    need(ids.uniq.size==2 && ids.all? { |i| (800...1000).cover?(i) },"Mapas fora de QA")
    [ls[1],ids]
  end

  def self.native_gate
    i=pbMapInterpreter
    need(O.position==[@city,12,12] && i.running? && i.instance_variable_get(:@event_id)==1,
         "Guarda não veio da soleira PlayerTouch comprovada")
    flags=@j.progress
    state=$PokemonGlobal.blue_regions
    healed=@j.ampharos_healed? ==true
    storm=@j.earned?("STORM")
    prior=flags[ENTERED]==true
    idx=@checks.size/4
    need([[true,false,false],[false,true,false],[true,true,false],[true,true,true]][idx]==
         [healed,storm,prior],"Precondição não é a esperada")
    old=Marshal.load(Marshal.dump(state))
    result=@original.call
    first=healed && storm && !prior
    old["johto_pilot"][ENTERED]=true if first
    need(result==first && state==old,"Porta original mudou mais do que sua primeira entrada")
    permit=healed && storm && (result || prior)
    @checks.concat([healed,storm,result,permit].map { |v| v ? 1 : 0 })
    # Original is a one-shot announcement, not a permanent repeat lock in this QA door.
    permit
  end

  def self.context(cured,storm)
    state=BlueRegions.new_state("JOHTO")
    $PokemonGlobal.blue_regions=state
    flags=@j.progress
    need(flags.empty? && BlueRegions.local_achievements(state,"JOHTO").empty?,"Contexto sujo")
    flags[CURE]=true if cured # Exact V66 logical Ampharos result.
    need(BlueRegions.award(state,"JOHTO","STORM"),"Storm V68.1 não pôde ser reconstituída") if storm
    need(@j.ampharos_healed? ==cured && @j.earned?("STORM")==storm && !flags.key?(ENTERED),
         "Contextos não são independentes")
    state
  end

  def self.check_map(id,inside,factory)
    m=$game_map
    label=inside ? "Olivine Gym South Foyer Clean-Room QA" : "Olivine North Regional QA"
    shape=inside ? [13,29] : [72,70]
    need([m.map_id,m.name,[m.width,m.height],m.events.keys,m.metadata.outdoor_map]==[id,label,shape,[1],!inside] &&
         (!inside || (m.tileset_id==26 && m.data[6,23,2]==2297)) &&
         $map_factory.equal?(factory) && factory.maps.compact.map(&:map_id)==[id] &&
         !$game_temp.player_transferring && !pbMapInterpreter.running?,"Mapa não é o candidato do vestíbulo")
    O.on_foot!
  end

  def self.event(city,room)
    ev=$game_map.events.fetch(1)
    need($game_map.map_id==city && [ev.x,ev.y,ev.trigger]==[12,12,1] && ev.over_trigger? &&
         ev.list.map(&:code)==[111,201,0,412,0] && ev.list[0].parameters==[12,CALL] &&
         ev.list[1].parameters==[0,room,6,26,8,0],"Porta nativa ou guarda não corresponde")
    ev
  end

  def self.denial(city,room,state,expected_checks)
    ev=event(city,room)
    snap=Marshal.dump(state)
    need(!ev.starting && !pbMapInterpreter.running?,"Gatilho executou antes do passo")
    O.step(8)
    need(O.position==[city,12,12] && ev.starting && !pbMapInterpreter.running?,"Pisada não disparou PlayerTouch")
    interpreter=pbMapInterpreter
    interpreter.setup_starting_event
    need(interpreter.running? && interpreter.instance_variable_get(:@event_id)==1,"Evento incorreto")
    deadline=System.uptime+5
    while interpreter.running?
      interpreter.update
      need(!$game_temp.player_transferring && System.uptime<deadline,"Recusa transferiu ou ficou pendente")
      Graphics.update
    end
    need(@checks==expected_checks && O.position==[city,12,12] && !ev.starting &&
         Marshal.dump(state)==snap && $PokemonGlobal.blue_regions.equal?(state),"Recusa não preservou contexto")
    pst=[*O.position,0]
    O.on_foot!; O.step(2)
    need(O.position==[city,12,13],"Recusa não voltou à calçada")
    pst
  end

  def self.enter(scene,city,room)
    event(city,room)
    row=O.cross(scene,{"source"=>city,"event"=>1,"threshold"=>[12,12],
                       "destination"=>room,"arrival"=>[6,26]},dry:true)
    need($game_player.direction==8,"Direção da entrada mudou")
    row
  end

  def self.run(cfg,out)
    token,(c,r)=decode(File.binread(cfg,221)); @city=c
    home=[c,22,16]; porch=[c,12,13]
    Q.phase("OLIVINE_GYM_CANDIDATE_NATIVE_APPROACH")
    need([$data_system.start_map_id,$data_system.start_x,$data_system.start_y]==home &&
         !defined?(BlueRegions) && !defined?(BlueJohtoJasmine) && !$DEBUG,"Spawn fora de QA")
    %w[registry regions pilot].each { |n| load "Data/blue-johto-well-#{n}.rb" }
    load SCRIPT
    @j=BlueJohtoJasmine
    @original=@j.method(:gym_entrance)
    need(@original.owner==@j.singleton_class && @original.receiver.equal?(@j) &&
         @original.parameters.empty? && File.realpath(@original.source_location.first)==File.realpath(SCRIPT),
         "Fonte do guichê mudou")
    @j.singleton_class.prepend(StoryUI)
    @checks=[]; @messages=[]
    O.start_new
    factory=$map_factory; check_map(c,false,factory)
    need(O.position==home && $PokemonGlobal.blue_regions.nil? && $player.party.empty? &&
         ($player.autosave_steps||0)==0 && Dir.empty?(SaveData::SAVE_DIR) &&
         !$game_switches[96] && !$game_switches[97],"Perfil não é descartável")
    badge=$player.badges.dup; bag=Marshal.dump($bag); switches=Marshal.dump($game_switches)
    dist=$stats.distance_walked; bumps=$stats.bump_count
    surf=$stats.surf_count; wet=$stats.distance_surfed
    scene=Scene_Map.new; $scene=scene; scene.createSpritesets; Graphics.transition(0)
    O.begin_autosave_audit(0)
    legs=[O.dry_walk(porch)]
    need(legs==[13] && @checks.empty? && @messages.empty?,"Soleira acionada da calçada")
    Q.phase("OLIVINE_GYM_REFUSES_CURE_ONLY")
    cured=context(true,false)
    first=denial(c,r,cured,[1,0,0,0]); legs.concat([1,1])
    expect_cured=Marshal.dump(cured)
    Q.phase("OLIVINE_GYM_REFUSES_STORM_ONLY")
    storm=context(false,true)
    second=denial(c,r,storm,[1,0,0,0,0,1,0,0]); legs.concat([1,1])
    expect_storm=Marshal.dump(storm)

    Q.phase("OLIVINE_GYM_BOTH_FIRST_NATIVE_ENTRY")
    both=context(true,true)
    expected=Marshal.load(Marshal.dump(both)); expected["johto_pilot"][ENTERED]=true
    one=enter(scene,c,r); legs<<one["steps"]; check_map(r,true,factory)
    need(both==expected && @messages==MSG,"Admissão original não ocorreu uma vez")
    n,wall=Q.deny(scene,r,[6,24],8,[6,23],2297); legs<<n
    back=Q.cross(scene,r,1,[6,27],c,[12,13],2); legs<<back["steps"]; check_map(c,false,factory)

    Q.phase("OLIVINE_GYM_REENTRY_WITHOUT_DUPLICATE_AND_RETURN")
    two=enter(scene,c,r); legs<<two["steps"]; check_map(r,true,factory)
    need(both==expected && @messages==MSG && @checks==[1,0,0,0,0,1,0,0,1,1,1,1,1,1,0,1],
         "Uma entrada virou trava permanente ou duplicou progresso")
    leave=Q.cross(scene,r,1,[6,27],c,[12,13],2); legs<<leave["steps"]; check_map(c,false,factory)
    legs<<O.dry_walk(home)
    audit=O.autosave_audit
    stats=[audit[:steps],audit[:walk],audit[:bumps].size,audit[:thresholds].size,Dir.children(SaveData::SAVE_DIR).size]
    presence=[@j.progress[ENTERED],@messages.size,@j.ampharos_healed?,@j.earned?("STORM"),
              @j.mineral_earned?,@j.progress.key?("olivine_jasmine_defeated")].map { |x| x==true ? 1 : x==false ? 0 : x }
    need(legs==[13,1,1,1,1,1,2,3,1,1,13] && stats==[39,38,1,0,0] && presence==[1,3,1,1,0,0] &&
      O.position==home && @j.progress=={CURE=>true,ENTERED=>true} && BlueRegions.local_achievements(both,"JOHTO")==["STORM"] &&
      Marshal.dump(cured)==expect_cured && Marshal.dump(storm)==expect_storm && both==expected &&
      $PokemonGlobal.blue_regions.equal?(both) && $stats.distance_walked-dist==38 && $stats.bump_count-bumps==1 &&
      $stats.surf_count==surf && $stats.distance_surfed==wet && $player.autosave_steps==39 &&
      audit[:bumps]==[[r,6,24]] && audit[:landings].empty? &&
      $player.badges==badge && $player.party.empty? && Marshal.dump($bag)==bag &&
      Marshal.dump($game_switches)==switches && $game_system.save_count==audit[:save_count] &&
      !File.exist?(@j.const_get(:TRAINERS_READY,false)),"Retorno, isolamento ou estado divergiu")
    data=[home,legs,@checks,first+second,one["touched"]+one["arrived"],wall,
      back["touched"]+back["arrived"],two["touched"]+two["arrived"],leave["touched"]+leave["arrived"],presence,stats]
    File.binwrite(out,(["JOHTO_OLIVINE_GYM_ENTRY_RESULT_V1",token]+data.map { |row| row.join(",") }).join(LF)+LF)
  ensure
    O.instance_variable_set(:@autosave_audit,nil)
    scene.dispose if scene
  end
end
