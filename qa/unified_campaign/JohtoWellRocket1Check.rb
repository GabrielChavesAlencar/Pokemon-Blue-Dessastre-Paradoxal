# True native first win -> second loss/blackout -> second win, same session.
module JohtoWellRocket1Check
  O=JohtoOpeningNativeCheck
  G=JohtoWellGateNativeCheck
  R0=JohtoWellRocket0Check
  TEAMS=[
    [[:RATTATA,9],[:RATTATA,9]],
    [[:RATTATA,7],[:ZUBAT,9],[:ZUBAT,9]]
  ].freeze
  TYPE=:BLUE_JOHTO_ROCKET_GRUNT
  SOURCE_FILES=%w[registry regions pilot azalea].freeze
  PHASE="Data/blue-johto-azalea-phase.txt".freeze

  def self.need(ok,msg); O.require!(ok,"Poço Rocket 1 QA: #{msg}"); end
  def self.active?; @active==true; end
  def self.version; @version; end
  def self.move; @move; end
  def self.results; @results; end
  def self.entries; @entries; end
  def self.kurt; @kurt; end
  def self.battles; @battles; end

  module StoryWitness
    def kurt
      answer=super
      JohtoWellRocket1Check.kurt << answer
      answer
    end
    def well_entrance
      answer=super
      JohtoWellRocket1Check.entries << answer
      answer
    end
    def rocket_grunt(index)
      answer=super
      JohtoWellRocket1Check.results << [index,answer]
      answer
    end
    def pbMessage(text,*args)
      return if JohtoWellRocket1Check.active?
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
      @qa_version=JohtoWellRocket1Check.version
      @qa_choices=0
      JohtoWellRocket1Check.need(Array(battle.opponent).length==1 && trainer &&
        trainer.trainer_type==TYPE && trainer.name=="Rocket" && trainer.version==@qa_version &&
        @qa_foes.map { |p| [p.species,p.level] }==TEAMS.fetch(@qa_version) &&
        @qa_foes.all? { |p| p.hp>0 } && @qa_party.length==1 &&
        @qa_party.first.moves.any? { |m| m.id==JohtoWellRocket1Check.move } &&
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
      move=battler.moves.index { |m| m && m.id==JohtoWellRocket1Check.move }
      JohtoWellRocket1Check.need(move && @qa_choices<24 && (yield move),"Motor recusou golpe")
      @qa_choices+=1
    end
    def pbEndBattle(result)
      JohtoWellRocket1Check.battles << [@qa_version,result,@battle.decision,@qa_choices,
                                      @qa_party.first.hp,*@qa_foes.map(&:hp)]
      super
    end
  end
  module SceneSelector
    def create_battle_scene
      scene=super
      return scene unless JohtoWellRocket1Check.active?
      JohtoWellRocket1Check.need(JohtoWellRocket1Check.version.is_a?(Integer) && JohtoWellRocket1Check.move &&
        scene.is_a?(Battle::Scene) && scene.respond_to?(:pbUpdateSubstituteSprite,true) &&
        scene.respond_to?(:pbForceEndSpeech,true) && R0.stock_audio?,
        "Cena original/DBK/áudio de Decades ausente ou combate não esperado")
      scene.extend(Commands)
      scene
    end
  end

  def self.fight(scene,ev,n,at,finish,facing,species,level,move)
    @version,@move=n,move
    $player.party.replace(R0.party_for(species,level,move))
    R0.interact(scene,ev,n,at,finish,facing)
    row=@battles.last
    need(row && row[0]==n && (1..24).cover?(row[3]),"Cena nativa não confirmou a tentativa")
    row
  ensure
    @version=nil
    @move=nil
  end

  def self.leave_from_grunt1(scene,a,c,b)
    G.cross_native(scene,b,1,[34,31],c,[15,17],2,12)
    G.cross_native(scene,c,2,[23,13],a,[49,21],2,14)
  end

  def self.run(cfg,result)
    rows=File.binread(cfg,400).split("\n",-1)
    need(rows.length==4 && rows[0]=="JOHTO_WELL_ROCKET1_CONFIG_V1" &&
         rows[1].match?(/\A[a-f0-9]{24}\z/) && rows[3]=="","Wire regional inválido")
    ids=O.integers(rows[2],4)
    _,a,c,b=ids
    home=[a,24,20]
    need(ids.uniq.length==4 && ids.all? { |n| (800...1000).cover?(n) } &&
      [$data_system.start_map_id,$data_system.start_x,$data_system.start_y]==home &&
      !defined?(BlueJohtoAzalea) && !defined?(BlueJohtoPilot) && !defined?(BlueRegions),
      "Configuração fora da base regional efêmera")
    SOURCE_FILES.each { |n| load "Data/blue-johto-well-#{n}.rb" }
    R0.keep_stock_battle_audio
    BlueJohtoAzalea.singleton_class.prepend(StoryWitness)
    BattleCreationHelperMethods.singleton_class.prepend(SceneSelector)
    @results=[]; @entries=[]; @kurt=[]; @battles=[]; @version=nil; @move=nil; @active=true
    O.start_new
    need(O.position==home && $PokemonGlobal.blue_regions.nil? && Dir.empty?(SaveData::SAVE_DIR) &&
      $player.party.empty? && !$DEBUG && !Input.press?(Input::CTRL) && BlueJohtoAzalea.trainers_ready?,
      "Novo jogo efêmero, PBS ou proteção de save inválida")
    native_badges=$player.badges.dup
    initial_blackouts=$stats.blacked_out_count
    saves=$game_system.save_count
    state=BlueRegions.new_state("JOHTO")
    $PokemonGlobal.blue_regions=state
    flags=BlueJohtoPilot.progress
    need(flags.empty? && BlueRegions.award(state,"JOHTO","ZEPHYR"),"Somente a Zephyr anterior é sintética")
    scene=Scene_Map.new
    $scene=scene
    scene.createSpritesets
    Graphics.transition(0)
    G.actor_run(scene,a)
    need(@kurt==[true] && flags=={"azalea_kurt_met"=>true},"Kurt real não iniciou a missão")
    pbSetPokemonCenter
    need([$PokemonGlobal.pokecenterMapId,$PokemonGlobal.pokecenterX,$PokemonGlobal.pokecenterY]==home,
      "Checkpoint de blackout não é a fachada sintética")
    first,second=[b,34,28],[b,34,19]
    R0.enter(scene,a,c,b,29)
    File.binwrite(PHASE,"ROCKET1_ORDER_BLOCK")
    need(O.dry_walk(second)==11,"Percurso para Rocket 1 mudou")
    R0.interact(scene,$game_map.events.fetch(3),1,second,second,8)
    need(@results==[[1,false]] && @battles.empty? && !flags.key?("slowpoke_grunts"),
      "Rocket 1 ignorou precedência do Rocket 0")
    order=[*O.position,@battles.length,0]

    File.binwrite(PHASE,"ROCKET1_REAL_FIRST_WIN")
    need(O.dry_walk(first)==9,"Percurso do primeiro Rocket republicado")
    w0=fight(scene,$game_map.events.fetch(2),0,first,first,6,:MAGNEZONE,50,:THUNDERBOLT)
    need(@battles.length==1 && w0[0,3]==[0,1,1] && w0[4]>0 && w0[5,2]==[0,0] &&
      @results==[[1,false],[0,true]] && flags["slowpoke_grunts"]==[0],
      "Primeira vitória deve ser real, não semeada")
    first_win=[*O.position,w0[0],w0[2],w0[3],flags["slowpoke_grunts"].length,*w0[5,2]]

    File.binwrite(PHASE,"ROCKET1_REAL_SECOND_LOSS")
    need(O.dry_walk(second)==9 && !flags.key?("slowpoke_well_cleared"),"Aproximação da segunda luta divergiu")
    l1=fight(scene,$game_map.events.fetch(3),1,second,home,8,:MAGIKARP,1,:SPLASH)
    need(@battles.length==2 && l1[0,3]==[1,2,2] && l1[4]==0 && l1[5,3].all? { |hp| hp>0 } &&
      @results==[[1,false],[0,true],[1,false]] && flags["slowpoke_grunts"]==[0] &&
      $stats.blacked_out_count==initial_blackouts+1 && $player.party.first.hp>0 &&
      $PokemonGlobal.blue_regions.equal?(state),"Derrota nativa não preservou a vitória de Rocket 0")
    second_loss=[*O.position,l1[0],l1[2],l1[3],flags["slowpoke_grunts"].length,
                 $stats.blacked_out_count-initial_blackouts,l1[5,3].count { |hp| hp>0 }]

    File.binwrite(PHASE,"ROCKET1_BLACKOUT_REENTRY")
    R0.enter(scene,a,c,b,29)
    need(O.dry_walk(first)==2 && flags["slowpoke_grunts"]==[0],"Reentrada perdeu a vitória anterior")
    R0.interact(scene,$game_map.events.fetch(2),0,first,first,6)
    need(@battles.length==2 && @results.last==[0,false],"Rocket 0 repetiu a batalha")
    kept=[*O.position,flags["slowpoke_grunts"].length,@battles.length,0]

    File.binwrite(PHASE,"ROCKET1_REAL_SECOND_WIN")
    need(O.dry_walk(second)==9,"Percurso final Rocket 1 divergiu")
    w1=fight(scene,$game_map.events.fetch(3),1,second,second,8,:MAGNEZONE,50,:THUNDERBOLT)
    need(@battles.length==3 && w1[0,3]==[1,1,1] && w1[4]>0 && w1[5,3]==[0,0,0] &&
      @results==[[1,false],[0,true],[1,false],[0,false],[1,true]] &&
      flags["slowpoke_grunts"]==[0,1] && !flags.key?("slowpoke_well_cleared"),
      "Segunda vitória deve vir do motor e não concluir a missão")
    second_win=[*O.position,w1[0],w1[2],w1[3],flags["slowpoke_grunts"].length,*w1[5,3]]

    File.binwrite(PHASE,"ROCKET1_BOTH_WINS_REENTRY")
    leave_from_grunt1(scene,a,c,b)
    R0.enter(scene,a,c,b,1)
    need(O.dry_walk(second)==11 && flags["slowpoke_grunts"]==[0,1],"Reentrada perdeu vitória")
    R0.interact(scene,$game_map.events.fetch(3),1,second,second,8)
    need(@battles.length==3 && @results==[[1,false],[0,true],[1,false],[0,false],[1,true],[1,false]] &&
      @entries==[true,false,false] && flags=={"azalea_kurt_met"=>true,"azalea_well_entered"=>true,
                                             "slowpoke_grunts"=>[0,1]} &&
      $PokemonGlobal.blue_regions.equal?(state),"Vitória repetiu ou a missão foi alterada")
    both=[*O.position,flags["slowpoke_grunts"].length,@battles.length,0]
    leave_from_grunt1(scene,a,c,b)
    need(O.position==[a,49,21] && ($player.autosave_steps||0).between?(150,299) &&
      $game_system.save_count==saves && Dir.empty?(SaveData::SAVE_DIR) &&
      $stats.blacked_out_count==initial_blackouts+1 && $player.badges==native_badges &&
      BlueRegions.local_achievements(state,"JOHTO")==["ZEPHYR"] && R0.stock_audio?,
      "Rota, saves, áudio ou registro de insígnias mudou")
    data=[home,order,first_win,second_loss,kept,second_win,both,O.position,[$player.autosave_steps]]
    File.binwrite(result,(["JOHTO_WELL_ROCKET1_RESULT_V1",rows[1]]+
                          data.map { |v| v.join(",") }).join("\n")+"\n")
  ensure
    @active=false
    scene.dispose if scene
  end
end
