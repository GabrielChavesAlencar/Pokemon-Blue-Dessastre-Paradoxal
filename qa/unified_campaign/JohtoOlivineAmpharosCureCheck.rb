# The original authored callback is solely responsible for consuming and curing.
load "Data/blue-johto-cianwood-v64-verified.rb"
module JohtoOlivineAmpharosCureCheck
  K=JohtoCianwoodPharmacyCheck
  Q=K::Q
  O=K::O
  LF=K::LF
  SOURCE="Data/blue-johto-ampharos-cure-source.rb".freeze
  COAST="Data/blue-johto-lighthouse-jasmine-source.rb".freeze
  SCRIPT="JohtoOlivineAmpharosCureCheck.native_delivery".freeze
  READY="Data/blue-johto-ampharos-cure-ready.txt".freeze
  READY_WORD="BLUE_JOHTO_AMPHAROS_CURE_V1_READY".freeze
  RET="olivine_returned_with_medicine".freeze
  DEL="olivine_medicine_delivered".freeze
  CURE="olivine_ampharos_healed".freeze
  MSG=["Jasmine: a medicina de Cianwood ainda nao chegou ao farol.",
       "Ampharos se recuperou! Jasmine voltou ao Ginasio de Olivine.",
       "Jasmine: Ampharos ja se recuperou. Obrigada pela ajuda!"].freeze
  def self.need(ok,msg); O.require!(ok,"Cura Ampharos QA: #{msg}"); end
  def self.messages; @messages; end

  module StoryUI
    def pbMessage(msg,*args)
      q=JohtoOlivineAmpharosCureCheck
      q.need(args.empty? && msg==q::MSG[q.messages.size],"Diálogo inesperado do original")
      q.messages<<msg
      nil
    end
  end

  def self.decode(raw)
    ls=raw.split(LF,-1)
    need(ls.size==4 && ls[0]=="JOHTO_AMPHAROS_CURE_CONFIG_V1" && ls[3]=="" &&
         ls[1].bytesize==24 && ls[1].delete("0123456789abcdef").empty?,"Wire inválido")
    ids=O.integers(ls[2],7)
    need(ids.uniq.size==7 && ids.all? { |n| (800...1000).cover?(n) },"IDs fora de QA")
    [ls[1],ids]
  end

  def self.room(id,label,events,factory)
    m=$game_map
    need(m.map_id==id && m.name=="Olivine Lighthouse "+label+" Clean-Room QA" &&
         [m.width,m.height]==[17,17] && m.tileset_id==26 && m.events.keys.sort==events &&
         !m.metadata.outdoor_map && factory.equal?($map_factory) &&
         factory.maps.compact.map(&:map_id)==[id] && !$game_temp.player_transferring &&
         !pbMapInterpreter.running?,"Mapa da cura fora de QA")
    O.on_foot!
  end

  def self.observe_remove(point)
    return unless point.self.equal?($bag) && point.method_id==:remove
    loc=@remove.source_location
    need(point.defined_class==PokemonBag && point.path==loc[0] &&
      point.binding.local_variable_get(:item)==K::ID && point.binding.local_variable_get(:qty)==1,
      "Remoção não é a nativa e exata")
    if point.event==:call
      need(point.lineno==loc[1] && @decisions==[0] && @removals.empty? && !@taking &&
        @flags[RET]==true && !@flags.key?(DEL) && !@flags.key?(CURE),"Remoção fora de fase")
      @taking=true
      @before_take=$bag.quantity(K::ID)
      need(@before_take==1,"Receita não transportou uma unidade")
    else
      need(@taking && point.return_value==true && @flags[RET]==true &&
        !@flags.key?(DEL) && !@flags.key?(CURE) && $bag.quantity(K::ID)==0,"Consumo não precedeu a cura")
      @removals<<[1,@before_take,$bag.quantity(K::ID)]
      @taking=false
    end
  end

  def self.native_delivery
    interp=pbMapInterpreter
    need(@arming==true && O.position==@stand && $game_player.direction==8 &&
      interp.running? && interp.instance_variable_get(:@event_id)==2,"Entrega fora da ação física")
    snapshot=@flags.dup
    outcome=nil
    trace=TracePoint.new(:call,:return) { |point| observe_remove(point) }
    trace.enable { outcome=@original.call }
    idx=@decisions.size
    need((0..2).cover?(idx),"Ação extra")
    if idx==1
      snapshot.merge!({DEL=>true,CURE=>true})
    end
    need(outcome==(idx==1) && @flags==snapshot && @messages==MSG.take(idx+1),
         "Resposta ou flags de cura divergiram")
    @decisions<<(outcome ? 1 : 0)
    @units<<$bag.quantity(K::ID)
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
    token,ids=decode(File.binread(cfg,221)); v,z=ids.last(2)
    home=[z,9,11]; @stand=[z,7,9]
    Q.phase("AMPHAROS_CURE_LIGHT_ROOM_ACTION")
    need([$data_system.start_map_id,$data_system.start_x,$data_system.start_y]==home &&
      !defined?(BlueRegions) && !defined?(BlueJohtoJasmine) && !defined?(BlueJohtoOlivineCianwood) &&
      !$DEBUG,"Início fora de QA")
    %w[registry regions pilot].each { |n| load "Data/blue-johto-well-#{n}.rb" }
    load COAST
    load SOURCE
    j=BlueJohtoJasmine
    @original=j.method(:deliver_medicine)
    need(@original.owner==j.singleton_class && @original.receiver.equal?(j) && @original.parameters.empty? &&
         File.realpath(@original.source_location.first)==File.realpath(SOURCE) &&
         j::CURE_READY==READY && j::CURE_READY_VALUE==READY_WORD && File.file?(READY) &&
         !File.symlink?(READY) && File.binread(READY,64)==READY_WORD+LF &&
         j.marker?(READY,READY_WORD),"Fonte ou readiness da cura inválido")
    @messages=[]; @decisions=[]; @removals=[]; @units=[]; @taking=false
    j.singleton_class.prepend(StoryUI)
    O.start_new
    factory=$map_factory
    room(z,"Light Room",[1,2,3],factory)
    need(O.position==home && $PokemonGlobal.blue_regions.nil? && $player.party.empty? &&
      ($player.autosave_steps||0)==0 && Dir.empty?(SaveData::SAVE_DIR) && !$game_switches[96] &&
      !$game_switches[97] && !$bag.has?(K::ID),"Perfil de cura não isolado")
    @remove=$bag.method(:remove)
    qty=$bag.method(:quantity)
    disk=File.binread(K::ITEM_DISK,300_000)
    need(@remove.owner==PokemonBag && qty.owner==PokemonBag &&
         @remove.parameters==[[:req,:item],[:opt,:qty]] &&
         qty.source_location.first==@remove.source_location.first &&
         qty.source_location.last==64 && @remove.source_location.last==109,"Método de remoção não é stock")
    state=BlueRegions.new_state("JOHTO"); $PokemonGlobal.blue_regions=state
    @flags=j.progress
    need(@flags.empty? && BlueRegions.local_achievements(state,"JOHTO").empty?,"Estado frio inválido")
    @flags.merge!({"olivine_lighthouse_entered"=>true,"olivine_lighthouse_floor"=>6,
      "olivine_medicine_requested"=>true,"cianwood_medicine_received"=>true})
    expected=Marshal.load(Marshal.dump(state))
    bag=Marshal.dump($bag); switches=Marshal.dump($game_switches); badges=$player.badges.dup
    dist=$stats.distance_walked; bumps=$stats.bump_count; surf=$stats.surf_count; wet=$stats.distance_surfed
    K.register_runtime_item
    need($bag.add(K::ID,1) && $bag.quantity(K::ID)==1 && j.medicine_present? && !j.ampharos_healed?,
         "Unidade anterior V64 não pôde ser reconstituída")
    carrying=Marshal.dump($bag); @units<<$bag.quantity(K::ID)
    scene=Scene_Map.new; $scene=scene; scene.createSpritesets; Graphics.transition(0)
    O.begin_autosave_audit(0)
    need(sprite(2,[7,8],"NPC_HGSS_Jasmine",[355,0]).list.first.parameters==[SCRIPT],"Ação errada")
    animal=sprite(3,[8,8],"object_AMPHAROS",[0])
    legs=[O.dry_walk(@stand)]
    Q.phase("AMPHAROS_CURE_NO_RETURN_REFUSED")
    talk
    need(@decisions==[0] && @removals.empty? && state==expected && Marshal.dump($bag)==carrying,
         "Consumiu antes do retorno real comprovado")
    @flags[RET]=true # Only exact V65 output, never either cure flag.
    expected["johto_pilot"].merge!({RET=>true,DEL=>true,CURE=>true})
    Q.phase("AMPHAROS_CURE_NATIVE_ONE_ITEM_REMOVED")
    talk
    need(@decisions==[0,1] && @removals==[[1,1,0]] && state==expected && j.ampharos_healed? &&
      !j.medicine_present? && Marshal.dump($bag)==bag,"Entrega nativa não consumiu exatamente uma unidade")
    Q.phase("AMPHAROS_CURE_NO_DUPLICATE_NATIVE_5F_RETURN")
    talk
    need(@decisions==[0,1,0] && @removals==[[1,1,0]] && @units==[1,1,0,0] &&
      state==expected && @messages==MSG && animal.equal?($game_map.events[3]) &&
      [animal.x,animal.y,animal.character_name]==[8,8,"object_AMPHAROS"],
      "Repete cura ou inventa a saída/animação")
    down=Q.cross(scene,z,1,[9,10],v,[10,11],2)
    legs<<down["steps"]; room(v,"5F",[1,2],factory)
    audit=O.autosave_audit
    stats=[audit[:steps],audit[:walk],audit[:bumps].size,audit[:thresholds].size,Dir.children(SaveData::SAVE_DIR).size]
    flags=[@flags[DEL],@flags[CURE],@flags["olivine_gym_entered"],@flags["olivine_jasmine_defeated"],
           @flags["cianwood_chuck_defeated"]].map { |value| value==true ? 1 : 0 }
    need(legs==[4,3] && stats==[7,7,0,0,0] && flags==[1,1,0,0,0] && state==expected &&
      $player.autosave_steps==7 && $stats.distance_walked-dist==7 && $stats.bump_count==bumps &&
      $stats.surf_count==surf && $stats.distance_surfed==wet && audit[:landings].empty? &&
      $player.badges==badges && Marshal.dump($bag)==bag && Marshal.dump($game_switches)==switches &&
      $game_system.save_count==audit[:save_count] && $player.party.empty? &&
      $PokemonGlobal.blue_regions.equal?(state) && BlueRegions.local_achievements(state,"JOHTO").empty? &&
      !File.exist?(j::TRAINERS_READY),"Retorno, bolsa ou estado fora do escopo")
    table=GameData::Item::DATA
    need(table.size==1180 && table.delete(K::ID).equal?(K.instance_variable_get(:@own_item)) &&
      Marshal.dump(table)==K.instance_variable_get(:@stock) && File.binread(K::ITEM_DISK,300_000)==disk &&
      File.binread(READY,64)==READY_WORD+LF && File.binread(K::READY,64)==K::READY_WORD+LF,
      "Registro stock não saiu limpo")
    data=[home,legs,[*@stand,8,7,8],@decisions,@units,[1,*@removals.first],[*flags,@messages.size],
      [*down["touched"],*down["arrived"]],[1179,1180,table.size,GameData::Item.exists?(K::ID) ? 1 : 0],stats]
    File.binwrite(out,(["JOHTO_AMPHAROS_CURE_RESULT_V1",token]+data.map { |row| row.join(",") }).join(LF)+LF)
  ensure
    @arming=false
    item=K.instance_variable_get(:@own_item)
    GameData::Item::DATA.delete(K::ID) if item && GameData::Item::DATA[K::ID].equal?(item)
    O.instance_variable_set(:@autosave_audit,nil)
    scene.dispose if scene
  end
end
