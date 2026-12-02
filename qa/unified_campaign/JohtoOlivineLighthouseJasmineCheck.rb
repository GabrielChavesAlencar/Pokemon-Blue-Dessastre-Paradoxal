# Original Lighthouse progression bound to actual stock QA doors; no medicine is created.
load "Data/blue-johto-lighthouse-2f-v57-verified.rb"
module JohtoOlivineLighthouseJasmineCheck
  Q=JohtoOlivineLighthouse2FCleanCheck
  O=Q::O
  LF=Q::LF
  SOURCE="Data/blue-johto-lighthouse-jasmine-source.rb".freeze
  SCRIPT="JohtoOlivineLighthouseJasmineCheck.native_request".freeze
  OLD="Olivine Lighthouse ".freeze
  NAMES=["Olivine North Regional QA",*(1..5).map { |i| OLD+"#{i}F Clean-Room QA" },
         OLD+"Light Room Clean-Room QA"].freeze
  ROUTE=[[1,[38,35],[8,16],8],[2,[2,3],[5,4],2],[2,[13,6],[13,8],2],
         [2,[10,7],[10,8],2],[2,[3,5],[4,6],2],[2,[10,10],[9,11],2]].freeze
  MSG=["Lighthouse: suba ate Jasmine para conhecer a situacao de Ampharos.",
       *(1..6).map { |i| "Lighthouse: andar #{i} visitado." },
       "Jasmine: Ampharos esta doente. Pode buscar a medicina em Cianwood?",
       "Jasmine: por favor, traga a medicina da farmacia de Cianwood."].freeze
  REQ="olivine_medicine_requested".freeze
  FLOOR="olivine_lighthouse_floor".freeze
  ENTRY="olivine_lighthouse_entered".freeze
  def self.need(ok,msg); O.require!(ok,"Jasmine Farol QA: #{msg}"); end
  def self.messages; @messages; end

  module StoryUI
    def pbMessage(msg,*args)
      q=JohtoOlivineLighthouseJasmineCheck
      q.need(args.empty? && msg==q::MSG[q.messages.size],"Diálogo fora da fonte ou da ordem: #{msg.inspect}")
      q.messages<<msg
      nil
    end
  end

  def self.decode(raw)
    ls=raw.split(LF,-1)
    need(ls.size==4 && ls[0]=="JOHTO_LIGHTHOUSE_JASMINE_CONFIG_V1" && ls[3]=="" &&
         ls[1].bytesize==24 && ls[1].delete("0123456789abcdef").empty?,"Wire inválido")
    ids=O.integers(ls[2],7)
    need(ids.uniq.size==7 && ids.all? { |n| (800...1000).cover?(n) },"IDs fora de QA")
    [ls[1],ids]
  end

  def self.room(ids,k,factory)
    m=$game_map
    expected=k==0 ? [[72,70],[1],true] : [k==1 ? [17,19] : k==3 ? [17,21] : [17,17],
               k==6 ? [1,2,3] : [1,2],false]
    need([m.map_id,m.name,[m.width,m.height],m.events.keys.sort,m.metadata.outdoor_map]==
         [ids[k],NAMES[k],*expected] && (k==0 || m.tileset_id==26) &&
         $map_factory.equal?(factory) && !$game_temp.player_transferring &&
         factory.maps.compact.map(&:map_id)==[ids[k]] && !pbMapInterpreter.running?,"Andar inesperado #{k}")
    O.on_foot!
  end

  def self.reject(flags,method,*args)
    before=flags.dup; count=@messages.size
    r=@sources.fetch(method).call(*args)
    need(r==false && flags==before && @messages.size==count,"Guarda original falhou #{method} #{args.inspect}")
    0
  end

  def self.native_request
    interp=pbMapInterpreter
    need(@arming==true && O.position==@stand && $game_player.direction==8 && interp.running? &&
         interp.instance_variable_get(:@event_id)==2 && @floors==[1,2,3,4,5,6] &&
         @flags[FLOOR]==6,"Pedido fora da ação física no topo")
    out=@sources.fetch(:jasmine_request).call
    need(out==true || out==false,"Pedido original não retornou booleano")
    @decisions<<(out ? 1 : 0)
  end

  def self.talk
    ev=$game_map.events.fetch(2)
    need(O.position==@stand && !ev.starting && !pbMapInterpreter.running?,"Interpretador ocupado")
    $game_player.turn_generic(8)
    need($map_factory.getFacingTile(8,$game_player)==[@stand[0],7,8] &&
         $game_player.check_event_trigger_there([0]) && ev.starting,"A não iniciou Jasmine")
    interp=pbMapInterpreter; interp.setup_starting_event
    need(interp.running? && interp.instance_variable_get(:@event_id)==2,"Interpretador não é Jasmine")
    @arming=true
    deadline=System.uptime+5
    while interp.running?
      interp.update
      need(System.uptime<deadline && !$game_temp.player_transferring,"O diálogo não terminou")
      Graphics.update
    end
    need(O.position==@stand && !ev.starting,"A posição mudou ao conversar")
  ensure
    @arming=false
  end

  def self.sprite(id,xy,name,codes)
    ev=$game_map.events.fetch(id)
    need([ev.x,ev.y]==xy && ev.trigger==0 && !ev.through && ev.character_name==name &&
         ev.list.map(&:code)==codes,"O ator fixado divergiu")
    bm=AnimatedBitmap.new("Graphics/Characters/"+name)
    need([bm.width,bm.height]==[256,256],"Sprite stock não carregou")
    bm.dispose
    ev
  end

  def self.run(cfg,out)
    token,ids=decode(File.binread(cfg,221)); home=[ids[0],38,36]
    Q.phase("LIGHTHOUSE_JASMINE_COLD_GUARDS")
    need([$data_system.start_map_id,$data_system.start_x,$data_system.start_y]==home &&
      !defined?(BlueRegions) && !defined?(BlueJohtoOlivineCianwood) && !$DEBUG,"Início fora de QA")
    %w[registry regions pilot].each { |n| load "Data/blue-johto-well-#{n}.rb" }
    load SOURCE
    j=BlueJohtoOlivineCianwood
    @messages=[]; @floors=[]; @decisions=[]
    @sources=[:lighthouse_entrance,:lighthouse_floor,:jasmine_request].to_h { |key| [key,j.method(key)] }
    need(@sources.values.all? { |m| m.owner==j.singleton_class && m.receiver.equal?(j) &&
         File.realpath(m.source_location.first)==File.realpath(SOURCE) } &&
         @sources.values.map(&:arity)==[0,1,0],"Callbacks não vieram da fonte fixada")
    j.singleton_class.prepend(StoryUI)
    O.start_new
    factory=$map_factory
    room(ids,0,factory)
    need(O.position==home && $PokemonGlobal.blue_regions.nil? && $player.party.empty? &&
         ($player.autosave_steps||0)==0 && Dir.empty?(SaveData::SAVE_DIR) &&
         !$game_switches[96] && !$game_switches[97] && Q.exterior_tiles==[775,440,441,775,440,441],
         "Fachada, save ou estado não isolado")
    state=BlueRegions.new_state("JOHTO"); $PokemonGlobal.blue_regions=state
    @flags=flags=j.progress
    need(flags.empty? && BlueRegions.local_achievements(state,"JOHTO").empty?,"Estado frio inválido")
    cold=[reject(flags,:lighthouse_entrance),reject(flags,:lighthouse_floor,1),reject(flags,:jasmine_request)]
    flags["olivine_visited"]=true # Only V51.1 demonstrated input, not any lighthouse result.
    expected_state=Marshal.load(Marshal.dump(state))
    bag=Marshal.dump($bag); switches=Marshal.dump($game_switches); badges=$player.badges.dup
    dist=$stats.distance_walked; bumps=$stats.bump_count; surf=$stats.surf_count; wet=$stats.distance_surfed
    scene=Scene_Map.new; $scene=scene; scene.createSpritesets; Graphics.transition(0)
    O.begin_autosave_audit(0)
    legs=[]; transfers=[]
    ROUTE.each_with_index do |(ev,door,landing,face),k|
      Q.phase("LIGHTHOUSE_JASMINE_PHYSICAL_ASCENT_FROM_#{k}")
      step=Q.cross(scene,ids[k],ev,door,ids[k+1],landing,face)
      legs<<step["steps"]; transfers.concat(step["touched"]+step["arrived"])
      room(ids,k+1,factory)
      if k==0
        need(@sources.fetch(:lighthouse_entrance).call==true && flags[FLOOR]==0 && flags[ENTRY]==true,
             "Entrada original não abriu série a partir de zero")
        cold<<reject(flags,:lighthouse_floor,2)<<reject(flags,:lighthouse_floor,7)
      end
      need(O.position==[ids[k+1],*landing] && @sources.fetch(:lighthouse_floor).call(k+1)==true &&
           flags[FLOOR]==k+1 && !flags.key?(REQ),"Piso original não veio da chegada nativa #{k+1}")
      @floors<<flags[FLOOR]
      cold<<reject(flags,:jasmine_request) if k==4
    end
    Q.phase("LIGHTHOUSE_JASMINE_NATIVE_ACTION_AND_REPEAT")
    need($game_map.data[8,4,2]==1993 && $game_map.data[7,8,0]==1093 && $game_map.data[8,8,0]==1092,
         "A sala escura ou o elevador selado divergiu")
    need(sprite(2,[7,8],"NPC_HGSS_Jasmine",[355,0]).list.first.parameters==[SCRIPT],"Ação do NPC errada")
    sprite(3,[8,8],"object_AMPHAROS",[0])
    @stand=[ids[6],7,9]; legs<<O.dry_walk(@stand)
    need(!flags.key?(REQ),"A aproximação concedeu pedido antes de A")
    talk
    need(@decisions==[1] && flags[REQ]==true && @messages==MSG[0,8],"Pedido original não registrado uma vez")
    after_first=Marshal.dump(state)
    talk
    need(@decisions==[1,0] && Marshal.dump(state)==after_first && @messages==MSG,"Repetição regravou progressão")

    Q.phase("LIGHTHOUSE_JASMINE_NATIVE_RETURN_5F")
    down=Q.cross(scene,ids[6],1,[9,10],ids[5],[10,11],2)
    legs<<down["steps"]; transfers.concat(down["touched"]+down["arrived"])
    room(ids,5,factory)
    audit=O.autosave_audit
    stats=[audit[:steps],audit[:walk],audit[:bumps].size,audit[:thresholds].size,Dir.children(SaveData::SAVE_DIR).size]
    expected_state["johto_pilot"].merge!({ENTRY=>true,FLOOR=>6,REQ=>true})
    need(legs==[1,19,10,4,10,10,4,3] && stats==[61,61,0,0,0] && @floors==[1,2,3,4,5,6] &&
         cold==[0,0,0,0,0,0] && O.position==[ids[5],10,11] && $player.autosave_steps==61 &&
         $stats.distance_walked-dist==61 && $stats.bump_count==bumps && $stats.surf_count==surf &&
         $stats.distance_surfed==wet && audit[:landings].empty? && $game_system.save_count==audit[:save_count] &&
         $player.badges==badges && Marshal.dump($bag)==bag && Marshal.dump($game_switches)==switches &&
         $player.party.empty? && $PokemonGlobal.blue_regions.equal?(state) && state==expected_state &&
         BlueRegions.local_achievements(state,"JOHTO").empty? && !defined?(BlueJohtoJasmine),
         "Retorno, contadores, bolsa ou escopo divergiram: #{legs.inspect} #{stats.inspect}")
    O.on_foot!
    states=[flags["olivine_visited"]==true,flags[ENTRY]==true,flags[FLOOR],flags[REQ]==true,
            flags.key?("cianwood_medicine_received"),flags.key?("olivine_returned_with_medicine"),
            flags.key?("cianwood_chuck_defeated"),@messages.size].map { |v| v==true ? 1 : v==false ? 0 : v }
    result=[home,legs,transfers,cold,@floors,[*@stand,8,7,8],@decisions,states,O.position,stats]
    File.binwrite(out,(["JOHTO_LIGHTHOUSE_JASMINE_RESULT_V1",token]+result.map { |row| row.join(",") }).join(LF)+LF)
  ensure
    @arming=false
    O.instance_variable_set(:@autosave_audit,nil)
    scene.dispose if scene
  end
end
