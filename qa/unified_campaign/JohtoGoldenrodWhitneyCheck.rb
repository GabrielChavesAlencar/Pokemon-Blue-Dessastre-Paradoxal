module JohtoGoldenrodWhitneyCheck
  O=JohtoOpeningNativeCheck
  PHASE="Data/blue-johto-azalea-phase.txt".freeze
  LF=10.chr.freeze
  TEAM=[[:CLEFAIRY,17,nil,[:DOUBLESLAP,:MIMIC,:ENCORE,:METRONOME]],
        [:MILTANK,19,:LUMBERRY,[:ROLLOUT,:ATTRACT,:STOMP,:MILKDRINK]]].freeze
  TYPE=:BLUE_JOHTO_WHITNEY
  SCRIPT=('if BlueJohtoGoldenrod.progress&.fetch("goldenrod_whitney_won", false); ' +
          'BlueJohtoGoldenrod.whitney_badge; else; BlueJohtoGoldenrod.whitney; end').freeze

  def self.need(ok,msg); O.require!(ok,"Whitney/Plain QA: #{msg}"); end
  def self.active?; @active==true; end
  def self.armed?; @armed==true; end
  def self.results; @results; end
  def self.messages; @messages; end
  def self.battles; @battles; end
  def self.phase(label); File.binwrite(PHASE,label); end

  module StoryWitness
    def whitney
      value=super
      JohtoGoldenrodWhitneyCheck.results << [:battle,value,plain_earned?] if JohtoGoldenrodWhitneyCheck.active?
      value
    end
    def whitney_badge
      value=super
      JohtoGoldenrodWhitneyCheck.results << [:claim,value,plain_earned?] if JohtoGoldenrodWhitneyCheck.active?
      value
    end
    def pbMessage(text,*args)
      return super unless JohtoGoldenrodWhitneyCheck.active?
      JohtoGoldenrodWhitneyCheck.need(args.empty?,"O diálogo da líder não é um menu inesperado")
      JohtoGoldenrodWhitneyCheck.messages << text.to_s
      nil
    end
  end

  module Commands
    def pbStartBattle(battle)
      super
      q=JohtoGoldenrodWhitneyCheck
      q.phase("WHITNEY_NATIVE_SCENE_STARTED")
      trainer=Array(battle.opponent).first
      @qa_foes=battle.pbParty(1).compact
      @qa_choices=0
      q.need(battle.singleBattle? && Array(battle.opponent).size==1 && trainer &&
             [trainer.trainer_type,trainer.name,trainer.version]==[TYPE,"Whitney",0] &&
             trainer.items==[:SUPERPOTION,:SUPERPOTION] &&
             @qa_foes.map { |p| [p.species,p.level,p.item_id,p.moves.map(&:id)] }==TEAM &&
             @qa_foes[1].ability_index==1 && @qa_foes.all? { |p| p.hp==p.totalhp } &&
             battle.pbParty(0).compact.map { |p| [p.species,p.level,p.moves.map(&:id)] }==
              [[:MACHAMP,80,[:BRICKBREAK]]] &&
             battle.decision==0 && !BlueJohtoGoldenrod.plain_earned?,
             "O motor não carregou exatamente Whitney v0 e o time/testemunha esperados")
    end
    def pbCommandMenu(*); 0; end
    def pbDisplayConfirmMessage(text,*)
      JohtoGoldenrodWhitneyCheck.need(text.include?("Will you switch your Pokémon?"),
                                      "Confirmação inesperada em batalha")
      false
    end
    def pbDisplayPausedMessage(text,&animation)
      pbDisplayMessage(text,true,&animation)
    end
    def pbFightMenu(index,*)
      q=JohtoGoldenrodWhitneyCheck
      q.phase("WHITNEY_NATIVE_MOVES")
      move=@battle.battlers.fetch(index).moves.index { |m| m && m.id==:BRICKBREAK }
      q.need(index==0 && move && @qa_choices<12 && (yield move),"Motor não aceitou escolha da prova")
      @qa_choices+=1
    end
    def pbEndBattle(result)
      q=JohtoGoldenrodWhitneyCheck
      q.phase("WHITNEY_NATIVE_SCENE_ENDED")
      q.battles << [result,@battle.decision,*@qa_foes.map(&:hp),@qa_choices,
                   BlueJohtoGoldenrod.plain_earned? ? 1 : 0,
                   BlueJohtoGoldenrod.progress.key?("goldenrod_whitney_won") ? 1 : 0]
      super
    end
  end

  module SceneSelector
    def create_battle_scene
      scene=super
      return scene unless JohtoGoldenrodWhitneyCheck.active?
      JohtoGoldenrodWhitneyCheck.need(JohtoGoldenrodWhitneyCheck.armed? && scene.is_a?(Battle::Scene) &&
          scene.respond_to?(:pbUpdateSubstituteSprite,true) && scene.respond_to?(:pbForceEndSpeech,true),
          "Batalha fora da interação da líder ou cena gráfica ausente")
      scene.extend(Commands)
      scene
    end
  end

  def self.decode_config(raw)
    lines=raw.split(LF,-1)
    need(raw.bytesize<=240 && lines.length==4 && lines[0]=="JOHTO_GOLDENROD_WHITNEY_CONFIG_V1" &&
         lines[3]=="" && lines[1].bytesize==24 && lines[1].delete("0123456789abcdef").empty?,
         "Wire da Whitney inválido")
    ids=O.integers(lines[2],3)
    need(ids.uniq.length==3 && ids.all? { |n| (800...1000).cover?(n) },"IDs fora do fixture regional")
    [lines[1],ids]
  end

  def self.interact(scene,gym)
    at=[gym,13,5]
    event=$game_map.events.fetch(2)
    need(O.position==at && [event.x,event.y]==[13,4] && event.trigger==0 && !event.through &&
         event.character_name=="NPC_HGSS_Whitney" && event.list.map(&:code)==[355,0] &&
         event.list.first.parameters==[SCRIPT] && !event.starting && !pbMapInterpreter.running?,
         "Whitney não é o mesmo evento físico de V16")
    @messages=[]
    baseline=@results.length
    $game_player.turn_generic(8)
    need($game_player.check_event_trigger_there([0]) && event.starting,"Botão não selecionou Whitney")
    deadline=System.uptime+90
    loop do
      Graphics.update
      Input.update
      scene.update
      break unless event.starting || pbMapInterpreter.running?
      need(System.uptime<deadline && !($game_temp.player_transferring),"Evento não terminou")
    end
    need(O.position==at && @results.length==baseline+1 && !$game_temp.player_transferring,
         "Interação não chamou exatamente uma etapa de Whitney")
  end

  def self.run(cfg,result)
    token,(_,city,gym)=decode_config(File.binread(cfg,241))
    home=[gym,6,24]; stance=[gym,13,5]
    phase("WHITNEY_PHYSICAL_STANCE")
    need([$data_system.start_map_id,$data_system.start_x,$data_system.start_y]==home &&
         !defined?(BlueRegions) && !defined?(BlueJohtoGoldenrod) && !defined?(BlueMusic) && !$DEBUG,
         "Ensaio não começa na chegada original já provada")
    %w[registry regions pilot].each { |name| load "Data/blue-johto-well-#{name}.rb" }
    load "Data/blue-johto-ilex-goldenrod.rb"
    music=EventHandlers.remove(:on_enter_map,:blue_johto_battle_music)
    need(music.is_a?(Proc) && File.basename(music.source_location[0])=="blue-johto-well-pilot.rb" &&
         !Object.ancestors.include?(BlueJohtoPilot::BattleMusic),"Callback de música opcional fora da revisão")
    originals=[:whitney,:whitney_badge].map { |m| BlueJohtoGoldenrod.method(m) }
    BlueJohtoGoldenrod.singleton_class.prepend(StoryWitness)
    need([:whitney,:whitney_badge].map { |m| BlueJohtoGoldenrod.method(m).super_method }==originals,
         "Callbacks não chamam o roteiro original")
    BattleCreationHelperMethods.singleton_class.prepend(SceneSelector)
    @active=true; @armed=false; @results=[]; @messages=[]; @battles=[]
    O.start_new
    need(O.position==home && $PokemonGlobal.blue_regions.nil? && Dir.empty?(SaveData::SAVE_DIR) &&
         ($player.autosave_steps||0)==0 && $player.party.empty? && !$game_switches[97] &&
         !Input.press?(Input::CTRL) && BlueJohtoGoldenrod.trainers_ready?,
         "Perfil ou elenco nativo de Whitney não está pronto")
    state=BlueRegions.new_state("JOHTO")
    $PokemonGlobal.blue_regions=state
    flags=BlueJohtoGoldenrod.progress
    need(flags.empty? && BlueRegions.award(state,"JOHTO","HIVE"),"Hive prévia não pôde ser reintroduzida")
    flags["ilex_passed"]=true
    flags["goldenrod_radio_quiz"]=true
    prereq=flags.dup
    native_badges=$player.badges.dup
    native_badge_count=$player.badge_count
    distance=$stats.distance_walked
    scene=Scene_Map.new
    $scene=scene
    scene.createSpritesets
    Graphics.transition(0)
    O.begin_autosave_audit(0)
    start=O.position
    legs=[O.dry_walk(stance)]
    $game_player.update
    need(!$game_player.instance_variable_get(:@moved_this_frame),"Frame da caminhada ainda pendente")
    phase("WHITNEY_PLAIN_EARLY_REFUSAL")
    claim=BlueJohtoGoldenrod.whitney_badge
    plain=BlueJohtoGoldenrod.plain_earned?
    won=flags.key?("goldenrod_whitney_won")
    need(claim==false && !plain && !won && flags==prereq &&
         @messages==["Ainda e necessario vencer Whitney."],"Plain não recusou antes da vitória")
    early=[claim ? 1 : 0,plain ? 1 : 0,won ? 1 : 0]

    phase("WHITNEY_NATIVE_BATTLE")
    partner=Pokemon.new(:MACHAMP,80)
    partner.moves.clear
    partner.learn_move(:BRICKBREAK)
    need(partner.moves.map(&:id)==[:BRICKBREAK] && partner.hp>0,"Amostra não é atacante nativo apto")
    $player.party.replace([partner])
    @armed=true
    interact(scene,gym)
    @armed=false
    phase("WHITNEY_POST_WIN_NO_PLAIN")
    fight=@battles.first
    need(@battles.length==1 && fight[0,4]==[1,1,0,0] && (1..12).cover?(fight[4]) && fight[5,2]==[0,0] &&
         @results==[[:claim,false,false],[:battle,true,false]] &&
         @messages==["Whitney: buaaa! Eu perdi! Fale comigo de novo..."] &&
         flags==prereq.merge("goldenrod_whitney_won"=>true) &&
         BlueRegions.local_achievements(state,"JOHTO")==["HIVE"],
         "Não houve vitória oficial com dois KOs, ou Plain veio cedo")

    phase("WHITNEY_PLAIN_SECOND_INTERACTION")
    interact(scene,gym)
    need(@results.last==[:claim,true,true] && @battles.length==1 &&
         @messages==["Whitney: pronto! Esta e a Plain Badge de Johto."] &&
         BlueRegions.local_achievements(state,"JOHTO")==["HIVE","PLAIN"] &&
         flags==prereq.merge("goldenrod_whitney_won"=>true,"goldenrod_plain_claimed"=>true),
         "Plain não veio no segundo botão via callback regional original")

    phase("WHITNEY_DUPLICATE_REFUSAL")
    interact(scene,gym)
    need(@results==[[:claim,false,false],[:battle,true,false],[:claim,true,true],[:claim,false,true]] &&
         @messages.empty? && @battles.length==1 && BlueRegions.local_achievements(state,"JOHTO")==["HIVE","PLAIN"],
         "Terceiro botão duplicou prêmio ou iniciou batalha")
    tool=[BlueJohtoGoldenrod.strength_allowed?(false),BlueJohtoGoldenrod.strength_allowed?(true)]
    need(tool==[false,true],"Plain não preservou a exigência da ferramenta de Strength")

    phase("WHITNEY_RETURN_TO_GOLDENROD")
    exit_ev=$game_map.events.fetch(1)
    need(exit_ev.list.map(&:code)==[201,0] && exit_ev.list.first.parameters==[0,city,38,10,2,0],
         "Soleira de retorno mudou")
    back=O.cross(scene,{"source"=>gym,"event"=>1,"threshold"=>[6,25],
                 "destination"=>city,"arrival"=>[38,10]},dry:true)
    legs<<back["steps"]
    audit=O.autosave_audit
    stats=[audit[:steps],audit[:walk],$player.autosave_steps,$stats.distance_walked-distance]
    need(legs==[26,27] && stats==[53,53,53,53] && [audit[:thresholds],audit[:landings],audit[:bumps]]==[[],[],[]] &&
         O.position==[city,38,10] && $game_player.direction==2 && $player.badges==native_badges &&
         $player.badge_count==native_badge_count && $PokemonGlobal.blue_regions.equal?(state) &&
         BlueRegions.local_achievements(state,"JOHTO")==["HIVE","PLAIN"] && $player.party==[partner] &&
         $game_system.save_count==audit[:save_count] && Dir.empty?(SaveData::SAVE_DIR),
         "Passos, saves, insígnias Decades ou grupo fora do escopo: #{stats.inspect}")
    event_bits=@results.drop(1).flat_map { |_,value,badge| [value ? 1 : 0,badge ? 1 : 0] }
    data=[start,legs,stance,early,fight,event_bits,tool.map { |b| b ? 1 : 0 },
          [*back["touched"],*back["arrived"]],
          [audit[:steps],audit[:walk],audit[:thresholds].size,Dir.children(SaveData::SAVE_DIR).size]]
    File.binwrite(result,(["JOHTO_GOLDENROD_WHITNEY_RESULT_V1",token]+data.map { |r| r.join(",") }).join(LF)+LF)
  ensure
    @active=false
    @armed=false
    O.instance_variable_set(:@autosave_audit,nil)
    scene.dispose if scene
  end
end
