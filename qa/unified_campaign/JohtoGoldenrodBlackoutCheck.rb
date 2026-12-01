# Actual stock double wild battle loses outside the Center and returns inside.
load "Data/blue-johto-goldenrod-center.rb"

module JohtoGoldenrodBlackoutCheck
  O=JohtoOpeningNativeCheck
  C=JohtoGoldenrodCenterCheck
  LF=10.chr.freeze
  PHASE="Data/blue-johto-azalea-phase.txt".freeze
  OBSERVER=:johto_goldenrod_blackout_qa_observer

  def self.need(ok,msg); O.require!(ok,"Goldenrod blackout QA: #{msg}"); end
  def self.active?; @active==true; end
  def self.battles; @battles; end
  def self.money; @money; end
  def self.money_stat; @money_stat; end
  def self.phase(label); File.binwrite(PHASE,label); end

  def self.decode_config(raw)
    lines=raw.split(LF,-1)
    need(raw.bytesize<=240 && lines.length==4 && lines[0]=="JOHTO_GOLDENROD_BLACKOUT_CONFIG_V1" &&
         lines[3]=="" && lines[1].bytesize==24 && lines[1].delete("0123456789abcdef").empty?,
         "Wire regional inválido")
    ids=O.integers(lines[2],3)
    need(ids.uniq.length==3 && ids.all? { |n| (800...1000).cover?(n) },"IDs fora do fixture regional")
    [lines[1],ids]
  end

  # Scopes only UI choices. No battle result, damage, healing, opponent
  # decisions or map transition is implemented by the QA.
  module Commands
    def pbStartBattle(battle)
      q=JohtoGoldenrodBlackoutCheck
      q.phase("GOLDENROD_BLACKOUT_SCENE_START")
      super(battle)
      q.phase("GOLDENROD_BLACKOUT_NATIVE_SENDOUT")
      @qa_party=battle.pbParty(0).compact
      @qa_foes=battle.pbParty(1).compact
      @qa_choices=0
      @qa_target_count=0
      @qa_pending_target=nil
      need=@qa_party.map { |p| [p.species,p.level,p.moves.map(&:id)] }==Array.new(2,[:MAGIKARP,1,[:SPLASH]])
      foes=@qa_foes.map { |p| [p.species,p.level,p.moves.map(&:id)] }==Array.new(2,[:RATICATE,60,[:TACKLE]])
      JohtoGoldenrodBlackoutCheck.need(need && foes && battle.wildBattle? && battle.decision==0 &&
        @qa_party.all? { |p| p.hp==p.totalhp } && @qa_foes.all? { |p| p.hp==p.totalhp },
        "Batalha começou fora da amostra saudável aprovada")
    end
    def pbCommandMenu(*)
      JohtoGoldenrodBlackoutCheck.phase("GOLDENROD_BLACKOUT_FIGHT_COMMAND")
      0
    end
    def pbDisplayConfirmMessage(*)
      q=JohtoGoldenrodBlackoutCheck
      q.phase("GOLDENROD_BLACKOUT_UNKNOWN_CONFIRM")
      q.need(false,"A batalha de teste pediu uma confirmação sim/não não revisada")
    end
    def pbDisplayPausedMessage(text,&animation)
      JohtoGoldenrodBlackoutCheck.phase("GOLDENROD_BLACKOUT_BATTLE_NARRATION")
      pbDisplayMessage(text,true,&animation)
      JohtoGoldenrodBlackoutCheck.phase("GOLDENROD_BLACKOUT_NATIVE_ROUND")
    end
    def pbFightMenu(i,*)
      q=JohtoGoldenrodBlackoutCheck
      q.phase("GOLDENROD_BLACKOUT_SPLASH_MOVE")
      move=@battle.battlers.fetch(i).moves.index { |m| m && m.id==:SPLASH }
      q.need(move && @qa_choices<12 && @qa_pending_target.nil?,"Botão de luta não escolheu Splash")
      targets=@qa_target_count
      @qa_pending_target=i
      q.need((yield move) && @qa_target_count==targets+1,"Motor não aceitou Splash e seu único alvo")
      @qa_choices+=1
      q.phase("GOLDENROD_BLACKOUT_NATIVE_ROUND")
    ensure
      @qa_pending_target=nil
    end

    # Decades DBK calls its ordinary target selection even for user-only
    # moves in doubles. Accept the native target cursor exactly as it
    # begins; the engine still validates the move and registers the target.
    def pbChooseTarget(idx,target_data,visible_sprites=nil)
      q=JohtoGoldenrodBlackoutCheck
      q.phase("GOLDENROD_BLACKOUT_SPLASH_SELF_TARGET")
      q.need(idx==@qa_pending_target && [0,2].include?(idx) && target_data.id==:User &&
             target_data.num_targets==0 && !visible_sprites &&
             @battle.battlers.fetch(idx).pokemon.species==:MAGIKARP &&
             !@battle.battlers.fetch(idx).fainted?,
             "A caixa da batalha pediu um alvo diferente do próprio Magikarp")
      selected=pbFirstTarget(idx,target_data)
      targets=pbCreateTargetTexts(idx,target_data)
      q.need(selected==idx && targets.each_index.select { |i| !targets[i].nil? }==[idx] &&
             !targets[idx].to_s.empty?,"Cursor stock não oferece apenas o usuário de Splash")
      @qa_target_count+=1
      selected
    end

    def pbEndBattle(result)
      q=JohtoGoldenrodBlackoutCheck
      q.phase("GOLDENROD_BLACKOUT_END_SCENE")
      q.need(@qa_choices==@qa_target_count && @qa_pending_target.nil?,
             "Escolhas e confirmações físicas não corresponderam")
      q.battles << [result,@battle.decision,*@qa_party.map(&:hp),@qa_foes.count(&:able?),
                    @qa_foes.count { |p| p.hp==p.totalhp },@qa_choices,
                    q.money-$player.money,$stats.battle_money_lost-q.money_stat,@qa_target_count]
      super
    end
  end
  module SceneSelector
    def create_battle_scene
      scene=super
      return scene unless JohtoGoldenrodBlackoutCheck.active?
      JohtoGoldenrodBlackoutCheck.need(scene.is_a?(Battle::Scene) &&
         scene.respond_to?(:pbUpdateSubstituteSprite,true) && scene.respond_to?(:pbForceEndSpeech,true),
         "Cena gráfica nativa DBK não carregou")
      JohtoGoldenrodBlackoutCheck.phase("GOLDENROD_BLACKOUT_SCENE_CREATED")
      scene.extend(Commands)
      scene
    end
  end

  def self.combatant(species,level,move)
    pokemon=Pokemon.new(species,level)
    pokemon.moves.clear
    pokemon.learn_move(move)
    need(pokemon.moves.map(&:id)==[move] && pokemon.hp==pokemon.totalhp &&
         pokemon.status==:NONE && pokemon.moves.first.pp==pokemon.moves.first.total_pp,
         "Amostra não inicia saudável com golpe original")
    pokemon
  end

  def self.settle_center_exit(scene,sidewalk)
    a=O.autosave_audit
    player=$game_player
    last=player.instance_variable_get(:@last_update_time)
    distance=$stats.distance_walked
    bumps=$stats.bump_count
    need($scene.equal?(scene) && O.position==sidewalk && !pbIsFaded? && Input.dir4==0 &&
         !player.moving? && !player.jumping? && !$game_temp.player_transferring &&
         !pbMapInterpreter.running? && !a[:action] && a[:steps]==14 && a[:walk]==14 &&
         player.instance_variable_get(:@moved_this_frame)==true &&
         player.instance_variable_get(:@moveto_happened)==true && last.is_a?(Numeric),
         "A soleira nativa não deixou o frame de movimento anterior pendente nesta calçada")
    # Battle intro uses the same stock pbUpdateSceneMap. If the previous
    # door's last frame is >0.25s old, Game_Character#update returns before
    # clearing @moved_this_frame but Game_Player still checks events. Make
    # that precise case reproducible here instead of leaving it to runner
    # scheduling or battle asset loading. Do not write any movement fields.
    deadline=System.uptime+2
    while System.uptime-last<=0.26
      Graphics.update
      need(System.uptime<deadline,"O relógio nativo não avançou")
    end
    O.scene_stage("Goldenrod exact outdoor door arrival frame") do
      a[:action]={kind: :door_frame, tile: sidewalk, hits: 0}
      pbUpdateSceneMap
      need(a[:action][:hits]==1 && a[:steps]==15 && a[:walk]==14 &&
           player.instance_variable_get(:@delta_t)>0.25 &&
           player.instance_variable_get(:@last_update_time)>last &&
           player.instance_variable_get(:@moved_this_frame)==true &&
           O.position==sidewalk && ($player.autosave_steps||0)==15 &&
           [$stats.distance_walked,$stats.bump_count]==[distance,bumps],
           "Frame nativo atrasado não gerou exatamente uma chegada sem caminhada")
    ensure
      a[:action]=nil
    end
    # A normal subsequent frame must clear the stale marker before battle.
    # No additional callback is authorized, here or during the actual battle.
    O.scene_stage("Goldenrod frame after outdoor door arrival") do
      pbUpdateSceneMap
      need(player.instance_variable_get(:@moved_this_frame)==false &&
           player.instance_variable_get(:@delta_t)<=0.25 &&
           O.position==sidewalk && [a[:steps],a[:walk]]==[15,14] &&
           [$stats.distance_walked,$stats.bump_count]==[distance,bumps],
           "O frame seguinte não concluiu a chegada parada de Goldenrod")
    end
    [*sidewalk,1,0,0]
  end

  def self.observe_end(decision,can_lose)
    need(active?,"Callback executado fora da batalha sintética")
    File.binwrite(PHASE,"GOLDENROD_BLACKOUT_END_CALLBACK")
    @callbacks << [decision,can_lose ? 1 : 0,*O.position,$game_player.direction,
                   $stats.blacked_out_count-@blackouts]
  end

  def self.run(cfg,result)
    token,(_,city,room)=decode_config(File.binread(cfg,241))
    start=[city,26,31]
    nurse=[room,8,12]
    expected=[*nurse,8]
    File.binwrite(PHASE,"GOLDENROD_BLACKOUT_REGISTER_CENTER")
    need([$data_system.start_map_id,$data_system.start_x,$data_system.start_y]==start &&
         !defined?(BlueRegions) && !$DEBUG,"Fixture não começa na calçada original")
    O.start_new
    need(O.position==start && Dir.empty?(SaveData::SAVE_DIR) && $player.party.empty? &&
         ($player.autosave_steps||0)==0 && !$game_switches[97] && !$PokemonGlobal.partner,
         "Novo jogo não é isolado ou batalha nativa desativada")
    @blackouts=$stats.blacked_out_count
    wild_lost=$stats.wild_battles_lost
    @money=$player.money
    @money_stat=$stats.battle_money_lost
    need(@money>=8 && $player.badge_count==0 && !$game_switches[Settings::NO_MONEY_LOSS] &&
         !$game_switches[Settings::STARTING_OVER_SWITCH],"Pré-condições stock de derrota são diferentes")
    badges=$player.badges.dup
    distance=$stats.distance_walked
    first_checkpoint=C.checkpoint
    handlers=[WildBattle.method(:start),Object.instance_method(:pbStartOver),Scene_Map.instance_method(:transfer_player)]
    scene=Scene_Map.new
    $scene=scene
    scene.createSpritesets
    Graphics.transition(0)
    O.begin_autosave_audit(0)
    legs=[C.cross(scene,city,[26,30],room,[8,18],8)["steps"]]
    legs << O.dry_walk(nurse)
    own=Array.new(2) { combatant(:MAGIKARP,1,:SPLASH) }
    $player.party.replace(own)
    keep=own.map(&:personalID)
    C.talk(room)
    registered=C.checkpoint
    need(registered==expected && registered!=first_checkpoint,"Enfermeira não registrou o checkpoint desta sessão")
    File.binwrite(PHASE,"GOLDENROD_BLACKOUT_RETURN_TO_SIDEWALK")
    legs << C.cross(scene,room,[8,19],city,[26,31],2)["steps"]
    outdoors=O.position
    File.binwrite(PHASE,"GOLDENROD_BLACKOUT_NATIVE_EXIT_FRAME")
    door_frame=settle_center_exit(scene,outdoors)
    foes=Array.new(2) { combatant(:RATICATE,60,:TACKLE) }
    need(outdoors==start && C.checkpoint==registered && C.recovery_counts($player.party)==[2,0,0,0] &&
         $player.able_pokemon_count==2 && !$game_temp.player_transferring &&
         !pbMapInterpreter.running? && $game_temp.battle_rules.empty? &&
         $stats.blacked_out_count==@blackouts,"A batalha não começa fora do Centro com os dois saudáveis")
    File.binwrite(PHASE,"GOLDENROD_BLACKOUT_NATIVE_BATTLE")
    BattleCreationHelperMethods.singleton_class.prepend(SceneSelector)
    @battles=[]; @callbacks=[]
    EventHandlers.add(:on_end_battle,OBSERVER,proc { |result,can_lose| JohtoGoldenrodBlackoutCheck.observe_end(result,can_lose) })
    observing=true
    @active=true
    # Synthetic encounter intentionally not written to the city map. Native
    # battle rules, decisions, loss penalty and blackout routine are not patched.
    lost=WildBattle.start(*foes)
    @active=false
    File.binwrite(PHASE,"GOLDENROD_BLACKOUT_VERIFY_RETURN")
    status=@battles.first
    ended=[2,0,*expected,1]
    need(lost==false && @battles.length==1 && status[0,6]==[2,2,0,0,2,2] &&
         (2..12).cover?(status[6]) && status[7,2]==[8,8] && @callbacks==[ended],
         "Cena/callback não confirmaram os dois desmaios: battles=#{@battles.inspect} callbacks=#{@callbacks.inspect}")
    after=C.recovery_counts($player.party)
    black_delta=$stats.blacked_out_count-@blackouts
    battle_delta=$stats.wild_battles_lost-wild_lost
    loss=@money-$player.money
    current=[*O.position,$game_player.direction]
    need(current==expected && C.checkpoint==registered && black_delta==1 && battle_delta==1 &&
         loss==8 && $stats.battle_money_lost-@money_stat==8 &&
         $player.party==own && $player.party.map(&:personalID)==keep && after==[2,0,0,0] &&
         $player.party.all? { |p| p.hp==p.totalhp && p.moves.all? { |m| m.pp==m.total_pp } } &&
         $game_switches[Settings::STARTING_OVER_SWITCH] && !$game_temp.player_transferring,
         "Blackout não voltou/curou/registrou todos os efeitos nativos: posição=#{current.inspect} recovered=#{after.inspect}")
    audit=O.autosave_audit
    movement=[audit[:steps],audit[:walk],$stats.distance_walked-distance,$player.autosave_steps]
    need(legs==[1,6,7] && movement==[15,14,14,15] &&
         [audit[:thresholds],audit[:bumps],audit[:landings]]==[[],[],[]] &&
         [$game_system.save_count-audit[:save_count],Dir.children(SaveData::SAVE_DIR).size]==[0,0] &&
         $player.badges==badges && !defined?(BlueRegions) &&
         [WildBattle.method(:start),Object.instance_method(:pbStartOver),Scene_Map.instance_method(:transfer_player)]==handlers,
         "Passos, saves, insígnias ou handlers nativos fora do escopo: #{movement.inspect}")
    data=[start,legs,registered,outdoors,door_frame,status,@callbacks.first,current,[*after,black_delta,battle_delta,loss],
          [audit[:steps],$stats.distance_walked-distance,audit[:thresholds].size,Dir.children(SaveData::SAVE_DIR).size]]
    File.binwrite(result,(["JOHTO_GOLDENROD_BLACKOUT_RESULT_V3",token]+data.map { |r| r.join(",") }).join(LF)+LF)
  ensure
    @active=false
    EventHandlers.remove(:on_end_battle,OBSERVER) if observing
    O.instance_variable_set(:@autosave_audit,nil)
    scene.dispose if scene
  end
end
