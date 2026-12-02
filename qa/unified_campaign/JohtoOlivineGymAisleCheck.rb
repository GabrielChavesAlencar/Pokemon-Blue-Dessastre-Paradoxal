# Only the source admission and original roster-unready Jasmine refusals; no battles.
load "Data/blue-johto-lighthouse-2f-v57-verified.rb"
module JohtoOlivineGymAisleCheck
  Q=JohtoOlivineLighthouse2FCleanCheck
  O=Q::O
  LF=Q::LF
  SCRIPT="Data/blue-johto-olivine-jasmine-qa.rb".freeze
  CALL="JohtoOlivineGymAisleCheck.native_gate".freeze
  ACTION="JohtoOlivineGymAisleCheck.native_jasmine".freeze
  CURE="olivine_ampharos_healed".freeze
  ENTERED="olivine_gym_entered".freeze
  OPEN="Ginasio de Olivine: Jasmine esta pronta para batalhar.".freeze
  UNREADY="A equipe de Jasmine ainda nao esta compilada no piloto de Johto.".freeze
  MSG=[OPEN,UNREADY,UNREADY].freeze
  def self.need(ok,msg); O.require!(ok,"Corredor Jasmine QA: #{msg}"); end
  def self.messages; @messages; end
  module StoryUI
    def pbMessage(msg,*args)
      q=JohtoOlivineGymAisleCheck
      q.need(args.empty? && msg==q::MSG[q.messages.size],"Mensagem não vem da fonte original")
      q.messages<<msg
      nil
    end
  end

  def self.decode(raw)
    ls=raw.split(LF,-1)
    need(ls.size==4 && ls[0]=="JOHTO_OLIVINE_JASMINE_AISLE_CONFIG_V1" && ls[3]=="" &&
         ls[1].bytesize==24 && ls[1].delete("0123456789abcdef").empty?,"Wire inválido")
    ids=O.integers(ls[2],2)
    need(ids.uniq.size==2 && ids.all? { |i| (800...1000).cover?(i) },"Mapas fora de QA")
    [ls[1],ids]
  end

  def self.native_gate
    i=pbMapInterpreter
    need(O.position==[@city,12,12] && i.running? && i.instance_variable_get(:@event_id)==1 &&
         @checks.empty? && @messages.empty?,"Entrada fora da soleira nativa")
    need(@j.ampharos_healed? && @j.earned?("STORM") && !@j.progress.key?(ENTERED),
         "Pré-condições não vêm das provas anteriores")
    result=@original.call
    need(result==true && @j.progress=={CURE=>true,ENTERED=>true} && @messages==[OPEN],
         "Guarda original não abriu a primeira entrada")
    @checks<<1
    result
  end

  def self.check_map(id,inside,factory)
    m=$game_map
    label=inside ? "Olivine Gym Central Aisle Clean-Room QA" : "Olivine North Regional QA"
    shape=inside ? [13,29] : [72,70]
    need([m.map_id,m.name,[m.width,m.height],m.events.keys,m.metadata.outdoor_map]==[id,label,shape,inside ? [1,2] : [1],!inside] &&
         (!inside || (m.tileset_id==26 && m.data[6,23,2]==0)) &&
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

  def self.enter(scene,city,room)
    event(city,room)
    row=O.cross(scene,{"source"=>city,"event"=>1,"threshold"=>[12,12],
                       "destination"=>room,"arrival"=>[6,26]},dry:true)
    need($game_player.direction==8,"Direção da entrada mudou")
    row
  end

  def self.native_jasmine
    i=pbMapInterpreter
    need(@armed && O.position==@stand && $game_player.direction==8 && i.running? &&
         i.instance_variable_get(:@event_id)==2 && @j.progress=={CURE=>true,ENTERED=>true} &&
         @j.earned?("STORM") && !@j.mineral_earned? && !@j.trainers_ready?,"Jasmine fora da ação/estado")
    trace=TracePoint.new(:call) do |p|
      if defined?(TrainerBattle) && p.self.equal?(TrainerBattle) && p.method_id==:start
        @battles+=1
        need(false,"Não era permitido iniciar combate")
      end
    end
    result=nil
    trace.enable { result=@challenge.call }
    need(result==false && @messages.last==UNREADY && !@j.progress.key?("olivine_jasmine_defeated"),
         "Recusa do backend não corresponde")
    @checks<<0
  end

  def self.talk(actor)
    need(O.position==@stand && !actor.starting && !pbMapInterpreter.running?,"Ação sem aproximação")
    $game_player.turn_generic(8)
    need($map_factory.getFacingTile(8,$game_player)==[@stand[0],6,5] &&
      $game_player.check_event_trigger_there([0]) && actor.starting,"A não iniciou Jasmine")
    i=pbMapInterpreter; i.setup_starting_event
    need(i.running? && i.instance_variable_get(:@event_id)==2,"Interpretador em outro ator")
    @armed=true
    limit=System.uptime+5
    while i.running?
      i.update
      need(System.uptime<limit && !$game_temp.player_transferring,"Ação ficou pendente")
      Graphics.update
    end
    need(O.position==@stand && !actor.starting,"Ação alterou posição")
  ensure
    @armed=false
  end

  def self.run(cfg,out)
    token,(c,r)=decode(File.binread(cfg,221)); @city=c; home=[c,12,13]
    @stand=[r,6,6]
    Q.phase("OLIVINE_JASMINE_NATIVE_BOTH_PREREQUISITES_ENTRY")
    need([$data_system.start_map_id,$data_system.start_x,$data_system.start_y]==home &&
         !defined?(BlueRegions) && !defined?(BlueJohtoJasmine) && !$DEBUG,"Início fora de QA")
    %w[registry regions pilot].each { |n| load "Data/blue-johto-well-#{n}.rb" }
    load SCRIPT
    @j=BlueJohtoJasmine
    @original=@j.method(:gym_entrance); @challenge=@j.method(:jasmine)
    ready=@j.const_get(:TRAINERS_READY,false)
    need([@original,@challenge].all? { |m| m.owner==@j.singleton_class && m.receiver.equal?(@j) &&
      m.parameters.empty? && File.realpath(m.source_location.first)==File.realpath(SCRIPT) } &&
      ready=="Data/blue-johto-jasmine-ready.txt" && !File.exist?(ready) && !File.symlink?(ready),
      "Fonte ou backend divergente")
    @j.singleton_class.prepend(StoryUI)
    @messages=[]; @checks=[]; @battles=0
    O.start_new
    factory=$map_factory; check_map(c,false,factory)
    need(O.position==home && $PokemonGlobal.blue_regions.nil? && $player.party.empty? &&
      ($player.autosave_steps||0)==0 && Dir.empty?(SaveData::SAVE_DIR) &&
      !$game_switches[96] && !$game_switches[97],"Novo jogo não isolado")
    state=BlueRegions.new_state("JOHTO"); $PokemonGlobal.blue_regions=state
    flags=@j.progress
    need(flags.empty? && BlueRegions.local_achievements(state,"JOHTO").empty?,"Estado frio inválido")
    flags[CURE]=true # Exact V66 output. Do not seed entrance.
    need(BlueRegions.award(state,"JOHTO","STORM") && @j.ampharos_healed? &&
      !flags.key?(ENTERED) && !@j.mineral_earned?,"As duas provas anteriores não bastaram")
    expected=Marshal.load(Marshal.dump(state)); expected["johto_pilot"][ENTERED]=true
    badge=$player.badges.dup; bag=Marshal.dump($bag); switches=Marshal.dump($game_switches)
    dist=$stats.distance_walked; bumps=$stats.bump_count; surf=$stats.surf_count; wet=$stats.distance_surfed
    scene=Scene_Map.new; $scene=scene; scene.createSpritesets; Graphics.transition(0)
    O.begin_autosave_audit(0)
    enter_row=enter(scene,c,r); legs=[enter_row["steps"]]; check_map(r,true,factory)
    need(state==expected && @checks==[1] && @messages==[OPEN],"Primeira entrada original não foi confirmada")

    Q.phase("OLIVINE_JASMINE_NATIVE_CENTRAL_AISLE")
    legs<<O.dry_walk([r,6,23]); first=O.position
    legs<<O.dry_walk([r,6,15]); second=O.position
    legs<<O.dry_walk(@stand)
    actor=$game_map.events.fetch(2)
    need([actor.x,actor.y,actor.trigger,actor.character_name]==[6,5,0,"NPC_HGSS_Jasmine"] &&
         !actor.through && actor.list.map(&:code)==[355,0] && actor.list.first.parameters==[ACTION] &&
         @checks==[1] && @messages==[OPEN] && @battles==0,"Caminho acionou história extra ou ator não corresponde")
    art=AnimatedBitmap.new("Graphics/Characters/NPC_HGSS_Jasmine")
    need([art.width,art.height]==[256,256],"Arte stock não carregou")
    art.dispose

    Q.phase("OLIVINE_JASMINE_NATIVE_ACTION_BACKEND_REFUSAL")
    2.times do
      talk(actor)
      need(state==expected && @battles==0 && Marshal.dump($bag)==bag,"Fala avançou batalha, itens ou progresso")
    end
    Q.phase("OLIVINE_JASMINE_NATIVE_RETURN")
    leave=Q.cross(scene,r,1,[6,27],c,[12,13],2); legs<<leave["steps"]; check_map(c,false,factory)
    audit=O.autosave_audit
    stats=[audit[:steps],audit[:walk],audit[:bumps].size,audit[:thresholds].size,Dir.children(SaveData::SAVE_DIR).size]
    presence=[flags[CURE],@j.earned?("STORM"),flags[ENTERED],@j.mineral_earned?,
              flags.key?("olivine_jasmine_defeated"),@messages.size].map { |v| v==true ? 1 : v==false ? 0 : v }
    need(legs==[1,3,8,9,21] && stats==[42,42,0,0,0] && presence==[1,1,1,0,0,3] && O.position==home &&
      @checks==[1,0,0] && @messages==MSG && @battles==0 && state==expected &&
      $PokemonGlobal.blue_regions.equal?(state) && $player.autosave_steps==42 && $stats.distance_walked-dist==42 &&
      $stats.bump_count==bumps && $stats.surf_count==surf && $stats.distance_surfed==wet && audit[:landings].empty? &&
      $player.badges==badge && $player.party.empty? && Marshal.dump($bag)==bag &&
      Marshal.dump($game_switches)==switches && $game_system.save_count==audit[:save_count] &&
      !File.exist?(ready),"Retorno ou escopo divergente")
    rows=[home,legs,enter_row["touched"]+enter_row["arrived"],first+second,[*@stand,8,6,5],
          @checks,presence,leave["touched"]+leave["arrived"],O.position,stats]
    File.binwrite(out,(["JOHTO_OLIVINE_JASMINE_AISLE_RESULT_V1",token]+rows.map { |row| row.join(",") }).join(LF)+LF)
  ensure
    @armed=false
    O.instance_variable_set(:@autosave_audit,nil)
    scene.dispose if scene
  end
end
