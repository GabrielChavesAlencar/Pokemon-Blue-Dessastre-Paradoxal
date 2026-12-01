# Real trainer combat and the original battle scene; only inputs are automated.
module KalosR17DryWindowsProof
  MARKER = "KALOS_VIOLA_NATIVE_BATTLE_OK:2_FOES_BUG_ONCE_TM83_REFUSED"
  POLICY_MARKER = "KALOS_VIOLA_GYM_POLICY_NATIVE_OK:AUTHORED_SPECIES_BUG_ONCE_TM83_UNCHANGED"
  ITEM_MARKER = "KALOS_VIOLA_INFESTATION_NATIVE_OK:ONCE_TAUGHT_SHARED_TM83_UNCHANGED"
  ITEM = :BLUE_KALOS_TM_INFESTATION
  WITNESS = []
  AUTHORED = [[:SURSKIT,10],[:VIVILLON,12]].freeze
  EXPECTED_FAMILIES = [[:SURSKIT,:MASQUERAIN],[:SCATTERBUG,:SPEWPA,:VIVILLON]].freeze
  SOURCE = []

  module ViolaCommands
    def pbStartBattle(battle)
      super
      KalosR17DryWindowsProof.need(battle.singleBattle?, "expected a single actual Viola battle")
      @opponents = battle.pbParty(1).compact
      members = Array(battle.opponent).map { |t| [t.trainer_type,t.name,t.version] }
      effective = @opponents.map { |p| [p.species,p.level,p.hp] }
      KalosR17DryWindowsProof.step("EFFECTIVE_PARTY #{effective.inspect} DECISION=#{battle.decision}")
      native_sources = [[:BLUE_KALOS_VIOLA,"Viola",0]]
      KalosR17DryWindowsProof.need(SOURCE==[[native_sources,AUTHORED]] && members==native_sources,
                                   "actual trainer differs from compiled authored source: #{members.inspect}")
      KalosR17DryWindowsProof.need(@opponents.size==2 && @opponents.each_with_index.all? { |p,i|
        EXPECTED_FAMILIES.fetch(i).include?(p.species) && p.hp>0
      } && battle.decision==0,"unexpected effective living party: #{effective.inspect}, decision #{battle.decision}")
      if KalosR17DryWindowsProof.policy?
        KalosR17DryWindowsProof.need(effective.map { |species,level,_hp| [species,level] }==
                                     [[:SURSKIT,70],[:VIVILLON,70]],
                                     "leader species changed or the native dynamic level policy drifted")
      end
      @choices = 0
    end
    # End-of-battle paused text waits for a key. Use the native, timed
    # message presentation instead; pass on any callback for its audio.
    def pbDisplayPausedMessage(message, &finished)
      pbDisplayMessage(message, false, &finished)
    end

    # Decline optional confirmations (e.g. switching after a faint). Never
    # choose a specific option from an unmodelled plugin/UI prompt.
    def pbDisplayConfirmMessage(_message); false; end
    def pbShowCommands(_message, _choices, _default)
      raise "Unexpected interactive battle prompt in the Viola single-battle fixture"
    end

    def pbCommandMenu(*); return 0; end
    def pbFightMenu(idxBattler, _mega=false)
      move = @battle.battlers[idxBattler].moves.index { |m| m && m.id==:THUNDERBOLT }
      KalosR17DryWindowsProof.need(move && (@choices+=1)<=12 && (yield move),
                                  "native engine rejected the legitimate selected move")
    end
    def pbEndBattle(result)
      evidence = [result,@battle.decision,@choices,@opponents.map(&:hp)]
      WITNESS << evidence
      KalosR17DryWindowsProof.step("COMBAT_END #{evidence.inspect}")
      super
    end
  end

  # Observe the actual native loader before campaign scaling. The returned
  # party/objects are untouched, and evolution/BST policies still run.
  module AuthoredFoeObserver
    def generate_foes(*args)
      teams,items,party,starts = result = super
      if KalosR17DryWindowsProof.active
        details = [teams.map { |t| [t.trainer_type,t.name,t.version] },
                   party.map { |p| [p.species,p.level] }]
        SOURCE << details
        KalosR17DryWindowsProof.step("NATIVE_SOURCE #{details.inspect}")
      end
      result
    end
  end

  module SceneSelector
    def create_battle_scene
      scene = super
      return scene unless KalosR17DryWindowsProof.active
      required = [:pbUpdateSubstituteSprite,:pbAnimateSubstitute,:pbForceEndSpeech]
      KalosR17DryWindowsProof.need(scene.is_a?(Battle::Scene) &&
                                   required.all? { |m| scene.respond_to?(m,true) },
                                   "original battle factory lacks installed visual callbacks")
      KalosR17DryWindowsProof.step("LIVE_SCENE #{scene.class}")
      scene.extend(ViolaCommands)
    end
  end

  def self.active; @active==true; end
  def self.policy?; @policy==true; end
  def self.item_trial?; @item_trial==true; end

  def self.install_test_reward(root)
    step("AUDIT_INSTALLED_COMPILED_ITEMS")
    original=GameData::Item::DATA.transform_values { |entry| Marshal.dump(entry) }
    existing=[]
    GameData::Item.each { |entry| existing << entry.id if entry.is_machine? && entry.move==:INFESTATION }
    tm83=GameData::Item.try_get(:TM83)
    need(tm83 && tm83.move==:BULLDOZE && tm83.pocket==9 && existing.empty? && !original.key?(ITEM),
         "existing compatible machine or slot does not match the audited recipe: #{existing.inspect}")
    step("COMPILED_ITEM_AUDIT #{original.length} original items, no Infestation machine")
    target="PBS/items_kalos_infestation_draft.txt"
    need(!File.exist?(target)&&!File.symlink?(target),"draft output not fresh")
    File.binwrite(target,File.binread(File.join(root,"items_kalos_infestation_draft.txt")))
    item_files=Dir.glob("PBS/items{,_*}.txt").select { |p| File.file?(p) && !File.symlink?(p) }.sort
    need(item_files.include?("PBS/items.txt") && item_files.include?(target),"real native item's PBS missing")
    step("COMPILE_DRAFT_WITH_ALL_ITEM_SOURCES")
    Compiler.send(:compile_items,*item_files)
    current=GameData::Item::DATA.transform_values { |entry| Marshal.dump(entry) }
    missing=original.keys-current.keys
    changes=original.keys.select { |k| current[k]!=original[k] }
    need(missing.empty? && changes.empty? && (current.keys-original.keys)==[ITEM],
         "item compile changed protected data: missing #{missing.first(6).inspect}; changed #{changes.first(6).inspect}")
    record=GameData::Item.get(ITEM)
    need(record.is_TM? && record.move==:INFESTATION && record.pocket==tm83.pocket &&
         !record.consumed_after_use? && GameData::Item.get(:TM83).move==:BULLDOZE,
         "draft not an actual reusable Infestation machine or shared TM83 changed")
    load File.join(root,"KalosInfestationRewardDraft.rb")
    BlueKalosOpeningBattle.singleton_class.prepend(KalosInfestationRewardDraft)
    path=KalosInfestationRewardDraft::READY_FILE
    need(!File.exist?(path) && !File.symlink?(path),"draft reward marker occupied")
    File.write(path,KalosInfestationRewardDraft::READY_VALUE)
    step("NATIVE_ITEM_COMPILED #{ITEM}")
  end

  def self.use_test_tm
    step("TEACH_BY_NATIVE_ITEM_HANDLER")
    ids=[:SURSKIT,:VIVILLON,:SHUCKLE,:BUTTERFREE,:VENONAT]
    GameData::Species.each { |s| ids << s.species if s.form==0 && s.tutor_moves.include?(:INFESTATION) }
    student=nil
    ids.uniq.each do |species|
      next unless GameData::Species.exists?(species)
      mon=Pokemon.new(species,1)
      next unless mon.compatible_with_move?(:INFESTATION) && !mon.hasMove?(:INFESTATION) &&
                  mon.numMoves<Pokemon::MAX_MOVES
      student=mon
      break
    end
    need(student,"No actual compatible native student without Infestation")
    dialog=Object.new
    def dialog.pbMessage(*); nil; end
    def dialog.pbConfirmMessage(*); true; end
    scene=Object.new
    def scene.pbUpdate; end
    need($bag.quantity(ITEM)==1 && dialog.send(:pbUseItemOnPokemon,ITEM,student,scene)==true &&
         student.hasMove?(:INFESTATION) && $bag.quantity(ITEM)==1,
         "native reusable TM did not teach a real compatible Pokemon")
    step("NATIVE_TM_TAUGHT #{student.species} INFESTATION")
  end

  def self.check_loaded_policy
    plugins = load_data("Data/PluginScripts.rxdata")
    matches = plugins.select { |row| row[0]=="Blue Battle Presentation and Story" }
    need(matches.size==1,"unexpected native compiled Blue plugin")
    files=matches.first[2]
    sources={"Story.rb"=>BlueStory.method(:kalos_authored_gym_type?),
             "Campaign.rb"=>BlueCampaign.method(:boss?)}
    sources.each do |key,method|
      rows=files.select { |name,_| File.basename(name.tr("\\","/"))==key }
      need(rows.size==1 && method.source_location.first.end_with?("] "+key),
           "patched implementation was not loaded by native PluginManager: #{key}")
      path=File.join("Plugins","ZZZZ Blue Story and Presentation",key)
      need(Zlib::Inflate.inflate(rows.first[1])==File.binread(path),
           "compiled source and actual installed copy disagree: #{key}")
    end
    step("NATIVE_POLICY_LOADED Story.rb,Campaign.rb")
  end
  def self.need(ok,why)
    raise "Viola native fixture: #{why}" unless ok
  end

  def self.step(label)
    File.open(@trace,"a") { |f| f.puts(label) }
  end

  def self.run
    root=File.realpath(ENV.fetch("KALOS_R17_DRY_OVERLAY"))
    @item_trial=File.basename(root)=="kalos-viola-item-overlay"
    @policy=item_trial? || File.basename(root)=="kalos-viola-policy-overlay"
    need((policy? || File.basename(root)=="kalos-viola-battle-overlay") &&
         !defined?(BlueKalosOpeningBattle),"wrong test profile")
    @trace=File.join(root,"stage-proof.txt")
    step("BOOT_DATA")
    check_loaded_policy if policy?
    load File.join(root,"KalosOpeningStory.rb")
    load File.join(root,"KalosOpeningBattle.rb")
    def BlueKalosOpeningBattle.pbMessage(*); nil; end
    SaveData.initialize_bootup_values
    need(BlueRegionStart.request_initial("DECADES"),"neutral original game start absent")
    Game.start_new
    need(!Input.press?(Input::CTRL),"native debug battle bypass forbidden")
    step("COMPILE_AUTHORED_PBS")
    # Only data needed by the trainer; all base fragments are included so
    # numeric order and definitions stay native, in this scratch process only.
    %w[trainer_types trainers].each do |key|
      files=Dir.glob("PBS/#{key}{,_*}.txt").select { |p| File.file?(p) && !File.symlink?(p) }.sort
      need(files.include?("PBS/#{key}.txt") &&
           files.include?("PBS/#{key}_kalos_opening.txt"),"actual base/author PBS missing")
      Compiler.send("compile_#{key}",*files)
    end
    data=GameData::Trainer.get(:BLUE_KALOS_VIOLA,"Viola",0)
    need(data.pokemon.map { |mon| [mon[:species],mon[:level]] }==AUTHORED,
         "native compiled roster changed")
    item=GameData::Item.try_get(:TM83)
    need(item && item.move==:BULLDOZE,"shared TM83 no longer matches the reviewed installed edition")
    prior_tm=$bag.quantity(:TM83)
    install_test_reward(root) if item_trial?
    state=BlueRegions.new_state("KALOS")
    $PokemonGlobal.blue_regions=state
    if policy?
      native=pbLoadTrainer(:BLUE_KALOS_VIOLA,"Viola",0)
      need(native && BlueCampaign.boss?(native) && BlueStory.regional_first_boss?([native]),
           "real compiled Viola type isn't recognized by both new policies")
      BlueStory.with_regional_full_power do
        need(!BlueStory.regional_first_boss?([native]),"Full Power exemption changed")
      end
    end
    flags=BlueKalosOpening.flags
    flags["letter_delivered"]=true
    $player.party.clear
    attacker=Pokemon.new(:PIKACHU,100)
    attacker.learn_move(:THUNDERBOLT)
    $player.party << attacker
    need(BlueKalosOpening.route2_open? && BlueKalosOpeningBattle.can_fight?,"real battle preconditions absent")
    need(BlueStory.stage==0,"expected new-campaign difficulty (Inicial)")
    TrainerBattle.singleton_class.prepend(AuthoredFoeObserver)
    BattleCreationHelperMethods.singleton_class.prepend(SceneSelector)
    marker=BlueKalosOpeningBattle::READY_FILE
    need(!File.exist?(marker),"candidate already mounted a real ready marker")
    step("UNREADY_NPC")
    action
    need(WITNESS.empty? && SOURCE.empty? && BlueRegions.local_achievements(state,"KALOS").empty? &&
         (!item_trial? || $bag.quantity(ITEM)==0),
         "unready battle awarded badge or TM")
    File.write(marker,BlueKalosOpeningBattle::READY_VALUE)
    step("ACTUAL_COMBAT")
    action
    need(WITNESS.length==1 && WITNESS[0][0,2]==[1,1] &&
         WITNESS[0][2]>=2 && WITNESS[0][3]==[0,0],"genuine native battle did not defeat both opponents")
    got_reward = lambda { item_trial? ? flags["viola_tm83_received"]==true && $bag.quantity(ITEM)==1 :
                                      flags["viola_tm83_received"]!=true }
    need(BlueRegions.local_achievements(state,"KALOS")==["BUG"] &&
         flags["viola_defeated"]==true && got_reward.call &&
         $bag.quantity(:TM83)==prior_tm && GameData::Item.get(:TM83).move==:BULLDOZE,
         "BUG, scoped reward, or preservation of shared TM83 failed")
    use_test_tm if item_trial?
    step("REPEAT_WITHOUT_DUPLICATION")
    action
    need(WITNESS.length==1 && SOURCE.length==1 && BlueRegions.local_achievements(state,"KALOS")==["BUG"] &&
         got_reward.call && $bag.quantity(:TM83)==prior_tm,
         "repeat duplicated reward or bypassed the TM identity check")
    File.delete(marker)
    File.delete(KalosInfestationRewardDraft::READY_FILE) if item_trial?
    step("COMPLETE")
    File.write(File.join(root,"native-proof.txt"),item_trial? ? ITEM_MARKER : (policy? ? POLICY_MARKER : MARKER))
  end

  def self.action
    $map_factory.setup(299) unless $game_map.map_id==299
    $game_player.moveto(11,3)
    $game_map.events.each_value(&:clear_starting)
    $game_player.turn_generic(8)
    e=$game_map.events[211]
    need(e && [e.x,e.y,e.trigger]==[11,2,0],"authored event 211 absent")
    scene,old=Scene_Map.new,$scene
    begin
      $scene=scene
      scene.send(:createSpritesets)
      @active=true
      need($game_player.check_event_trigger_there([0]) && e.starting,"could not use Viola NPC")
      stop=System.uptime+80
      loop do
        Graphics.update
        Input.update
        scene.update
        break if !e.starting && !$game_system.map_interpreter.running?
        need(System.uptime<stop,"battle/NPC did not return")
      end
    ensure
      @active=false
      scene.send(:disposeSpritesets)
      $scene=old
    end
  end
end
