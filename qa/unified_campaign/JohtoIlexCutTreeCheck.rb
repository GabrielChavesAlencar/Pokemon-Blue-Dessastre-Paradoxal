# Ilex QA only. Stock cut handler runs after the action-button interpreter.
module JohtoIlexCutTreeCheck
  O=JohtoOpeningNativeCheck
  G=JohtoWellGateNativeCheck
  I=JohtoIlexCutCheck
  R0=JohtoWellRocket0Check
  HM=JohtoIlexRoute34Check
  LF=10.chr.freeze
  PHASE="Data/blue-johto-azalea-phase.txt".freeze
  KEY=:blue_johto_candidate_ilex_tree_check
  FIELD_ID=6

  def self.need(ok,msg); O.require!(ok,"Ilex CutTree QA: #{msg}"); end

  def self.decode_config(raw)
    lines=raw.split(LF,-1)
    need(raw.bytesize<=400 && lines.length==4 && lines[0]=="JOHTO_ILEX_TREE_CONFIG_V1" &&
         lines[3]=="" && lines[1].bytesize==24 && lines[1].delete("0123456789abcdef").empty?,
         "Wire regional inválido")
    ids=O.integers(lines[2],6)
    need(ids.uniq.length==6 && ids.all? { |n| (800...1000).cover?(n) },"IDs fora do fixture regional")
    [lines[1],ids]
  end

  def self.tree
    $game_map.events.fetch(FIELD_ID)
  end

  # Called only by the physical Action Button RPG::Event. Stock UseMove will
  # run afterwards, because its pbFacingEvent purposely rejects an active
  # interpreter. Keep the regional guard local; do not set a Decades badge.
  def self.request
    ev=tree
    expected=[@forest,27,57]
    need(@active && O.position==expected && $game_player.direction==8 &&
         pbMapInterpreter.running? && pbMapInterpreter.get_self.equal?(ev) &&
         $game_player.pbFacingEvent(true).equal?(ev) && !ev.instance_variable_get(:@erased) &&
         !@queued,"Ação não veio do evento sólido em frente ao jogador")
    holder=HM.learned_cut_user
    allowed=BlueJohtoAzalea.cut_allowed?(!!holder)
    @attempts << [!!holder,allowed]
    return false unless allowed
    @queued=[ev,holder]
    true
  end

  def self.dispatch
    return if !@active || !@queued || pbMapInterpreter.running?
    ev,holder=@queued
    @queued=nil
    need(O.position==[@forest,27,57] && $game_player.direction==8 && tree.equal?(ev) &&
         $game_player.pbFacingEvent.equal?(ev) && HM.learned_cut_user.equal?(holder) &&
         holder.hasMove?(:CUT) && BlueJohtoAzalea.cut_allowed?(true),
         "Solicitação de verdade mudou antes do callback nativo")
    origin=$stats.cut_count
    # Native Following EX can move the player mid-animation. Use its own
    # per-call switch to keep this no-follower geometry probe on the target;
    # the original hidden-move animation and Cut effect still run.
    old_animation=$game_temp.no_follower_field_move
    begin
      $game_temp.no_follower_field_move=true
      used=HiddenMoveHandlers.triggerUseMove(:CUT,holder)
    ensure
      $game_temp.no_follower_field_move=old_animation
    end
    need(used==true && $stats.cut_count==origin+1 && ev.instance_variable_get(:@erased)==true &&
         $PokemonMap.instance_variable_get(:@erasedEvents)[[@forest,FIELD_ID]]==true,
         "CUT nativo não animou/apagou/registrou a árvore")
    @native_actions << [origin,$stats.cut_count]
  end

  def self.press(scene,ev)
    need(tree.equal?(ev) && [ev.x,ev.y]==[27,56] && ev.character_name=="Object_Cut" &&
      ev.name=="JH_ILEX_QA_CutTree" && ev.trigger==0 && !ev.through &&
      ev.list.map(&:code)==[355,0] && ev.list.first.parameters==["JohtoIlexCutTreeCheck.request"] &&
      !ev.starting && !pbMapInterpreter.running?,"Árvore não é o evento nativo de ação revisado")
    at=O.position
    $game_player.turn_generic(8)
    need($game_player.check_event_trigger_there([0]) && ev.starting,"Botão de ação não selecionou a árvore")
    deadline=System.uptime+30
    loop do
      Graphics.update
      Input.update
      scene.update
      break unless ev.starting || pbMapInterpreter.running? || @queued
      need(System.uptime<deadline,"Evento/dispatcher nativo da árvore não concluiu")
    end
    need(O.position==at && !$game_temp.player_transferring,"Evento mudou jogador em vez de cortar")
  end

  def self.no_path_before_cut
    O.path_to([27,55],dry:true)
    false
  rescue RuntimeError => e
    raise unless e.message.start_with?("Johto QA: porta sem percurso no motor:")
    true
  end

  def self.run(cfg,result)
    token,ids=decode_config(File.binread(cfg,401))
    _,_,@forest,south,_,_=ids
    f=@forest
    home=[south,9,7]
    need([$data_system.start_map_id,$data_system.start_x,$data_system.start_y]==home &&
      !defined?(BlueRegions) && !defined?(BlueJohtoGoldenrod),"Start fora da base regional")
    %w[registry regions pilot azalea].each { |name| load "Data/blue-johto-well-#{name}.rb" }
    load "Data/blue-johto-ilex-goldenrod.rb"
    R0.keep_stock_battle_audio
    BlueJohtoGoldenrod.singleton_class.prepend(HM::StoryWitness)
    Object.prepend(HM::TeachingInput)
    PokemonSummary_Scene.prepend(HM::ForgetChoiceInput)
    traces={entry:[],birds:[],rewards:[],exits:[],items:[],teaching_prompts:[],forget_selections:[]}
    HM.instance_variable_set(:@traces,traces)
    HM.instance_variable_set(:@active,true)
    @active=true; @queued=nil; @attempts=[]; @native_actions=[]
    O.start_new
    need(O.position==home && $PokemonGlobal.blue_regions.nil? && Dir.empty?(SaveData::SAVE_DIR) &&
      ($player.autosave_steps||0)==0 && !$DEBUG && $bag.quantity(:HM01)==0 &&
      $player.party.empty?,"Novo jogo não está isolado")
    badge_array=$player.badges.dup
    native_handler=HiddenMoveHandlers.method(:triggerUseMove)
    stock_badge=Object.instance_method(:pbCheckHiddenMoveBadge)
    stock_smash=Object.instance_method(:pbSmashEvent)
    @initial_cut_count=$stats.cut_count
    EventHandlers.add(:on_frame_update,KEY,proc { JohtoIlexCutTreeCheck.dispatch })
    registered=true
    state=BlueRegions.new_state("JOHTO")
    $PokemonGlobal.blue_regions=state
    flags=BlueJohtoPilot.progress
    need(flags.empty? && BlueRegions.award(state,"JOHTO","HIVE"),"Hive anterior fixture inválida")
    # Azalea rival still an explicit unverified prior precondition.
    flags["azalea_rival_defeated"]=true
    learner=Pokemon.new(:BULBASAUR,5)
    $player.party.replace([learner])
    need(learner.compatible_with_move?(:CUT) && !HM.learned_cut_user,"Ensaio deve começar sem Cut aprendido")
    scene=Scene_Map.new
    $scene=scene
    scene.createSpritesets
    Graphics.transition(0)
    O.begin_autosave_audit(0)
    File.binwrite(PHASE,"CUTTREE_REAL_HM_REWARD")
    I.check_gate($game_map.events.fetch(1),f)
    entrance=O.cross(scene,{"source"=>south,"event"=>1,"threshold"=>[1,7],
      "destination"=>f,"arrival"=>[24,70]},dry:true)
    need(entrance["steps"]==8 && traces[:entry]==[true],"Entrada do sul não foi física")
    wood,f0,f1=[f,24,71],[f,26,59],[f,44,62]
    need(O.dry_walk(wood)==1,"Lenhador fora da trilha")
    I.interact(scene,2,wood,6,I::WOOD,"trainer_HIKER",[25,71])
    need(O.dry_walk(f0)==24,"Rota Farfetch'd 0 divergente")
    I.interact(scene,3,f0,6,"BlueJohtoGoldenrod.farfetchd(0)","JH_QA_FARFETCHD",[27,59])
    need(O.dry_walk(f1)==21,"Rota Farfetch'd 1 divergente")
    I.interact(scene,4,f1,8,"BlueJohtoGoldenrod.farfetchd(1)","JH_QA_FARFETCHD",[44,61])
    need(O.dry_walk(wood)==41 && traces[:birds]==[[0,true],[1,true]] &&
      flags["ilex_farfetchd"]==[0,1] && !flags.key?("ilex_cut_rewarded"),"Aves não vieram dos atores autênticos")
    mode=File::WRONLY|File::CREAT|File::EXCL|File::BINARY
    File.open(BlueJohtoGoldenrod::CUT_REWARD_READY,mode,0600) { |file| file.write(BlueJohtoGoldenrod::CUT_REWARD_READY_VALUE) }
    I.interact(scene,2,wood,6,I::WOOD,"trainer_HIKER",[25,71])
    need(traces[:rewards]==[false,true] && traces[:items]==[[:HM01,1,0,1,true]] &&
      flags["ilex_cut_rewarded"]==true && $bag.quantity(:HM01)==1,"HM01 não veio da bolsa nativa")

    File.binwrite(PHASE,"CUTTREE_SOLID_DENIED_WITHOUT_CUT")
    south_stand,north_stand=[f,27,57],[f,27,55]
    need(O.dry_walk(south_stand)==27,"Gargalo sul não é alcançável")
    ev=tree
    need(!$game_player.passable?(27,57,8) && no_path_before_cut,"Gargalo não está fisicamente bloqueado")
    press(scene,ev)
    need(@attempts==[[false,false]] && @native_actions.empty? &&
      !$game_player.passable?(27,57,8) && !ev.instance_variable_get(:@erased) &&
      $stats.cut_count==@initial_cut_count && $bag.quantity(:HM01)==1 && !flags.key?("ilex_passed"),
      "Árvore não recusou a tentativa sem golpe aprendido")
    denied=[*O.position,0,0,0]

    File.binwrite(PHASE,"CUTTREE_STOCK_HM_TEACH")
    HM.teach(learner,scene)
    need(HM.learned_cut_user.equal?(learner) && BlueJohtoAzalea.cut_allowed?(true) &&
      $bag.quantity(:HM01)==1 && !ev.instance_variable_get(:@erased) &&
      !$game_player.passable?(27,57,8),"Ensino já apagou a árvore ou divergiu")
    File.binwrite(PHASE,"CUTTREE_STOCK_HIDDEN_MOVE")
    press(scene,ev)
    need(@attempts==[[false,false],[true,true]] &&
      @native_actions==[[@initial_cut_count,@initial_cut_count+1]] &&
      $game_player.passable?(27,57,8), "O Cut de campo não abriu a passagem")
    used=[*O.position,1,1,1]
    File.binwrite(PHASE,"CUTTREE_WALK_THROUGH_NATIVE_ERASED_TILE")
    2.times { O.step(8); O.on_foot! }
    need(O.position==north_stand && O.path_to([21,22],dry:true).length==161 &&
      $game_player.passable?(27,55,2),"Trilha não abre ao norte nem retorna pela árvore")
    beyond=O.position
    2.times { O.step(2); O.on_foot! }
    audit=O.autosave_audit
    need(O.position==south_stand && [audit[:steps],audit[:walk],audit[:thresholds]]==[126,126,[]] &&
      $player.autosave_steps==126 && $game_system.save_count==audit[:save_count] &&
      Dir.empty?(SaveData::SAVE_DIR) && HiddenMoveHandlers.method(:triggerUseMove)==native_handler &&
      Object.instance_method(:pbCheckHiddenMoveBadge)==stock_badge &&
      Object.instance_method(:pbSmashEvent)==stock_smash &&
      $player.badges==badge_array && BlueRegions.local_achievements(state,"JOHTO")==["HIVE"] &&
      !flags.key?("ilex_passed"),"Prova tocou nas insígnias, regras, saves ou trânsito de outra etapa")
    data=[home,[0,1],denied,used,beyond,O.position,[126,1,161,0]]
    File.binwrite(result,(["JOHTO_ILEX_TREE_RESULT_V1",token]+data.map { |r| r.join(",") }).join(LF)+LF)
  ensure
    EventHandlers.remove(:on_frame_update,KEY) if registered
    @active=false
    @queued=nil
    HM.instance_variable_set(:@active,false)
    O.instance_variable_set(:@autosave_audit,nil)
    scene.dispose if scene
  end
end
