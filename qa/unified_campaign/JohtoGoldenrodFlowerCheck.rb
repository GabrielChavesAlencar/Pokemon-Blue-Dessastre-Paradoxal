# Real Flower Shop doors and Squirt Bottle native receive, no watering/battle.
module JohtoGoldenrodFlowerCheck
  O=JohtoOpeningNativeCheck
  PHASE="Data/blue-johto-azalea-phase.txt".freeze
  LF=10.chr.freeze
  ITEM=:SQUIRTBOTTLE

  def self.need(ok,msg); O.require!(ok,"Goldenrod Flower QA: #{msg}"); end
  def self.active?; @active==true; end
  def self.records; @records; end
  def self.messages; @messages; end
  def self.receives; @receives; end

  module StoryWitness
    def flower_shop
      q=JohtoGoldenrodFlowerCheck
      return super unless q.active?
      plain=plain_earned?
      ready=marker?(BlueJohtoGoldenrod::FLOWER_READY,BlueJohtoGoldenrod::FLOWER_READY_VALUE)
      result=super
      q.records << [plain,ready,result,progress["goldenrod_squirtbottle_received"]==true,$bag.quantity(ITEM)]
      result
    end
    def pbReceiveItem(item,quantity=1)
      q=JohtoGoldenrodFlowerCheck
      return super unless q.active?
      q.need(item==ITEM && quantity==1 && q.receives.empty?,"O evento tentou entregar outro item ou duplicar")
      before=$bag.quantity(item)
      value=super(item,quantity)
      q.receives << [quantity,before,$bag.quantity(item),value==true ? 1 : 0]
      value
    end
    def pbMessage(text,*args)
      q=JohtoGoldenrodFlowerCheck
      return super unless q.active?
      q.need(args.empty?,"Floricultura abriu um menu inesperado")
      q.messages << text.to_s
      nil
    end
  end

  def self.decode_config(raw)
    lines=raw.split(LF,-1)
    need(raw.bytesize<=240 && lines.length==4 && lines[0]=="JOHTO_GOLDENROD_FLOWER_CONFIG_V1" &&
         lines[3]=="" && lines[1].bytesize==24 && lines[1].delete("0123456789abcdef").empty?,
         "Wire da floricultura inválido")
    ids=O.integers(lines[2],3)
    need(ids.uniq.length==3 && ids.all? { |n| (800...1000).cover?(n) },"IDs fora do fixture regional")
    [lines[1],ids]
  end

  def self.cross(scene,src,threshold,dst,arrival,face)
    ev=$game_map.events.fetch(1)
    need(ev.list.map(&:code)==[201,0] && ev.list.first.parameters==[0,dst,*arrival,face,0],
         "A soleira não contém o destino exato")
    row=O.cross(scene,{"source"=>src,"event"=>1,"threshold"=>threshold,"destination"=>dst,"arrival"=>arrival},dry:true)
    need($game_player.direction==face,"Direção da chegada divergiu")
    row
  end

  def self.talk(shop)
    at=[shop,3,6]
    ev=$game_map.events.fetch(2)
    need(O.position==at && [ev.x,ev.y]==[3,5] && ev.trigger==0 && !ev.through &&
         ev.character_name=="NPC_DPP_PokeMart_Woman" && ev.list.map(&:code)==[355,0] &&
         ev.list.first.parameters==["BlueJohtoGoldenrod.flower_shop"] && !ev.starting && !pbMapInterpreter.running?,
         "Pessoa não é o evento físico do balcão")
    count=@records.size; @messages=[]
    $game_player.turn_generic(8)
    need($game_player.check_event_trigger_there([0]) && ev.starting,"Botão não selecionou a florista")
    interpreter=pbMapInterpreter
    interpreter.setup_starting_event
    need(interpreter.running? && interpreter.instance_variable_get(:@event_id)==ev.id,
         "Evento físico selecionado divergiu")
    deadline=System.uptime+5
    while interpreter.running?
      interpreter.update
      need(!$game_temp.player_transferring && System.uptime<deadline,"Evento travou ou tentou voltar")
      Graphics.update
    end
    need(O.position==at && !ev.starting && @records.size==count+1,"Evento não executou exatamente uma vez")
    O.position
  end

  def self.verify_native_item
    item=GameData::Item.get(ITEM)
    need(item.id==ITEM && item.is_key_item? && item.pocket==8 && item.price==0 &&
         item.field_use==0 && item.battle_use==0 && !item.consumed_after_use?,
         "Squirt Bottle fora do contrato stock (chave, bolso 8, não consumível)")
    item
  end

  def self.mark_native_item
    verify_native_item
    mode=File::WRONLY|File::CREAT|File::EXCL|File::BINARY
    File.open(BlueJohtoGoldenrod::FLOWER_READY,mode,0600) { |f| f.write(BlueJohtoGoldenrod::FLOWER_READY_VALUE) }
  end

  def self.run(cfg,result)
    token,(_,city,shop)=decode_config(File.binread(cfg,241))
    home=[city,38,10]; stance=[shop,3,6]
    File.binwrite(PHASE,"GOLDENROD_FLOWER_WALK_TO_FACADE")
    need([$data_system.start_map_id,$data_system.start_x,$data_system.start_y]==home &&
         !defined?(BlueRegions) && !defined?(BlueJohtoGoldenrod) && !defined?(BlueMusic) && !$DEBUG,
         "O ensaio não começa na calçada do Ginásio já comprovada")
    %w[registry regions pilot].each { |name| load "Data/blue-johto-well-#{name}.rb" }
    load "Data/blue-johto-ilex-goldenrod.rb"
    music=EventHandlers.remove(:on_enter_map,:blue_johto_battle_music)
    need(music.is_a?(Proc) && File.basename(music.source_location[0])=="blue-johto-well-pilot.rb" &&
         !Object.ancestors.include?(BlueJohtoPilot::BattleMusic),"Música opcional fora da revisão")
    story=BlueJohtoGoldenrod.method(:flower_shop)
    item_api=Object.instance_method(:pbReceiveItem)
    BlueJohtoGoldenrod.singleton_class.prepend(StoryWitness)
    need(BlueJohtoGoldenrod.method(:flower_shop).super_method==story &&
         !File.exist?(BlueJohtoGoldenrod::FLOWER_READY),"Não é o roteiro original ou já há marcador")
    @active=true; @records=[]; @receives=[]
    O.start_new
    need(O.position==home && $PokemonGlobal.blue_regions.nil? && Dir.empty?(SaveData::SAVE_DIR) &&
         ($player.autosave_steps||0)==0 && $player.party.empty? && $bag.quantity(ITEM)==0,
         "Novo perfil não está isolado")
    state=BlueRegions.new_state("JOHTO")
    $PokemonGlobal.blue_regions=state
    flags=BlueJohtoGoldenrod.progress
    need(flags.empty? && BlueRegions.award(state,"JOHTO","HIVE"),"Hive anterior não pôde ser reintroduzida")
    initial_bag=Marshal.dump($bag)
    native_badges=$player.badges.dup
    native_count=$player.badge_count
    money=$player.money
    distance=$stats.distance_walked
    scene=Scene_Map.new
    $scene=scene
    scene.createSpritesets
    Graphics.transition(0)
    O.begin_autosave_audit(0)
    initial=O.position
    inside=cross(scene,city,[43,7],shop,[5,8],8)
    need($game_map.name=="Goldenrod Flower Shop Regional QA" && [$game_map.width,$game_map.height]==[10,11],
         "A fachada não abriu a sala proposta")
    legs=[inside["steps"],O.dry_walk(stance)]

    File.binwrite(PHASE,"GOLDENROD_FLOWER_DENY_WITHOUT_PLAIN")
    mark_native_item
    first=talk(shop)
    need(@records==[[false,true,false,false,0]] && @receives.empty? && @messages.empty? &&
         flags.empty? && Marshal.dump($bag)==initial_bag,"Sem Plain, recebeu o item ou mudou estado")

    File.binwrite(PHASE,"GOLDENROD_FLOWER_DENY_UNREADY_ITEM")
    File.unlink(BlueJohtoGoldenrod::FLOWER_READY)
    # The previous real Whitney run established Plain once; only that
    # precondition is replayed here, not the battle or the reward event.
    need(BlueRegions.award(state,"JOHTO","PLAIN")==true,"Plain anterior não pôde ser reintroduzida")
    talk(shop)
    need(@records.last==[true,false,false,false,0] && @receives.empty? &&
         @messages==["A SquirtBottle ainda nao foi instalada no piloto de Johto."] &&
         flags.empty? && Marshal.dump($bag)==initial_bag,"Com item não pronto, recebeu prêmio ou mudou estado")

    File.binwrite(PHASE,"GOLDENROD_FLOWER_REAL_ITEM_RECEIPT")
    mark_native_item
    talk(shop)
    need(@records.last==[true,true,true,true,1] && @receives==[[1,0,1,1]] &&
         @messages.last=="Florista: cuide desta SquirtBottle e observe a arvore da Rota 36!" &&
         flags=={"goldenrod_squirtbottle_received"=>true} && $bag.quantity(ITEM)==1,
         "Squirt Bottle não veio do recebimento nativo genuíno")
    earned_bag=Marshal.dump($bag)

    left=cross(scene,shop,[5,9],city,[43,8],2)
    legs << left["steps"]
    File.binwrite(PHASE,"GOLDENROD_FLOWER_REVISIT")
    legs << cross(scene,city,[43,7],shop,[5,8],8)["steps"]
    legs << O.dry_walk(stance)
    again=talk(shop)
    need(@records==[[false,true,false,false,0],[true,false,false,false,0],
                    [true,true,true,true,1],[true,true,false,true,1]] &&
         @receives==[[1,0,1,1]] && @messages.empty? && Marshal.dump($bag)==earned_bag,
         "Reentrada mudou a bolsa, repetiu prêmio ou reabriu conversa")
    File.binwrite(PHASE,"GOLDENROD_FLOWER_BACK_TO_GYM_STREET")
    legs << cross(scene,shop,[5,9],city,[43,8],2)["steps"]
    legs << O.dry_walk(home)
    audit=O.autosave_audit
    steps=[audit[:steps],audit[:walk],$player.autosave_steps,$stats.distance_walked-distance]
    need(legs==[8,4,5,1,4,5,7] && O.position==home && steps==[34,34,34,34] &&
         [audit[:thresholds],audit[:bumps],audit[:landings]]==[[],[],[]],
         "Trajeto divergiu: trechos=#{legs.inspect} passos=#{steps.inspect}")
    need($PokemonGlobal.blue_regions.equal?(state) && flags=={"goldenrod_squirtbottle_received"=>true} &&
         BlueRegions.local_achievements(state,"JOHTO")==["HIVE","PLAIN"] &&
         $player.badges==native_badges && $player.badge_count==native_count &&
         $player.party.empty? && $player.money==money && Marshal.dump($bag)==earned_bag &&
         Object.instance_method(:pbReceiveItem)==item_api && Dir.empty?(SaveData::SAVE_DIR) &&
         $game_system.save_count==audit[:save_count],"Item, achados, insígnias ou saves fora do escopo")
    bits=@records.flatten.map { |v| v.is_a?(Integer) ? v : (v ? 1 : 0) }
    data=[initial,legs,[*inside["touched"],*inside["arrived"]],first,bits,@receives.first,
          [*left["touched"],*left["arrived"]],again,O.position,
          [audit[:steps],audit[:walk],audit[:thresholds].size,Dir.children(SaveData::SAVE_DIR).size]]
    File.binwrite(result,(["JOHTO_GOLDENROD_FLOWER_RESULT_V1",token]+data.map { |r| r.join(",") }).join(LF)+LF)
  ensure
    @active=false
    O.instance_variable_set(:@autosave_audit,nil)
    scene.dispose if scene
  end
end
