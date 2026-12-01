# Independent native Theater checkpoint: only one Grunt and stock HM03.
module JohtoEcruteakTheaterSurfCheck
  O=JohtoOpeningNativeCheck
  TYPE=:BLUE_JOHTO_DANCE_ROCKET
  NAME="Rocket".freeze
  ECR="Data/blue-johto-r36-r37-ecruteak.rb".freeze
  PHASE="Data/blue-johto-azalea-phase.txt".freeze
  LF=10.chr.freeze
  RF="dance_theater_rocket_defeated".freeze
  HF="ecruteak_surf_rewarded".freeze
  GM="Obrigado! Use Surf quando conquistar a insígnia correta de Johto.".freeze
  RM="A apresentacao das Kimono Girls esta segura novamente.".freeze

  def self.need(ok,msg); O.require!(ok,"Teatro Ecruteak QA: #{msg}"); end
  def self.phase(msg); File.binwrite(PHASE,msg); end
  def self.armed?; @armed==true; end
  def self.note_scene; @scenes+=1; end
  def self.outcomes; @outcomes; end
  def self.rockets; @rockets; end
  def self.gifts; @gifts; end
  def self.receives; @receives; end
  def self.messages; @messages; end
  def self.quantity; $bag.quantity(:HM03); end
  def self.call_original(name,*args); @originals.fetch(name).call(*args); end

  module Witness
    def dance_theater_rocket
      r=JohtoEcruteakTheaterSurfCheck.call_original(:dance_theater_rocket)
      JohtoEcruteakTheaterSurfCheck.rockets<<[r,progress[RF]==true]
      r
    end
    def surf_reward
      r=JohtoEcruteakTheaterSurfCheck.call_original(:surf_reward)
      JohtoEcruteakTheaterSurfCheck.gifts<<[r,progress[HF]==true,JohtoEcruteakTheaterSurfCheck.quantity]
      r
    end
    def pbReceiveItem(item,qty=1)
      q=JohtoEcruteakTheaterSurfCheck
      q.need(item==:HM03 && qty==1 && progress[RF]==true && !progress[HF],"Item, quantidade ou ordem divergiram")
      before=q.quantity
      r=q.call_original(:pbReceiveItem,item,qty)
      q.receives<<[item,qty,before,q.quantity,r]
      r
    end
    def pbMessage(text,*args)
      q=JohtoEcruteakTheaterSurfCheck
      q.need(args.empty? && text.is_a?(String) && text.bytesize<512,"Diálogo fora do recorte")
      q.messages<<text
      nil
    end
  end

  def self.decode(raw)
    ls=raw.split(LF,-1)
    need(raw.bytesize<=240 && ls.size==4 && ls[0]=="JOHTO_ECR_THEATER_CONFIG_V1" &&
         ls[3]=="" && ls[1].bytesize==24 && ls[1].delete("0123456789abcdef").empty?,"Wire inválido")
    ids=O.integers(ls[2],3)
    need(ids.uniq.size==3 && ids.all? { |i| (800...1000).cover?(i) },"IDs fora da fixture")
    [ls[1],ids]
  end

  def self.confirm(scene,ev,stance,dir)
    need(O.position==stance && !ev.starting && !pbMapInterpreter.running?,"Interpretador ocupado")
    $game_player.turn_generic(dir)
    need($game_player.check_event_trigger_there([0]) && ev.starting,"A não iniciou evento")
    deadline=System.uptime+(@armed ? 50 : 5)
    loop do
      Graphics.update
      Input.update
      scene.update
      break unless ev.starting || pbMapInterpreter.running?
      need(System.uptime<deadline && !$game_temp.player_transferring,"Interação não encerrou no Teatro")
    end
    need(O.position==stance && !$game_temp.player_transferring,"Posição mudou durante a ação")
  end

  def self.actor(id,xy,sprite,call)
    ev=$game_map.events.fetch(id)
    need([ev.x,ev.y]==xy && ev.trigger==0 && !ev.through && ev.character_name==sprite &&
      ev.list.map(&:code)==[355,0] && ev.list[0].parameters==[call],"Ator do Teatro não é o fixado")
    bm=AnimatedBitmap.new("Graphics/Characters/"+sprite)
    need([bm.width,bm.height]==[256,256],"Arte nativa do Teatro não carregou")
    bm.dispose
    ev
  end

  # Capture before prepend: inherited Method equality is VM-dependent. These
  # exact receivers execute the original source while calls to pbMessage remain observed.
  def self.install_witness(story)
    owner=story.singleton_class
    names=[:dance_theater_rocket,:surf_reward,:pbReceiveItem]
    need(!owner.ancestors.include?(Witness),"Observador já instalado")
    originals=names.to_h { |n| [n,story.method(n)] }
    rocket,reward,receive=originals.values
    need([rocket,reward].all? { |m| m.receiver.equal?(story) && m.owner==owner &&
      m.parameters.empty? && File.realpath(m.source_location.first)==File.realpath(ECR) } &&
      receive.receiver.equal?(story) && receive.owner==Object &&
      receive.parameters==[[:req,:item],[:opt,:quantity]] && receive.source_location,
      "Métodos não são do pacote original")
    @originals=originals.freeze
    owner.prepend(Witness)
    need((names+[:pbMessage]).all? { |n| story.method(n).owner==Witness },"Observador não está ativo")
  end

  def self.run(cfg,result)
    token,(city,_tower,room)=decode(File.binread(cfg,241))
    home=[city,25,56]; street=[city,43,48]; gift=[room,7,12]; grunt=[room,7,7]
    phase("ECRUTEAK_THEATER_NATIVE_FACADE")
    need([$data_system.start_map_id,$data_system.start_x,$data_system.start_y]==home &&
         !defined?(BlueRegions) && !defined?(BlueJohtoEcruteak) && !$DEBUG,"Spawn fora da revisão")
    %w[registry regions pilot].each { |n| load "Data/blue-johto-well-#{n}.rb" }
    load ECR
    story=BlueJohtoEcruteak
    install_witness(story)
    music=EventHandlers.remove(:on_enter_map,:blue_johto_battle_music)
    need(music.is_a?(Proc) && File.basename(music.source_location[0])=="blue-johto-well-pilot.rb" &&
         !Object.ancestors.include?(BlueJohtoPilot::BattleMusic),"Música fora da revisão")
    BattleCreationHelperMethods.singleton_class.prepend(Picker)
    @armed=false; @scenes=0; @outcomes=[]; @rockets=[]; @gifts=[]; @receives=[]; @messages=[]
    O.start_new
    hm=GameData::Item.get(:HM03)
    need(O.position==home && $PokemonGlobal.blue_regions.nil? && $player.party.empty? &&
      ($player.autosave_steps||0)==0 && !$game_switches[96] && !$game_switches[97] &&
      !Input.press?(Input::CTRL) && Dir.empty?(SaveData::SAVE_DIR) && quantity==0 &&
      hm.id==:HM03 && hm.is_HM? && hm.consumable==false && hm.move==:SURF &&
      story.trainers_ready? && story.marker?(story::SURF_REWARD_FILE,story::SURF_REWARD_VALUE),
      "Fixture, HM03 ou backend divergiu")
    state=BlueRegions.new_state("JOHTO")
    $PokemonGlobal.blue_regions=state
    flags=story.progress
    need(flags.empty? && BlueRegions.local_achievements(state,"JOHTO").empty?,"Prêmio prévio inesperado")
    flags["ecruteak_visited"]=true # V25 actual receipt only; never seed Rocket or Fog.
    previous=flags.dup
    wins=$stats.trainer_battles_won; native=$player.badges.dup
    old_bag=Marshal.dump($bag); old_switches=Marshal.dump($game_switches); distance=$stats.distance_walked
    scene=Scene_Map.new
    $scene=scene
    scene.createSpritesets
    Graphics.transition(0)
    O.begin_autosave_audit(0)
    legs=[O.dry_walk(street)]
    e=$game_map.events.fetch(2)
    need([e.x,e.y,e.trigger]==[43,47,1] && e.list.map(&:code)==[111,201,0,412,0] &&
         e.list[1].parameters==[0,room,7,16,8,0],"Porta autoral divergiu")
    entered=O.cross(scene,{"source"=>city,"event"=>2,"threshold"=>[43,47],"destination"=>room,"arrival"=>[7,16]},dry:true)
    legs<<entered["steps"]
    need([$game_map.width,$game_map.height]==[14,19] && $game_map.events.keys.sort==[1,2,3] &&
       $map_factory.maps.compact.map(&:map_id)==[room],"Teatro abriu mapa/eventos externos")
    source=actor(2,[7,6],"NPC_HGSS_Rocket_Grunt_Man","BlueJohtoEcruteak.dance_theater_rocket")
    receiver=actor(3,[8,12],"NPC_HGSS_Gentleman","BlueJohtoEcruteak.surf_reward")

    phase("ECRUTEAK_THEATER_HM03_REFUSED_BEFORE_ROCKET")
    legs<<O.dry_walk(gift)
    confirm(scene,receiver,gift,6)
    need(@gifts==[[false,false,0]] && @receives.empty? && @scenes==0 && @messages.empty? &&
         flags==previous && quantity==0,"Gentleman adiantou HM03")
    denied=[*O.position,quantity,@receives.size,@scenes]
    legs<<O.dry_walk(grunt)
    $game_player.update
    need(!$game_player.instance_variable_get(:@moved_this_frame),"Passo anterior persistiu")

    phase("ECRUTEAK_THEATER_ROCKET_NATIVE_BATTLE")
    ally=Pokemon.new(:HAXORUS,100)
    ally.ability_index=6
    ally.moves.clear
    ally.learn_move(:DRAGONCLAW)
    ally.learn_move(:CRUNCH) # Both legal egg moves inherited from Axew; no automatic fallback.
    $player.party.replace([ally])
    need(ally.ability_id==:MOLDBREAKER && ally.hp==ally.totalhp && $player.able_pokemon_count==1 &&
         !BattleCreationHelperMethods.skip_battle?,"Time sintético inválido")
    @armed=true
    confirm(scene,source,grunt,8)
    @armed=false
    b=@outcomes.fetch(0)
    ready=previous.merge(RF=>true)
    diag="engine=#{@outcomes.inspect} scenes=#{@scenes} original=#{@rockets.inspect} msgs=#{@messages.inspect}"
    need(@outcomes.size==1 && @scenes==1 && b.take(3)==[1,1,0] && (1..3).cover?(b[3]),
         "Sem KO real: #{diag}")
    need(@rockets==[[true,true]] && @messages==[RM] && $stats.trainer_battles_won==wins+1 &&
         pbGet(1)==1 && flags==ready && quantity==0,"Resultado Rocket divergente: #{diag}")
    confirm(scene,source,grunt,8)
    need(@rockets==[[true,true],[false,true]] && @outcomes.size==1 && @scenes==1,"Rocket repetiu após vitória")
    legs<<O.dry_walk(gift)

    phase("ECRUTEAK_THEATER_HM03_NATIVE_RECEIPT_AND_RETURN")
    @messages.clear
    confirm(scene,receiver,gift,6)
    expected=ready.merge(HF=>true)
    need(@receives==[[:HM03,1,0,1,true]] && @gifts==[[false,false,0],[true,true,1]] &&
         flags==expected && quantity==1 && !story.fog_earned? && !story.surf_allowed?(true),
         "Inserção nativa HM03 ou gate pré-Fog divergiu")
    need(@messages.size==3 && @messages[0].include?("HM03") && @messages[0].include?("Surf") &&
         @messages[1].include?("HM03") && @messages.last==GM,"Textos originais da entrega divergiram")
    got=[*O.position,quantity,@receives.size,(story.surf_allowed?(true) ? 1 : 0)]
    @messages.clear
    confirm(scene,receiver,gift,6)
    need(@receives.size==1 && @gifts.last==[false,true,1] && @gifts.size==3 && @messages.empty? &&
         flags==expected && quantity==1,"Gentleman duplicou a entrega")
    duplicate=[*O.position,quantity,@receives.size,(story.surf_allowed?(true) ? 1 : 0)]
    ret=$game_map.events.fetch(1)
    need(ret.list.map(&:code)==[201,0] && ret.list.first.parameters==[0,*street,2,0],"Saída do Teatro divergiu")
    out=O.cross(scene,{"source"=>room,"event"=>1,"threshold"=>[7,17],"destination"=>city,"arrival"=>[43,48]},dry:true)
    legs<<out["steps"]
    audit=O.autosave_audit
    need(O.position==street && legs==[26,1,4,5,5,5] &&
         [audit[:steps],audit[:walk],$stats.distance_walked-distance,$player.autosave_steps]==[46]*4 &&
         [audit[:thresholds],audit[:landings],audit[:bumps]]==[[],[],[]],"Passos ou retorno divergiram")
    copy=Marshal.load(old_bag)
    need(copy.add(:HM03,1) && Marshal.dump(copy)==Marshal.dump($bag) &&
         $player.badges==native && BlueRegions.local_achievements(state,"JOHTO").empty? &&
         flags==expected && Marshal.dump($game_switches)==old_switches && Dir.empty?(SaveData::SAVE_DIR) &&
         $game_system.save_count==audit[:save_count],"Mudou outro item, insígnia, modo ou save")
    O.on_foot!
    data=[home,legs,[*entered["touched"],*entered["arrived"]],denied,b,got,duplicate,
       [*out["touched"],*out["arrived"]],[audit[:steps],audit[:walk],@scenes,Dir.children(SaveData::SAVE_DIR).size]]
    File.binwrite(result,(["JOHTO_ECR_THEATER_RESULT_V1",token]+data.map { |p| p.join(",") }).join(LF)+LF)
  ensure
    @armed=false
    O.instance_variable_set(:@autosave_audit,nil)
    scene.dispose if scene
  end
end
load "Data/blue-johto-ecruteak-theater-battle-input.rb"
