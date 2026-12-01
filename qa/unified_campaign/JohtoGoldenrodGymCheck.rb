# Real Gym doors and Whitney's pinned callbacks; no compiled trainer proof here.
module JohtoGoldenrodGymCheck
  O=JohtoOpeningNativeCheck
  PHASE="Data/blue-johto-azalea-phase.txt".freeze
  LF=10.chr.freeze
  SCRIPT=('if BlueJohtoGoldenrod.progress&.fetch("goldenrod_whitney_won", false); ' +
          'BlueJohtoGoldenrod.whitney_badge; else; BlueJohtoGoldenrod.whitney; end').freeze
  BLOCK="Whitney: conclua Ilex Forest e o quiz da Radio Tower primeiro!".freeze
  NO_TEAM="A equipe de Whitney ainda nao foi compilada no piloto de Johto.".freeze
  NO_PLAIN="Ainda e necessario vencer Whitney.".freeze

  def self.need(ok,msg); O.require!(ok,"Goldenrod Gym QA: #{msg}"); end
  def self.active?; @active==true; end
  def self.messages; @messages; end
  def self.readiness; @readiness; end
  def self.results; @results; end

  module Witness
    def trainers_ready?
      result=super
      JohtoGoldenrodGymCheck.readiness << result if JohtoGoldenrodGymCheck.active?
      result
    end
    def whitney
      result=super
      JohtoGoldenrodGymCheck.results << result if JohtoGoldenrodGymCheck.active?
      result
    end
    def pbMessage(text,*args)
      return super unless JohtoGoldenrodGymCheck.active?
      JohtoGoldenrodGymCheck.need(args.empty?,"O gate de Whitney não deveria pedir resposta")
      JohtoGoldenrodGymCheck.messages << text.to_s
      nil
    end
  end

  module NoBattleExpected
    def start(*args,**kwargs)
      if JohtoGoldenrodGymCheck.active?
        raise "O motor pediu batalha apesar de faltar a equipe; nenhuma batalha está autorizada nesta prova"
      end
      super(*args,**kwargs)
    end
  end

  def self.decode_config(raw)
    lines=raw.split(LF,-1)
    need(raw.bytesize<=240 && lines.length==4 && lines[0]=="JOHTO_GOLDENROD_GYM_CONFIG_V1" &&
         lines[3]=="" && lines[1].bytesize==24 && lines[1].delete("0123456789abcdef").empty?,
         "Wire do Ginásio inválido")
    ids=O.integers(lines[2],3)
    need(ids.uniq.length==3 && ids.all? { |n| (800...1000).cover?(n) },"IDs fora do fixture regional")
    [lines[1],ids]
  end

  def self.cross(scene,src,threshold,dst,arrival,face)
    event=$game_map.events.fetch(1)
    need(event.list.map(&:code)==[201,0] && event.list.first.parameters==[0,dst,*arrival,face,0],
         "A soleira não contém a transferência exata")
    row=O.cross(scene,{"source"=>src,"event"=>1,"threshold"=>threshold,"destination"=>dst,"arrival"=>arrival},dry:true)
    need($game_player.direction==face,"Direção da chegada divergiu")
    row
  end

  def self.interact(id)
    at=[id,13,5]
    event=$game_map.events.fetch(2)
    need(O.position==at && [event.x,event.y]==[13,4] && event.trigger==0 &&
         event.character_name=="NPC_HGSS_Whitney" && !event.through &&
         event.list.map(&:code)==[355,0] && event.list.first.parameters==[SCRIPT] &&
         !event.starting && !pbMapInterpreter.running?,"Evento físico da Whitney diverge")
    @messages=[]; @readiness=[]
    count=@results.length
    $game_player.turn_generic(8)
    need($game_player.check_event_trigger_there([0]) && event.starting,"Botão não selecionou Whitney")
    interp=pbMapInterpreter
    interp.setup_starting_event
    need(interp.running? && interp.instance_variable_get(:@event_id)==event.id,"Interpretador em evento diferente")
    deadline=System.uptime+5
    while interp.running?
      interp.update
      need(System.uptime<deadline && !$game_temp.player_transferring,"Evento travou ou solicitou transferência")
      Graphics.update
    end
    need(O.position==at && @results.length==count+1 && !event.starting,
         "Whitney não encerrou uma única interação na mesma posição")
    O.position
  end

  def self.fixture(mask)
    state=BlueRegions.new_state("JOHTO")
    $PokemonGlobal.blue_regions=state
    flags=BlueJohtoGoldenrod.progress
    need(flags.empty?,"Estado sintético de Whitney contaminado")
    if (mask&1)==1
      need(BlueRegions.award(state,"JOHTO","HIVE")==true,"Hive de recibo anterior não pôde ser reintroduzida")
    end
    flags["ilex_passed"]=true if (mask&2)==2
    flags["goldenrod_radio_quiz"]=true if (mask&4)==4
    [state,flags.dup]
  end

  def self.run(cfg,result)
    token,(_,city,gym)=decode_config(File.binread(cfg,241))
    home=[city,21,17]; stance=[gym,13,5]
    File.binwrite(PHASE,"GOLDENROD_GYM_WALK_TO_FACADE")
    need([$data_system.start_map_id,$data_system.start_x,$data_system.start_y]==home &&
         !defined?(BlueRegions) && !defined?(BlueJohtoGoldenrod) && !defined?(BlueMusic) && !$DEBUG,
         "Ensaio não começa na calçada da Torre de Rádio já verificada")
    %w[registry regions pilot].each { |name| load "Data/blue-johto-well-#{name}.rb" }
    load "Data/blue-johto-ilex-goldenrod.rb"
    music=EventHandlers.remove(:on_enter_map,:blue_johto_battle_music)
    need(music.is_a?(Proc) && File.basename(music.source_location[0])=="blue-johto-well-pilot.rb" &&
         !Object.ancestors.include?(BlueJohtoPilot::BattleMusic),"Callback opcional de áudio não corresponde")
    authored=BlueJohtoGoldenrod.method(:whitney)
    readiness=BlueJohtoGoldenrod.method(:trainers_ready?)
    BlueJohtoGoldenrod.singleton_class.prepend(Witness)
    need(BlueJohtoGoldenrod.method(:whitney).super_method==authored &&
         BlueJohtoGoldenrod.method(:trainers_ready?).super_method==readiness &&
         !File.exist?(BlueJohtoGoldenrod::TRAINERS_READY),"Não é roteiro original ou já há equipe compilada")
    TrainerBattle.singleton_class.prepend(NoBattleExpected)
    @active=true; @results=[]
    O.start_new
    need(O.position==home && $PokemonGlobal.blue_regions.nil? &&
         Dir.empty?(SaveData::SAVE_DIR) && $player.party.empty? &&
         ($player.autosave_steps||0)==0,"Perfil sintético não está vazio")
    initial=O.position
    badge_array=$player.badges.dup
    distance=$stats.distance_walked
    balance=$player.money
    bag=Marshal.dump($bag)
    scene=Scene_Map.new
    $scene=scene
    scene.createSpritesets
    Graphics.transition(0)
    O.begin_autosave_audit(0)
    into=cross(scene,city,[38,9],gym,[6,24],8)
    need($game_map.name=="Goldenrod Gym Regional QA" && [$game_map.width,$game_map.height]==[27,28] &&
         $game_map.events.keys.sort==[1,2],"Fachada não abriu o Ginásio proposto")
    legs=[into["steps"],O.dry_walk(stance)]
    records=[]
    # Negative combinations are isolated synthetic boundary tests, not
    # reachable story states. All 3 independent omissions are checked.
    [0,6,5,3,7].each do |mask|
      File.binwrite(PHASE,mask==7 ? "GOLDENROD_GYM_WHITNEY_NO_TRAINER_BUILD" : "GOLDENROD_GYM_WHITNEY_PREREQUISITES")
      state,flags=fixture(mask)
      interact(gym)
      bits=(BlueJohtoGoldenrod.earned?("HIVE") ? 1 : 0) |
           (BlueJohtoGoldenrod.progress["ilex_passed"]==true ? 2 : 0) |
           (BlueJohtoGoldenrod.progress["goldenrod_radio_quiz"]==true ? 4 : 0)
      need(bits==mask && @results.last==false &&
           @messages==[mask==7 ? NO_TEAM : BLOCK] &&
           @readiness==(mask==7 ? [false] : []) && BlueJohtoGoldenrod.progress==flags &&
           !BlueJohtoGoldenrod.plain_earned? && $PokemonGlobal.blue_regions.equal?(state),
           "Gate/compilação mudou no conjunto #{mask}: mensagens=#{@messages.inspect} prontidão=#{@readiness.inspect}")
      records << [bits,@readiness.size,@results.last ? 1 : 0]
    end
    File.binwrite(PHASE,"GOLDENROD_GYM_EARLY_PLAIN_REFUSAL")
    @messages=[]
    before=BlueJohtoGoldenrod.progress.dup
    # Deliberately invoke the second callback independently to prove it also
    # fails closed before a win; the Action Button correctly never calls it.
    claim=BlueJohtoGoldenrod.whitney_badge
    plain=BlueJohtoGoldenrod.plain_earned?
    won=BlueJohtoGoldenrod.progress.key?("goldenrod_whitney_won")
    need(claim==false && !plain && !won && @messages==[NO_PLAIN] &&
         BlueJohtoGoldenrod.progress==before &&
         BlueRegions.local_achievements($PokemonGlobal.blue_regions,"JOHTO")==["HIVE"],
         "Plain prematura ou progressão fora da fase")
    early=[claim ? 1 : 0,plain ? 1 : 0,won ? 1 : 0]
    File.binwrite(PHASE,"GOLDENROD_GYM_RETURN_RADIO_STREET")
    out=cross(scene,gym,[6,25],city,[38,10],2)
    legs << out["steps"]
    legs << O.dry_walk(home)
    audit=O.autosave_audit
    steps=[audit[:steps],audit[:walk],$player.autosave_steps,$stats.distance_walked-distance]
    need(legs==[27,26,27,26] && steps==[106,106,106,106] && O.position==home &&
         [audit[:thresholds],audit[:landings],audit[:bumps]]==[[],[],[]],
         "Trajeto mudou: trechos=#{legs.inspect}, passos=#{steps.inspect}")
    need(@results==[false,false,false,false,false] && $player.badges==badge_array && $player.party.empty? &&
         $player.money==balance && Marshal.dump($bag)==bag && Dir.empty?(SaveData::SAVE_DIR) &&
         $game_system.save_count==audit[:save_count] && BlueJohtoGoldenrod.progress==before,
         "Fora do escopo: recompensas/saves/insígnias")
    data=[initial,legs,[*into["touched"],*into["arrived"]],stance,records.flatten,early,
          [*out["touched"],*out["arrived"]],O.position,
          [audit[:steps],audit[:walk],audit[:thresholds].size,Dir.children(SaveData::SAVE_DIR).size]]
    File.binwrite(result,(["JOHTO_GOLDENROD_GYM_RESULT_V1",token]+data.map { |r| r.join(",") }).join(LF)+LF)
  ensure
    @active=false
    O.instance_variable_set(:@autosave_audit,nil)
    scene.dispose if scene
  end
end
