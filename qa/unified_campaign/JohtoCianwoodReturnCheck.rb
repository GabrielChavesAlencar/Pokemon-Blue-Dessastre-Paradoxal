# Genuine stock traversal from Cianwood dock to a dry Olivine arrival.
load "Data/blue-johto-cianwood-r41-v48-verified.rb"
load "Data/blue-johto-cianwood-v64-verified.rb"
module JohtoCianwoodReturnCheck
  C=JohtoCianwoodR41DockCheck
  W=C::W
  Q=W::Q
  O=W::O
  K=JohtoCianwoodPharmacyCheck
  LF=W::LF
  STORY="Data/blue-johto-lighthouse-jasmine-source.rb".freeze
  MSG="Voce voltou a Olivine com a medicina. Procure Jasmine no farol.".freeze
  ARRIVAL="olivine_returned_with_medicine".freeze
  PLAN=[[6,17],[8,4],[6,1],[8,1],[6,1],[8,1],[6,20],[8,10],[6,1],[8,2],[6,1],
        [8,1],[6,2],[8,1],[6,5],[8,1],[6,3],[8,4],[6,2],[8,12],[6,2],[8,6]].freeze
  def self.need(ok,msg); O.require!(ok,"Retorno Olivine QA: #{msg}"); end
  def self.tracing?; @trace==true; end
  def self.messages; @messages; end

  module StoryUI
    def pbMessage(msg,*args)
      q=JohtoCianwoodReturnCheck
      q.need(msg==q::MSG && args.empty? && q.messages.empty?,"Mensagem não é o retorno original único")
      q.messages<<msg
      nil
    end
  end
  module EnterTrace
    def trigger(event,*args)
      q=JohtoCianwoodReturnCheck
      return super unless event==:on_enter_map && q.tracing?
      chain=caller_locations(1,2)
      result=super
      q.observe(chain,args)
      result
    end
  end
  def self.observe(chain,args)
    actual=chain.map { |p| [p.path,p.lineno,p.base_label] }
    row=[*args,*O.position]
    need(actual==@callers && args.length==1 && row==@expected_entries[@entries.size],
         "Chegada fora de MapFactory: #{actual.inspect}, #{row.inspect}")
    @entries<<row
  end

  def self.decode(raw)
    ls=raw.split(LF,-1)
    need(ls.size==4 && ls[0]=="JOHTO_CIANWOOD_RETURN_CONFIG_V1" && ls[3]=="" &&
         ls[1].bytesize==24 && ls[1].delete("0123456789abcdef").empty?,"Wire inválido")
    ids=O.integers(ls[2],4)
    need(ids.uniq.size==4 && ids.all? { |n| (800...1000).cover?(n) },"Mapas fora de QA")
    [ls[1],ids]
  end

  def self.check_map(id,label,size,factory,ids,water)
    m=$game_map
    need([m.map_id,m.name,[m.width,m.height]]==[id,label,size] && m.events.empty? &&
         (factory.maps.compact.map(&:map_id)-ids).empty? && factory.equal?($map_factory) &&
         $PokemonGlobal.surfing==water && !$game_temp.player_transferring &&
         !$game_player.through && !pbMapInterpreter.running?,"Mapa/terreno não é original")
    water ? need(W.water(O.position),"Saiu de água livre") : O.on_foot!
  end

  def self.deny(method,flags,tool)
    old=flags.dup
    need(method.call(tool)==false && flags==old && @messages.empty?,"Marco prematuro")
    0
  end

  def self.run(cfg,out)
    token,ids=decode(File.binread(cfg,241)); c,s,r,o=ids
    home=[c,38,37]; board=[c,39,37]; ce=[c,41,37]; sw=[s,0,43]; sn=[s,55,0]; rs=[r,34,77]
    rw=[r,47,36]; margin=[r,47,35]; re=[r,47,32]; olivine=[o,0,32]
    Q.phase("CIANWOOD_RETURN_READY_AND_NATIVE_CONTROLS")
    need([$data_system.start_map_id,$data_system.start_x,$data_system.start_y]==home &&
      !defined?(BlueRegions) && !defined?(BlueJohtoEcruteak) && !defined?(BlueJohtoOlivineCianwood) &&
      !$DEBUG,"Início fora de QA")
    %w[registry regions pilot].each { |n| load "Data/blue-johto-well-#{n}.rb" }
    load Q::STORY
    load STORY
    j=BlueJohtoOlivineCianwood
    method=j.method(:return_to_olivine)
    need(method.owner==j.singleton_class && method.receiver.equal?(j) &&
         method.parameters==[[:opt,:tool_ready]] &&
         File.realpath(method.source_location.first)==File.realpath(STORY),"Retorno não veio da fonte fixada")
    @messages=[]
    j.singleton_class.prepend(StoryUI)
    badge=W.runtime_setup(c)
    Q.singleton_class.prepend(C::DockGate)
    O.start_new
    factory=$map_factory
    check_map(c,"Cianwood Original Dock Regional QA",[42,66],factory,ids,false)
    need(O.position==home && $PokemonGlobal.blue_regions.nil? && $player.party.empty? &&
      Dir.empty?(SaveData::SAVE_DIR) && $bag.quantity(:HM03)==0 && ($player.autosave_steps||0)==0 &&
      !$game_switches[96] && !$game_switches[97],"Novo jogo fora do cais original")
    state=BlueRegions.new_state("JOHTO"); $PokemonGlobal.blue_regions=state
    flags=j.progress
    need(flags.empty? && BlueRegions.local_achievements(state,"JOHTO").empty?,"Estado frio inválido")
    decisions=[deny(method,flags,true)]
    flags.merge!({"cianwood_visited"=>true,"route41_visited"=>true})
    bag=Marshal.dump($bag); switches=Marshal.dump($game_switches); badges=$player.badges.dup
    before=Q.count; saves=$game_system.save_count; bumps=$stats.bump_count
    set,change=factory.method(:setCurrentMap),factory.method(:setMapChanged)
    sf,sl=set.source_location; cf,cl=change.source_location
    need(set.owner==factory.class && set.owner==change.owner && sf && sf==cf && cl-sl==51,"MapFactory não é stock")
    @callers=[[cf,cl+1,"setMapChanged"],[sf,sl+15,"setCurrentMap"]]
    @entries=[]; @expected_entries=[[c,*sw],[s,*rs],[r,*olivine]]
    scene=Scene_Map.new; $scene=scene; scene.createSpritesets; Graphics.transition(0)
    EventHandlers.singleton_class.prepend(EnterTrace); @trace=true
    C.instance_variable_set(:@tracing,true)
    need(W.water(board) && $game_map.passable?(38,37,6,$game_player),"Cais não permite Surf")
    C.refuse(home,1)
    need($bag.add(:HM03,1),"HM03 anterior ausente")
    student=Pokemon.new(:TOTODILE,5); $player.party.replace([student]); taught=Q.teach(student,scene)
    C.refuse(home,2)
    need(!j.surf_allowed?(true) && BlueRegions.award(state,"JOHTO","FOG") &&
         j.surf_allowed?(true) && !j.surf_allowed?(false),"Fog não é regional ou Surf liberou sem item")
    control=Pokemon.new(:TOTODILE,5)
    need(control.compatible_with_move?(:SURF) && !control.hasMove?(:SURF),"Controle não é compatível")
    $player.party.replace([control]); C.refuse(home,3); $player.party.replace([student])
    decisions<<deny(method,flags,true)
    K.register_runtime_item
    need($bag.add(K::ID,1) && $bag.quantity(K::ID)==1,"Reconstituição da unidade V64 falhou")
    flags["cianwood_medicine_received"]=true
    decisions<<deny(method,flags,false)
    prior=flags.dup; carrying=Marshal.dump($bag)
    expected=Marshal.load(Marshal.dump(state)); expected["johto_pilot"][ARRIVAL]=true

    Q.phase("CIANWOOD_RETURN_NATIVE_WATER_TO_R41")
    need(Q.advance(board,true,true,6)==[*board,1],"Embarque não foi Surf")
    legs=[W.ocean(c,[6]*2)]
    edge1=W.cross(scene,factory,ce,sw,6,ids)
    check_map(s,"Route 41 Regional Aquatic QA",[70,98],factory,ids,true)

    Q.phase("CIANWOOD_RETURN_NATIVE_R41_98_WATER_STEPS")
    legs<<W.ocean(s,PLAN.flat_map { |d,n| [d]*n })
    need(O.position==sn && @entries==@expected_entries.take(1) && flags==prior && @messages.empty?,
         "Corredor R41 falhou ou escreveu o retorno cedo")
    edge2=W.cross(scene,factory,sn,rs,8,ids)
    check_map(r,"Route 40 Dry Shore Regional QA",[48,78],factory,ids,true)

    Q.phase("CIANWOOD_RETURN_NATIVE_R40_LANDING")
    legs<<W.ocean(r,W::PLAN.reverse.flat_map { |d,n| [W::INV.fetch(d)]*n })
    need(O.position==rw && @entries==@expected_entries.take(2) && flags==prior &&
         Marshal.dump($bag)==carrying,"R40/medicina não correspondem")
    land=Q.advance(margin,false,false,8)
    need(land==[*margin,0] && flags==prior,"Desembarque marcou progresso sem Olivine")
    legs<<O.dry_walk(re)
    O.cross_pbs(scene,re,olivine,6)
    check_map(o,"Olivine North Regional QA",[72,70],factory,ids,false)

    Q.phase("CIANWOOD_RETURN_OLIVINE_AUTHORED_ARRIVAL_ONCE")
    need(O.position==olivine && @entries==@expected_entries && flags==prior && @messages.empty? &&
         $bag.quantity(K::ID)==1 && $bag.quantity(:HM03)==1 && student.hasMove?(:SURF) &&
         j.surf_allowed?(true),"Retorno só pode ser vinculado à chegada seca real")
    need(method.call(true)==true && @messages==[MSG] && state==expected &&
         Marshal.dump($bag)==carrying,"Retorno original não marcou uma só chegada")
    decisions<<1
    need(method.call(true)==false && @messages==[MSG] && state==expected &&
         Marshal.dump($bag)==carrying,"Retorno original duplicou")
    decisions<<0
    delta=Q.count.zip(before).map { |x,y| x-y }
    gate=Q.instance_variable_get(:@gate); prompts=Q.instance_variable_get(:@prompts)
    need(legs==[2,98,56,3] && delta==[4,160,1,164] && gate==[1,2,3,0] && prompts[:surf].size==1 &&
         O.position==olivine && $stats.bump_count==bumps && $player.badges==badges &&
         $player.party==[student] && BlueRegions.local_achievements(state,"JOHTO")==["FOG"] &&
         Marshal.dump($game_switches)==switches && Dir.empty?(SaveData::SAVE_DIR) &&
         $game_system.save_count==saves && !defined?(BlueJohtoJasmine) &&
         [Object.instance_method(:pbCheckHiddenMoveBadge).owner,Object.instance_method(:pbCheckHiddenMoveBadge).source_location]==
         [badge.owner,badge.source_location],"Contadores/estado divergiram: #{legs.inspect} #{delta.inspect}")
    bits=[$bag.quantity(K::ID),$bag.quantity(:HM03),@messages.size,
          flags.key?("olivine_medicine_delivered") ? 1 : 0,flags.key?("olivine_ampharos_healed") ? 1 : 0]
    table=GameData::Item::DATA
    need($bag.remove(K::ID,1) && $bag.remove(:HM03,1) && Marshal.dump($bag)==bag &&
         table.delete(K::ID).equal?(K.instance_variable_get(:@own_item)) &&
         Marshal.dump(table)==K.instance_variable_get(:@stock) &&
         File.binread(K::ITEM_DISK,300_000)==K.instance_variable_get(:@disk),"Limpeza de QA alterou o estoque")
    $player.party.clear
    data=[home,legs,gate,taught,edge1,edge2,land,[*re,6,*olivine],@entries.flatten,decisions,bits,O.position,
          [*delta,Dir.children(SaveData::SAVE_DIR).size,$game_system.save_count-saves]]
    File.binwrite(out,(["JOHTO_CIANWOOD_RETURN_RESULT_V1",token]+data.map { |row| row.join(",") }).join(LF)+LF)
  ensure
    @trace=false
    Q.instance_variable_set(:@active,false)
    C.instance_variable_set(:@tracing,false)
    item=K.instance_variable_get(:@own_item)
    GameData::Item::DATA.delete(K::ID) if item && GameData::Item::DATA[K::ID].equal?(item)
    scene.dispose if scene
  end
end
