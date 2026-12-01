# First Rocket only: real battle loss/blackout/win; no forced battle decision.
module JohtoWellRocket0Check
  O=JohtoOpeningNativeCheck
  G=JohtoWellGateNativeCheck
  EXPECTED_TEAM=[[:RATTATA,9],[:RATTATA,9]].freeze
  TYPE=:BLUE_JOHTO_ROCKET_GRUNT
  SOURCE_FILES=%w[registry regions pilot azalea].freeze
  PHASE="Data/blue-johto-azalea-phase.txt".freeze

  def self.need(yes,msg); O.require!(yes,"Poço Rocket QA: #{msg}"); end
  def self.active?; @active==true; end
  def self.move; @move; end
  def self.results; @results; end
  def self.entries; @entries; end
  def self.kurt; @kurt; end
  def self.battles; @battles; end

  module StoryWitness
    def kurt
      answer=super
      JohtoWellRocket0Check.kurt << answer
      answer
    end
    def well_entrance
      answer=super
      JohtoWellRocket0Check.entries << answer
      answer
    end
    def rocket_grunt(index)
      answer=super
      JohtoWellRocket0Check.results << [index,answer]
      answer
    end
    def pbMessage(text,*args)
      return if JohtoWellRocket0Check.active?
      super
    end
  end

  # Only button/UI adaptation. KOs, opponent, damage, choices, drops and the
  # engine decision still come from the native graphical Battle::Scene path.
  module Commands
    def pbStartBattle(battle)
      super
      trainer=Array(battle.opponent).first
      @qa_foes=battle.pbParty(1).compact
      @qa_party=battle.pbParty(0).compact
      @qa_choices=0
      JohtoWellRocket0Check.need(Array(battle.opponent).length==1 && trainer &&
        trainer.trainer_type==TYPE && trainer.name=="Rocket" && trainer.version==0 &&
        @qa_foes.map { |p| [p.species,p.level] }==EXPECTED_TEAM && @qa_foes.all? { |p| p.hp>0 } &&
        @qa_party.length==1 && @qa_party.first.moves.any? { |m| m.id==JohtoWellRocket0Check.move } &&
        battle.decision==0,"O motor não começou contra o Rocket 0 e time HGSS exato")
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
    def pbFightMenu(idx,*_mechanics)
      b=@battle.battlers[idx]
      move=b.moves.index { |m| m && m.id==JohtoWellRocket0Check.move }
      JohtoWellRocket0Check.need(move && @qa_choices<24 && (yield move),
                                "O motor recusou o único golpe escolhido")
      @qa_choices+=1
    end
    def pbEndBattle(result)
      JohtoWellRocket0Check.battles << [result,@battle.decision,@qa_choices,@qa_party.first.hp,
                                      *@qa_foes.map(&:hp)]
      super
    end
  end
  module SceneSelector
    def create_battle_scene
      scene=super
      return scene unless JohtoWellRocket0Check.active?
      JohtoWellRocket0Check.need(JohtoWellRocket0Check.move &&
        scene.is_a?(Battle::Scene) && scene.respond_to?(:pbUpdateSubstituteSprite,true) &&
        scene.respond_to?(:pbForceEndSpeech,true),
        "A cena gráfica/DBK original indisponível ou ocorreu batalha incompatível")
      JohtoWellRocket0Check.need(JohtoWellRocket0Check.stock_audio?,"Resolvedor original da música mudou")
      scene.extend(Commands)
      scene
    end
  end

  def self.keep_stock_battle_audio
    # The pinned pilot normally installs regional battle music on entering
    # a map. That presentation extension assumes a separate BlueMusic
    # plugin, which is deliberately absent from this regional Decades QA.
    # Test maps (800..999) also lie outside its authored music range.
    need(!defined?(BlueMusic) && !Object.ancestors.include?(BlueJohtoPilot::BattleMusic),
         "A base regional já tem a apresentação Blue; não a suprima")
    callback=EventHandlers.remove(:on_enter_map,:blue_johto_battle_music)
    need(callback.is_a?(Proc) && File.basename(callback.source_location[0])=="blue-johto-well-pilot.rb",
         "Callback opcional de música não corresponde ao piloto fixado")
    @stock_bgm=Object.instance_method(:pbGetTrainerBattleBGM)
  end

  def self.stock_audio?
    @stock_bgm && Object.instance_method(:pbGetTrainerBattleBGM)==@stock_bgm &&
      !Object.ancestors.include?(BlueJohtoPilot::BattleMusic)
  end

  def self.interact(scene,ev,index,start,finish,face)
    expected="BlueJohtoAzalea.rocket_grunt(#{index})"
    need(O.position==start && ev.trigger==0 && ev.character_name=="trainer_TEAMROCKET_M" &&
      ev.list.map(&:code)==[355,0] && ev.list.first.parameters==[expected] &&
      !ev.starting && !pbMapInterpreter.running?,"Evento Rocket diferente do original esperado")
    $game_player.turn_generic(face)
    need($game_player.check_event_trigger_there([0]) && ev.starting,"Botão de ação não iniciou Rocket")
    deadline=System.uptime+110
    loop do
      Graphics.update
      Input.update
      scene.update
      break if !ev.starting && !pbMapInterpreter.running?
      need(System.uptime<deadline,"O evento Rocket não retornou")
    end
    need(O.position==finish && !$game_temp.player_transferring,"Resultado fora da posição esperada")
  end

  def self.enter(scene,a,c,b,steps)
    G.cross_native(scene,a,1,[49,20],c,[23,14],2,steps,guarded:true)
    G.cross_native(scene,c,1,[15,16],b,[34,30],8,14)
    need($game_map.events.keys.sort==[1,2,3],"Atores do B1F diferem da proposta")
  end
  def self.leave(scene,a,c,b)
    G.cross_native(scene,b,1,[34,31],c,[15,17],2,3)
    G.cross_native(scene,c,2,[23,13],a,[49,21],2,14)
  end

  def self.party_for(species,level,move)
    p=Pokemon.new(species,level)
    p.moves.clear
    p.learn_move(move)
    need(p.moves.map(&:id)==[move] && p.hp>0,"Fixture de equipe não é uma escolha nativa")
    [p]
  end

  def self.run(cfg,result)
    rows=File.binread(cfg,400).split("\n",-1)
    ids=O.integers(rows[2],4)
    _,a,c,b=ids
    home=[a,24,20]
    need(rows.length==4 && rows[0]=="JOHTO_WELL_ROCKET0_CONFIG_V1" &&
      rows[1].match?(/\A[a-f0-9]{24}\z/) && rows[3]=="" &&
      ids.uniq.length==4 && ids.all? { |n| (800...1000).cover?(n) } &&
      [$data_system.start_map_id,$data_system.start_x,$data_system.start_y]==home &&
      !defined?(BlueJohtoAzalea) && !defined?(BlueJohtoPilot) && !defined?(BlueRegions),
      "Configuração ou fontes fora do jogo efêmero")
    SOURCE_FILES.each { |name| load "Data/blue-johto-well-#{name}.rb" }
    keep_stock_battle_audio
    BlueJohtoAzalea.singleton_class.prepend(StoryWitness)
    BattleCreationHelperMethods.singleton_class.prepend(SceneSelector)
    @battles=[]; @results=[]; @entries=[]; @kurt=[]; @move=nil; @active=true
    O.start_new
    need(O.position==home && $PokemonGlobal.blue_regions.nil? && Dir.empty?(SaveData::SAVE_DIR) &&
      $player.party.empty? && !$DEBUG && !Input.press?(Input::CTRL) && BlueJohtoAzalea.trainers_ready?,
      "Novo jogo não está vazio ou o PBS real não está pronto")
    native_badges=$player.badges.dup
    initial_blackouts=$stats.blacked_out_count
    saves=$game_system.save_count
    state=BlueRegions.new_state("JOHTO")
    $PokemonGlobal.blue_regions=state
    flags=BlueJohtoPilot.progress
    need(flags.empty? && BlueRegions.award(state,"JOHTO","ZEPHYR"),"Pré-condição sintética inválida")
    scene=Scene_Map.new
    $scene=scene
    scene.createSpritesets
    Graphics.transition(0)
    G.actor_run(scene,a)
    need(@kurt==[true] && flags=={"azalea_kurt_met"=>true},"Conversa original não iniciou missão")
    # This uses the stock save-less Pokémon Center checkpoint API in the
    # sandbox: location is our QA spawn, not claimed as a real center map.
    pbSetPokemonCenter
    need([$PokemonGlobal.pokecenterMapId,$PokemonGlobal.pokecenterX,$PokemonGlobal.pokecenterY]==home,
      "O checkpoint de recuperação não é o sintético declarado")

    enter(scene,a,c,b,29)
    first,second=[b,34,28],[b,34,19]
    @move=:SPLASH
    $player.party.replace(party_for(:MAGIKARP,1,@move))
    File.binwrite(PHASE,"ROCKET_ORDER_BLOCK")
    need(O.dry_walk(second)==11,"Percurso do segundo Rocket mudou")
    interact(scene,$game_map.events.fetch(3),1,second,second,8)
    need(@results==[[1,false]] && @battles.empty? && !flags.key?("slowpoke_grunts"),
      "Segundo Rocket permitiu batalha sem primeira vitória")
    order=[*O.position,@battles.length,0]

    File.binwrite(PHASE,"ROCKET_NATIVE_LOSS")
    need(O.dry_walk(first)==9,"Ordem antes do primeiro Rocket mudou")
    interact(scene,$game_map.events.fetch(2),0,first,home,6)
    losing=@battles.fetch(0)
    need(@battles.length==1 && losing[0,2]==[2,2] && (1..24).cover?(losing[2]) &&
      losing[3]==0 && losing[4,2].all? { |hp| hp>0 } &&
      @results==[[1,false],[0,false]] && !flags.key?("slowpoke_grunts") &&
      @entries==[true] && $stats.blacked_out_count==initial_blackouts+1 && $player.party.first.hp>0 &&
      $PokemonGlobal.blue_regions.equal?(state),"Derrota/blackout real não preservou missão vazia")
    loss=[*O.position,losing[1],losing[2],0,$stats.blacked_out_count-initial_blackouts]

    File.binwrite(PHASE,"ROCKET_NATIVE_RETRY")
    @move=:THUNDERBOLT
    $player.party.replace(party_for(:MAGNEZONE,50,@move))
    enter(scene,a,c,b,29)
    need(O.dry_walk(first)==2,"Caminho de retorno ao Rocket mudou")
    interact(scene,$game_map.events.fetch(2),0,first,first,6)
    winning=@battles.fetch(1)
    need(@battles.length==2 && winning[0,2]==[1,1] && (1..24).cover?(winning[2]) &&
      winning[3]>0 && winning[4,2]==[0,0] && @results==[[1,false],[0,false],[0,true]] &&
      flags["slowpoke_grunts"]==[0] && !flags.key?("slowpoke_well_cleared"),
      "Vitória não veio do motor ou progresso do primeiro Grunt divergiu")
    win=[*O.position,winning[1],winning[2],1,*winning[4,2]]

    File.binwrite(PHASE,"ROCKET_REENTRY_CHECK")
    leave(scene,a,c,b)
    enter(scene,a,c,b,1)
    need(O.dry_walk(first)==2 && flags["slowpoke_grunts"]==[0],"Reentrada não reteve vitória real")
    interact(scene,$game_map.events.fetch(2),0,first,first,6)
    need(@battles.length==2 && @results==[[1,false],[0,false],[0,true],[0,false]] &&
      @entries==[true,false,false] && flags=={"azalea_kurt_met"=>true,"azalea_well_entered"=>true,
                                             "slowpoke_grunts"=>[0]} &&
      $PokemonGlobal.blue_regions.equal?(state),"Vitória repetiu ou foi perdida na reentrada")
    again=[*O.position,flags["slowpoke_grunts"].length,@battles.length,0]
    leave(scene,a,c,b)
    need(O.position==[a,49,21] && ($player.autosave_steps||0).between?(80,299) &&
      $game_system.save_count==saves && Dir.empty?(SaveData::SAVE_DIR) &&
      $stats.blacked_out_count==initial_blackouts+1 && $player.badges==native_badges &&
      BlueRegions.local_achievements(state,"JOHTO")==["ZEPHYR"] && stock_audio?,
      "Rota, autosave, mundo, blackout ou badges fugiram do sandbox")
    data=[home,order,loss,win,again,O.position,[$player.autosave_steps]]
    File.binwrite(result,(["JOHTO_WELL_ROCKET0_RESULT_V1",rows[1]]+
                          data.map { |v| v.join(",") }).join("\n")+"\n")
  ensure
    @active=false
    scene.dispose if scene
  end
end
