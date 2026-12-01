# Lab geometry on stock Inside tileset: no HGSS lifts/puzzle or production IDs.
module JohtoAzaleaBugsyCheck
  O=JohtoOpeningNativeCheck
  G=JohtoWellGateNativeCheck
  R0=JohtoWellRocket0Check
  PHASE="Data/blue-johto-azalea-phase.txt".freeze
  TYPE=:BLUE_JOHTO_BUGSY
  TEAM=[[:SCYTHER,17],[:KAKUNA,15],[:METAPOD,15]].freeze
  LF=10.chr.freeze

  def self.need(ok,msg); O.require!(ok,"Bugsy QA: #{msg}"); end
  def self.active?; @active==true; end
  def self.requested?; @requested==true; end
  def self.state; @state; end
  def self.results; @results; end
  def self.battles; @battles; end

  module StoryWitness
    def bugsy
      answer=super
      JohtoAzaleaBugsyCheck.results << answer
      answer
    end
    def pbMessage(text,*args)
      return if JohtoAzaleaBugsyCheck.active?
      super
    end
  end

  # Every combat decision/KO comes from the native graphical scene.
  module Commands
    def pbStartBattle(battle)
      super
      @qa_foes=battle.pbParty(1).compact
      @qa_party=battle.pbParty(0).compact
      trainer=Array(battle.opponent).first
      @qa_choices=0
      JohtoAzaleaBugsyCheck.need(trainer && Array(battle.opponent).length==1 &&
        [trainer.trainer_type,trainer.name,trainer.version]==[TYPE,"Bugsy",0] &&
        @qa_foes.map { |p| [p.species,p.level] }==TEAM && @qa_foes.all? { |p| p.hp>0 } &&
        @qa_party.length==1 && @qa_party.first.moves.any? { |m| m.id==:FLAMETHROWER } &&
        !BlueJohtoAzalea.hive_earned? && battle.decision==0,
        "Início da batalha, elenco histórico ou registro inicial divergiu")
    end
    def pbCommandMenu(*)
      0
    end
    def pbDisplayConfirmMessage(*)
      false
    end
    def pbDisplayPausedMessage(text,&animation)
      pbDisplayMessage(text,true,&animation)
    end
    def pbFightMenu(index,*_mechanics)
      battler=@battle.battlers[index]
      move=battler.moves.index { |m| m && m.id==:FLAMETHROWER }
      JohtoAzaleaBugsyCheck.need(move && @qa_choices<24 && (yield move),"Motor recusou Flamethrower")
      @qa_choices+=1
    end
    def pbEndBattle(result)
      JohtoAzaleaBugsyCheck.battles << [result,@battle.decision,@qa_choices,
                                      *(@qa_foes.map(&:hp)),BlueJohtoAzalea.hive_earned?]
      super
    end
  end
  module SceneSelector
    def create_battle_scene
      scene=super
      return scene unless JohtoAzaleaBugsyCheck.active?
      JohtoAzaleaBugsyCheck.need(JohtoAzaleaBugsyCheck.requested? && scene.is_a?(Battle::Scene) &&
          scene.respond_to?(:pbUpdateSubstituteSprite,true) &&
          scene.respond_to?(:pbForceEndSpeech,true) && R0.stock_audio?,
          "Batalha não esperada ou cena gráfica nativa ausente")
      scene.extend(Commands)
      scene
    end
  end

  def self.decode_config(raw)
    lines=raw.split(LF,-1)
    need(raw.bytesize<=400 && lines.length==4 && lines[0]=="JOHTO_AZALEA_BUGSY_CONFIG_V1" &&
         lines[3]=="" && lines[1].bytesize==24 && lines[1].delete("0123456789abcdef").empty?,
         "Wire regional inválido")
    ids=O.integers(lines[2],4)
    need(ids.uniq.length==4 && ids.all? { |n| (800...1000).cover?(n) },"IDs fora do fixture regional")
    [lines[1],ids]
  end

  def self.warp(scene,src,n,threshold,dest,arrival,dir,steps)
    G.cross_native(scene,src,n,threshold,dest,arrival,dir,steps)
  end

  def self.interact(scene,at)
    ev=$game_map.events.fetch(2)
    need(O.position==at && [ev.x,ev.y]==[9,5] && ev.trigger==0 &&
       ev.character_name=="NPC_HGSS_Bugsy" && ev.list.map(&:code)==[355,0] &&
       ev.list.first.parameters==["BlueJohtoAzalea.bugsy"] &&
       !ev.starting && !pbMapInterpreter.running?,"Bugsy não é o ator autêntico esperado")
    $game_player.turn_generic(8)
    need($game_player.check_event_trigger_there([0]) && ev.starting,"Botão de ação não iniciou Bugsy")
    deadline=System.uptime+115
    loop do
      Graphics.update
      Input.update
      scene.update
      break if !ev.starting && !pbMapInterpreter.running?
      need(System.uptime<deadline,"O evento de Bugsy não retornou")
    end
    need(O.position==at && !$game_temp.player_transferring,"Bugsy alterou posição física")
  end

  def self.run(config,result)
    token,ids=decode_config(File.binread(config,401))
    _,a,l,gym=ids
    start=[a,24,20]; stance=[gym,9,6]
    need([$data_system.start_map_id,$data_system.start_x,$data_system.start_y]==start &&
      !defined?(BlueJohtoAzalea) && !defined?(BlueJohtoPilot) && !defined?(BlueRegions),
      "Jogo fora do ambiente regional")
    %w[registry regions pilot azalea].each { |name| load "Data/blue-johto-well-#{name}.rb" }
    R0.keep_stock_battle_audio
    BlueJohtoAzalea.singleton_class.prepend(StoryWitness)
    BattleCreationHelperMethods.singleton_class.prepend(SceneSelector)
    @active=true; @requested=false; @results=[]; @battles=[]
    O.start_new
    need(O.position==start && $PokemonGlobal.blue_regions.nil? && Dir.empty?(SaveData::SAVE_DIR) &&
      $player.party.empty? && !$DEBUG && !Input.press?(Input::CTRL) && BlueJohtoAzalea.trainers_ready?,
      "Novo jogo ou base de batalha fora do ensaio")
    saves=$game_system.save_count
    base_badges=$player.badges.dup
    @state=BlueRegions.new_state("JOHTO")
    $PokemonGlobal.blue_regions=@state
    flags=BlueJohtoPilot.progress
    need(flags.empty? && !BlueJohtoAzalea.cut_allowed?(false) && !BlueJohtoAzalea.cut_allowed?(true) &&
      BlueRegions.field_access(@state,"JOHTO","CUT",true)==:badge,
      "Cut antes da Hive foi liberado")
    scene=Scene_Map.new
    $scene=scene
    scene.createSpritesets
    Graphics.transition(0)
    File.binwrite(PHASE,"BUGSY_GYM_PHYSICAL_WALK")
    front=warp(scene,a,1,[27,28],l,[7,10],8,15)
    inner=warp(scene,l,1,[7,3],gym,[9,36],8,7)
    need(O.dry_walk(stance)==30,"Corredor seco para Bugsy mudou")
    File.binwrite(PHASE,"BUGSY_PREREQUISITES")
    interact(scene,stance)
    need(@results==[false] && @battles.empty? && flags.empty?,"Bugsy aceitou sem as duas condições")
    # Only previously observed prerequisite is staged here, and not a Kurt
    # thank-you. The previous native Proton run proved the actual transition.
    flags["slowpoke_well_cleared"]=true
    interact(scene,stance)
    need(@results==[false,false] && @battles.empty? && !BlueJohtoAzalea.hive_earned?,
      "Bugsy aceitou sem Zephyr")
    need(flags.delete("slowpoke_well_cleared")==true && BlueRegions.award(@state,"JOHTO","ZEPHYR"),
      "Não foi possível isolar a Zephyr prévia")
    interact(scene,stance)
    need(@results==[false,false,false] && @battles.empty? && flags.empty? && !BlueJohtoAzalea.hive_earned? &&
      BlueRegions.local_achievements(@state,"JOHTO")==["ZEPHYR"] &&
      !BlueJohtoAzalea.cut_allowed?(true),"Bugsy aceitou sem resgate ou Cut aceitou sem Hive")

    File.binwrite(PHASE,"BUGSY_NATIVE_BATTLE")
    flags["slowpoke_well_cleared"]=true
    need(!flags.key?("azalea_kurt_thanked"),"A pré-condição indevida de Kurt não pode ser semeada")
    @requested=true
    $player.party.replace(R0.party_for(:ARCANINE,50,:FLAMETHROWER))
    interact(scene,stance)
    @requested=false
    witness=@battles.fetch(0)
    need(@battles.length==1 && witness[0,2]==[1,1] && (1..24).cover?(witness[2]) &&
      witness[3,3]==[0,0,0] && witness[6]==false &&
      @results==[false,false,false,true] && flags=={"slowpoke_well_cleared"=>true,"azalea_bugsy_defeated"=>true} &&
      BlueRegions.local_achievements(@state,"JOHTO")==["ZEPHYR","HIVE"] && $player.badges==base_badges,
      "A Hive não veio uma vez após vitória nativa, ou exigiu agradecimento de Kurt")
    File.binwrite(PHASE,"BUGSY_HIVE_INDEPENDENT_CUT")
    interact(scene,stance)
    cut=[BlueJohtoAzalea.cut_allowed?(false),BlueJohtoAzalea.cut_allowed?(true)]
    need(@results==[false,false,false,true,false] && @battles.length==1 && cut==[false,true] &&
      BlueRegions.field_access(@state,"JOHTO","CUT",false)==:tool &&
      BlueRegions.field_access(@state,"JOHTO","CUT",true)==:allowed &&
      !flags.key?("azalea_kurt_thanked"),"Rematch, agradecimento ou Cut não ficou independente")
    outer=warp(scene,gym,1,[9,37],l,[7,4],2,31)
    back=warp(scene,l,2,[7,11],a,[27,29],2,7)
    need(O.position==[a,27,29] && ($player.autosave_steps||0).between?(85,299) &&
      $game_system.save_count==saves && Dir.empty?(SaveData::SAVE_DIR) && R0.stock_audio?,
      "Volta/estado do jogo fora do fixture")
    data=[start,front,inner,stance,[0,0,0,1,0],[1,witness[2],0,0,0,0,1],
          [0,0,1],outer,back,O.position,[$player.autosave_steps]]
    File.binwrite(result,(["JOHTO_AZALEA_BUGSY_RESULT_V1",token]+data.map { |r| r.join(",") }).join(LF)+LF)
  ensure
    @active=false
    @requested=false
    scene.dispose if scene
  end
end
