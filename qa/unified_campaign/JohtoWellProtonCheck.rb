# True native two actual grunts -> native Proton clear, same session.
module JohtoWellProtonCheck
  O=JohtoOpeningNativeCheck
  G=JohtoWellGateNativeCheck
  R0=JohtoWellRocket0Check
  TEAMS=[
    [[:RATTATA,9],[:RATTATA,9]],
    [[:RATTATA,7],[:ZUBAT,9],[:ZUBAT,9]],
    [[:ZUBAT,8],[:KOFFING,12]]
  ].freeze
  TYPE=:BLUE_JOHTO_ROCKET_GRUNT
  PROTON=:BLUE_JOHTO_ROCKET_PROTON
  SOURCE_FILES=%w[registry regions pilot azalea].freeze
  PHASE="Data/blue-johto-azalea-phase.txt".freeze

  def self.need(ok,msg); O.require!(ok,"Poço Proton QA: #{msg}"); end
  def self.active?; @active==true; end
  def self.version; @version; end
  def self.move; @move; end
  def self.results; @results; end
  def self.entries; @entries; end
  def self.kurt; @kurt; end
  def self.battles; @battles; end
  def self.executive; @executive; end

  module StoryWitness
    def kurt
      answer=super
      JohtoWellProtonCheck.kurt << answer
      answer
    end
    def well_entrance
      answer=super
      JohtoWellProtonCheck.entries << answer
      answer
    end
    def rocket_grunt(index)
      answer=super
      JohtoWellProtonCheck.results << [index,answer]
      answer
    end
    def rocket_executive
      answer=super
      JohtoWellProtonCheck.executive << answer
      answer
    end
    def pbMessage(text,*args)
      return if JohtoWellProtonCheck.active?
      super
    end
  end

  # Real Battle::Scene including DBK. Only scoped choices and pause input.
  module Commands
    def pbStartBattle(battle)
      super
      trainer=Array(battle.opponent).first
      @qa_foes=battle.pbParty(1).compact
      @qa_party=battle.pbParty(0).compact
      @qa_version=JohtoWellProtonCheck.version
      @qa_choices=0
      expected=@qa_version==2 ? [PROTON,"Proton",0] : [TYPE,"Rocket",@qa_version]
      JohtoWellProtonCheck.need(Array(battle.opponent).length==1 && trainer &&
        [trainer.trainer_type,trainer.name,trainer.version]==expected &&
        @qa_foes.map { |p| [p.species,p.level] }==TEAMS.fetch(@qa_version) &&
        @qa_foes.all? { |p| p.hp>0 } && @qa_party.length==1 &&
        @qa_party.first.moves.any? { |m| m.id==JohtoWellProtonCheck.move } &&
        battle.decision==0, "O time vivo ou a versão original do Rocket divergiu")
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
      move=battler.moves.index { |m| m && m.id==JohtoWellProtonCheck.move }
      JohtoWellProtonCheck.need(move && @qa_choices<24 && (yield move),"Motor recusou golpe")
      @qa_choices+=1
    end
    def pbEndBattle(result)
      JohtoWellProtonCheck.battles << [@qa_version,result,@battle.decision,@qa_choices,
                                      @qa_party.first.hp,*@qa_foes.map(&:hp)]
      super
    end
  end
  module SceneSelector
    def create_battle_scene
      scene=super
      return scene unless JohtoWellProtonCheck.active?
      JohtoWellProtonCheck.need(JohtoWellProtonCheck.version.is_a?(Integer) && JohtoWellProtonCheck.move &&
        scene.is_a?(Battle::Scene) && scene.respond_to?(:pbUpdateSubstituteSprite,true) &&
        scene.respond_to?(:pbForceEndSpeech,true) && R0.stock_audio?,
        "Cena original/DBK/áudio de Decades ausente ou combate não esperado")
      scene.extend(Commands)
      scene
    end
  end

  def self.enter(scene,a,c,b,steps)
    G.cross_native(scene,a,1,[49,20],c,[23,14],2,steps,guarded:true)
    G.cross_native(scene,c,1,[15,16],b,[34,30],8,14)
    need($game_map.events.keys.sort==[1,2,3,4],"O B1F não tem os três atores do ensaio")
  end

  def self.leave(scene,a,c,b)
    G.cross_native(scene,b,1,[34,31],c,[15,17],2,27)
    G.cross_native(scene,c,2,[23,13],a,[49,21],2,14)
  end

  def self.press_proton(scene, at)
    ev=$game_map.events.fetch(4)
    need(O.position==at && [ev.x,ev.y]==[27,10] && ev.trigger==0 &&
      ev.character_name=="NPC_HGSS_Proton" && ev.list.map(&:code)==[355,0] &&
      ev.list.first.parameters==["BlueJohtoAzalea.rocket_executive"] &&
      !ev.starting && !pbMapInterpreter.running?,"Proton não corresponde ao ator vinculado")
    $game_player.turn_generic(8)
    need($game_player.check_event_trigger_there([0]) && ev.starting,
      "O botão de ação não iniciou Proton")
    deadline=System.uptime+110
    loop do
      Graphics.update
      Input.update
      scene.update
      break if !ev.starting && !pbMapInterpreter.running?
      need(System.uptime<deadline,"O evento de Proton não retornou")
    end
    need(O.position==at && !$game_temp.player_transferring,"Proton mudou a posição do jogador")
  end

  def self.fight(n)
    @version,@move=n,:THUNDERBOLT
    $player.party.replace(R0.party_for(:MAGNEZONE,50,@move))
    original=@battles.length
    yield
    row=@battles.last
    need(@battles.length==original+1 && row && row[0,3]==[n,1,1] &&
      (1..24).cover?(row[3]) && row[4]>0 && row[5..].length==TEAMS.fetch(n).length &&
      row[5..].all? { |hp| hp==0 },"A vitória nativa ou os KOs não foram observados")
    row
  ensure
    @version=nil
    @move=nil
  end

  WIRE_LIMIT=400
  WIRE_LF=10.chr.freeze
  CONFIG_MAGIC="JOHTO_WELL_PROTON_CONFIG_V1".freeze

  def self.decode_config(raw)
    need(raw.bytesize<=WIRE_LIMIT,"Wire regional: tamanho")
    rows=raw.split(WIRE_LF,-1)
    need(rows.length==4 && rows[3]=="","Wire regional: quatro linhas LF")
    need(rows[0]==CONFIG_MAGIC,"Wire regional: assinatura")
    token=rows[1]
    need(token.bytesize==24 && token.each_byte.all? { |c| (48..57).cover?(c) || (97..102).cover?(c) },
         "Wire regional: token ASCII hexadecimal minúsculo")
    ids=O.integers(rows[2],4)
    need(ids.uniq.length==4 && ids.all? { |n| (800...1000).cover?(n) },
         "Wire regional: quatro IDs efêmeros distintos")
    [token,ids]
  end

  def self.run(cfg,result)
    token,ids=decode_config(File.binread(cfg,WIRE_LIMIT+1))
    _,a,c,b=ids
    home=[a,24,20]
    need([$data_system.start_map_id,$data_system.start_x,$data_system.start_y]==home &&
      !defined?(BlueJohtoAzalea) && !defined?(BlueJohtoPilot) && !defined?(BlueRegions),
      "Configuração fora do ensaio regional")
    SOURCE_FILES.each { |n| load "Data/blue-johto-well-#{n}.rb" }
    R0.keep_stock_battle_audio
    BlueJohtoAzalea.singleton_class.prepend(StoryWitness)
    BattleCreationHelperMethods.singleton_class.prepend(SceneSelector)
    @results=[]; @entries=[]; @kurt=[]; @battles=[]; @executive=[]; @version=nil; @move=nil; @active=true
    O.start_new
    need(O.position==home && $PokemonGlobal.blue_regions.nil? && Dir.empty?(SaveData::SAVE_DIR) &&
      $player.party.empty? && !$DEBUG && !Input.press?(Input::CTRL) && BlueJohtoAzalea.trainers_ready?,
      "Novo jogo efêmero/PBS inválido")
    base_badges=$player.badges.dup
    initial_blackouts=$stats.blacked_out_count
    saves=$game_system.save_count
    state=BlueRegions.new_state("JOHTO")
    $PokemonGlobal.blue_regions=state
    flags=BlueJohtoPilot.progress
    need(flags.empty? && BlueRegions.award(state,"JOHTO","ZEPHYR"),"Só Zephyr anterior é semeada")
    scene=Scene_Map.new
    $scene=scene
    scene.createSpritesets
    Graphics.transition(0)
    G.actor_run(scene,a)
    need(@kurt==[true] && flags=={"azalea_kurt_met"=>true},"Kurt real não iniciou a missão")
    first,second,proton=[b,34,28],[b,34,19],[b,27,11]
    enter(scene,a,c,b,29)
    File.binwrite(PHASE,"PROTON_BLOCKS_WITH_NO_GRUNT_WINS")
    need(O.dry_walk(proton)==26,"A rota seca ao norte divergiu")
    press_proton(scene,proton)
    need(@executive==[false] && @battles.empty? && !flags.key?("slowpoke_grunts") &&
      !flags.key?("slowpoke_well_cleared"),"Proton permitiu pular os dois Grunts")
    zero=[*O.position,0,0,0]

    File.binwrite(PHASE,"PROTON_REAL_GRUNT0_WIN")
    need(O.dry_walk(first)==24,"Percurso de Proton ao Rocket 0 divergiu")
    w0=fight(0) { R0.interact(scene,$game_map.events.fetch(2),0,first,first,6) }
    need(@results==[[0,true]] && flags["slowpoke_grunts"]==[0] && !flags.key?("slowpoke_well_cleared"),
      "A primeira vitória não foi registrada exclusivamente pelo roteiro real")
    first_win=[*O.position,0,w0[2],w0[3],1,*w0[5..]]
    File.binwrite(PHASE,"PROTON_BLOCKS_WITH_ONE_GRUNT_WIN")
    need(O.dry_walk(proton)==24,"Percurso do Rocket 0 a Proton divergiu")
    press_proton(scene,proton)
    need(@executive==[false,false] && @battles.length==1 &&
      flags["slowpoke_grunts"]==[0] && !flags.key?("slowpoke_well_cleared"),
      "Proton permitiu pular o segundo Grunt")
    one=[*O.position,1,1,0]

    File.binwrite(PHASE,"PROTON_REAL_GRUNT1_WIN")
    need(O.dry_walk(second)==15,"Percurso de Proton ao Rocket 1 divergiu")
    w1=fight(1) { R0.interact(scene,$game_map.events.fetch(3),1,second,second,8) }
    need(@results==[[0,true],[1,true]] && flags["slowpoke_grunts"]==[0,1] &&
      !flags.key?("slowpoke_well_cleared"),"Dois Grunts não devem marcar missão concluída")
    second_win=[*O.position,1,w1[2],w1[3],2,*w1[5..]]
    File.binwrite(PHASE,"PROTON_NATIVE_EXECUTIVE_WIN")
    need(O.dry_walk(proton)==15 && !flags.key?("slowpoke_well_cleared"),
      "Proton já consta como derrotado antes de iniciar")
    w2=fight(2) { press_proton(scene,proton) }
    need(@executive==[false,false,true] && @battles.length==3 &&
      flags["slowpoke_grunts"]==[0,1] && flags["slowpoke_well_cleared"]==true &&
      !flags.key?("azalea_kurt_thanked"),"A missão não foi concluída somente na vitória contra Proton")
    won=[*O.position,2,w2[2],w2[3],2,*w2[5..],1]

    File.binwrite(PHASE,"PROTON_CLEAR_REENTRY")
    leave(scene,a,c,b)
    enter(scene,a,c,b,1)
    need(O.dry_walk(proton)==26 && flags["slowpoke_well_cleared"]==true,"Reentrada perdeu a missão")
    press_proton(scene,proton)
    need(@executive==[false,false,true,false] && @battles.length==3 &&
      @entries==[true,false] && @results==[[0,true],[1,true]] &&
      flags=={"azalea_kurt_met"=>true,"azalea_well_entered"=>true,"slowpoke_grunts"=>[0,1],
              "slowpoke_well_cleared"=>true} && $PokemonGlobal.blue_regions.equal?(state),
      "Reentrada repetiu o combate ou alterou outras flags")
    reentry=[*O.position,3,1,0]
    leave(scene,a,c,b)
    need(O.position==[a,49,21] && ($player.autosave_steps||0).between?(240,299) &&
      $game_system.save_count==saves && Dir.empty?(SaveData::SAVE_DIR) &&
      $stats.blacked_out_count==initial_blackouts && $player.badges==base_badges &&
      BlueRegions.local_achievements(state,"JOHTO")==["ZEPHYR"] && R0.stock_audio?,
      "Rota, insígnias, áudio ou saves não permaneceram no escopo QA")
    data=[home,zero,first_win,one,second_win,won,reentry,O.position,[$player.autosave_steps]]
    File.binwrite(result,(["JOHTO_WELL_PROTON_RESULT_V1",token]+
                          data.map { |v| v.join(",") }).join(WIRE_LF)+WIRE_LF)
  ensure
    @active=false
    scene.dispose if scene
  end
end
