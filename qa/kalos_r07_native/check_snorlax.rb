# Hosted isolated actual WildBattle and authored Route 7 keeper/portal.
module KalosSnorlaxWindowsProof
  MARKER="KALOS_R07_BRIDGE_POLICY_QA_OK:ESCAPE_DENIED_EFFECTIVE_FOE_KO_ROUNDTRIP_CAVE_SEALED"
  FIXED_MARKER="KALOS_R07_AUTHORED_IDENTITY_QA_OK:SNORLAX_L45_ESCAPE_DENIED_KO_ROUNDTRIP_CAVE_SEALED"
  ARITY={"W"=>4,"T"=>9,"D"=>5,"A"=>5,"B"=>4}.freeze
  COUNTS={"W"=>116,"T"=>2,"D"=>3,"A"=>8,"B"=>1}.freeze
  DIR={2=>[0,1],4=>[-1,0],6=>[1,0],8=>[0,-1]}.freeze
  DESTS=%w[R07_OESTE R07_LESTE].freeze
  PROJECTIONS=[]
  NATIVE_ARGS=[]
  NATIVE_RESULTS=[]
  SCENES=[]
  def self.check(ok,why); raise "Kalos R07 Snorlax QA: #{why}" unless ok; end
  def self.trace(s); File.open(@trace,"a") { |f| f.puts(s) }; end
  def self.at; [$game_map.map_id,$game_player.x,$game_player.y]; end
  def self.mode; @mode; end
  def self.keeper_action?; @keeper_action==true; end
  def self.fix?; @identity_fix==true; end
  def self.verify_compiled_candidate
    plugins=load_data("Data/PluginScripts.rxdata")
    records=plugins.select { |row| row[0]=="Blue Battle Presentation and Story" }
    check(records.length==1 && Battle.ancestors.include?(BlueJourney::WildTeams),"native BlueJourney plugin not installed")
    script=records.first[2].select { |name,_| File.basename(name.tr("\\","/"))=="Journey.rb" }
    actual=File.binread("Plugins/ZZZZ Blue Story and Presentation/Journey.rb")
    check(script.length==1 && Zlib::Inflate.inflate(script.first[1])==actual &&
          BlueJourney::WildTeams.instance_method(:initialize).source_location.first.end_with?("] Journey.rb"),
          "installed candidate isn't the source loaded by PluginManager")
    trace("NATIVE_CANDIDATE_JOURNEY_LOADED")
  end

  def self.predict_published_early_wild(source)
    check(BlueCampaign.active? && BlueStory.enabled? && BlueStory.stage==0 &&
      BlueStory.cap==350 && BlueCampaign.wild_level==45,"pinned Early Story wild policy/lead changed")
    source_data=source.species_data
    check(source_data.species==:SNORLAX && BlueStory.bst(source_data)>350,
      "official Snorlax is expected outside the initial wild BST cap")
    if fix?
      check(BlueKalosRouteSeven.respond_to?(:owns_authored_foe?) && BlueKalosRouteSeven.owns_authored_foe?(source),
        "candidate scope did not authenticate the actual keeper and exact opponent")
      pick=source_data
    else
      pick=BlueStory.replacement(source_data,350)
      check(pick.species!=:SNORLAX && BlueStory.bst(pick)<=350,"stock selection no longer replaces the named foe")
    end
    level_moves=pick.moves.select { |lv,_| lv<=45 }.map(&:last).reverse.uniq.reverse.last(Pokemon::MAX_MOVES)
    [pick.species,pick.form,45,source.item_id,level_moves]
  end

  def self.runtime_wild_snapshot(battle)
    foes=battle.pbParty(1).compact
    values=foes.map { |p| [p.species,p.form,p.level,p.item_id,p.moves.map(&:id),p.hp,p.totalhp] }
    [battle.wildBattle?,battle.pbSideSize(0),battle.pbSideSize(1),battle.decision,values]
  end

  module NativeOutcome
    def start_core(*args)
      mode=KalosSnorlaxWindowsProof.mode
      return super unless KalosSnorlaxWindowsProof.keeper_action?
      KalosSnorlaxWindowsProof.check(mode,"unexpected native start during denied keeper action")
      foe=args.first
      raw=[foe.species,foe.level,foe.item_id,foe.moves.map(&:id)]
      KalosSnorlaxWindowsProof.check(args.length==1 && foe.is_a?(Pokemon) &&
        raw==[:SNORLAX,15,:SITRUSBERRY,BlueKalosRouteSeven::MOVES] &&
        [0,1].include?(foe.ability_index) && !foe.shiny? &&
        $game_temp.battle_rules["canRun"]==true && $game_temp.battle_rules["outcomeVar"] == -1 &&
        !BattleCreationHelperMethods.skip_battle?,"wrong native Snorlax or battle rules")
      NATIVE_ARGS << [mode,raw]
      PROJECTIONS << KalosSnorlaxWindowsProof.predict_published_early_wild(foe)
      KalosSnorlaxWindowsProof.trace("NATIVE_SNORLAX_AUTHORED #{mode} #{raw.inspect}")
      KalosSnorlaxWindowsProof.trace("PUBLISHED_EARLY_WILD_POLICY_EXPECTED #{mode} #{PROJECTIONS.last.inspect} cap=350")
      result=super
      NATIVE_RESULTS << result
      KalosSnorlaxWindowsProof.trace("NATIVE_WILD_RESULT #{mode}=#{result}")
      result
    end
  end

  module SceneSelector
    def create_battle_scene
      scene=super
      return scene unless KalosSnorlaxWindowsProof.mode
      KalosSnorlaxWindowsProof.check(scene.is_a?(Battle::Scene) &&
        %i[pbUpdateSubstituteSprite pbAnimateSubstitute pbForceEndSpeech].all? { |x| scene.respond_to?(x,true) },
        "native graphical wild scene unavailable")
      scene.extend(SceneInput)
    end
  end

  module SceneInput
    def pbStartBattle(battle)
      confirmed=KalosSnorlaxWindowsProof.runtime_wild_snapshot(battle)
      KalosSnorlaxWindowsProof.trace("EFFECTIVE_WILD_BEFORE_SCENE #{confirmed.inspect}")
      super
      actual=KalosSnorlaxWindowsProof.runtime_wild_snapshot(battle)
      KalosSnorlaxWindowsProof.trace("EFFECTIVE_WILD_AFTER_SCENE #{actual.inspect}")
      @probe=KalosSnorlaxWindowsProof.mode
      @wild=battle.pbParty(1).compact
      @commands=0
      @moves=0
      KalosSnorlaxWindowsProof.check(confirmed==actual && actual[0,4]==[true,1,1,0] &&
        actual[4].length==1 && actual[4][0][0,5]==PROJECTIONS.last &&
        @wild.first.hp>0 && @wild.first.hp==@wild.first.totalhp,
        "effective native wild shape/identity/moves does not match the published early policy")
    end
    def pbCommandMenu(*)
      @commands+=1
      KalosSnorlaxWindowsProof.check(@commands<=10,"command loop failed")
      return 3 if @probe==:escape
      0
    end
    def pbDisplayPausedMessage(s,&block); pbDisplayMessage(s,false,&block); end
    def pbDisplayConfirmMessage(*); true; end
    def pbShowCommands(*); raise "Unmodeled wild battle submenu"; end
    def pbFightMenu(index,_mega=false)
      slot=@battle.battlers[index].moves.index { |m| m && m.id==:FLYINGPRESS }
      KalosSnorlaxWindowsProof.check(@probe==:fight && slot && (@moves+=1)<=8 && yield(slot),
        "native signature move input not accepted")
    end
    def pbEndBattle(outcome)
      SCENES << [@probe,outcome,@battle.decision,@commands,@moves,@wild.first.hp]
      KalosSnorlaxWindowsProof.trace("WILD_COMBAT_END #{SCENES.last.inspect}")
      super
    end
  end

  def self.run
    root=File.realpath(ENV.fetch("KALOS_R07_OVERLAY"))
    @identity_fix=File.basename(root)=="kalos-r07-snorlax-identity-overlay"
    check((fix? || File.basename(root)=="kalos-r07-snorlax-overlay") && !defined?(BlueKalosRouteSeven),"wrong native scope")
    @trace=File.join(root,"stages.txt")
    trace("BOOT_"+(fix? ? "IDENTITY_CANDIDATE" : "PUBLISHED_STOCK"))
    verify_compiled_candidate if fix?
    manifest=BlueSinnohQA.parse_json(File.binread(File.join(root,"manifest.qa.json")))
    ids=manifest.fetch("ids")
    check(ids.length==21 && ids.values.uniq.length==21 && manifest["steps"]==COUNTS && manifest["transfers"]==DESTS &&
      manifest["start"]==[ids["R07_LESTE"],19,9],"exact R07 authored layout changed")
    rows=File.readlines(File.join(root,"steps.txt"),chomp:true).map do |entry|
      op,*p=entry.split(",")
      check(ARITY[op]==p.length,"bad physical action row")
      [op,p.map { |q| Integer(q,10) }]
    end
    check(ARITY.keys.all? { |op| rows.count { |rr,_| rr==op }==COUNTS[op] } &&
      rows.select { |op,_| op=="T" }.map { |_,r| r[5] }==DESTS.map { |n| ids.fetch(n) },"wrong R07 coverage")
    %w[KalosOpeningStory.rb KalosPostViola.rb KalosCamphrier.rb KalosRouteSeven.rb].each { |p| load File.join(root,p) }
    BlueKalosRouteSeven.singleton_class.attr_accessor :fixture_messages,:fixture_confirm,:fixture_prompts
    BlueKalosRouteSeven.fixture_messages=[]
    BlueKalosRouteSeven.fixture_prompts=[]
    def BlueKalosRouteSeven.pbMessage(text,*); fixture_messages << text; nil; end
    def BlueKalosRouteSeven.pbConfirmMessage(text,*); fixture_prompts << text; fixture_confirm; end
    SaveData.initialize_bootup_values
    check(BlueRegionStart.request_initial("DECADES"),"published game did not start in neutral scope")
    Game.start_new
    check(!Input.press?(Input::CTRL),"debug shortcuts not permitted")
    $game_system.encounter_disabled=true
    state=BlueRegions.new_state("KALOS")
    $PokemonGlobal.blue_regions=state
    check(BlueRegions.award(state,"KALOS","BUG"),"previous verified badge fixture rejected")
    flags=BlueKalosOpening.flags
    flags["sycamore_won"]=true
    flags["sycamore_partner"]="BULBASAUR"
    flags["shabboneau_briefed"]=true
    $player.party.clear
    check(BlueKalosCamphrier.r06_open? && !BlueKalosRouteSeven.bridge_open? &&
      !BlueKalosRouteSeven.ready? && !flags.key?("palace_flute_loan"),"preconditions advanced new episode")
    marker=BlueKalosRouteSeven::READY_FILE
    check(!File.exist?(marker) && !File.symlink?(marker),"unexpected host-ready state")
    WildBattle.singleton_class.prepend(NativeOutcome)
    BattleCreationHelperMethods.singleton_class.prepend(SceneSelector)
    home=manifest["start"]
    $map_factory.setup(home[0])
    $game_player.moveto(*home[1,2])
    scene,old=Scene_Map.new,$scene
    visits=n=denials=0
    begin
      $scene=scene
      scene.send(:createSpritesets)
      rows.each do |op,row|
        check(at==row[0,3],"unexpected position before #{op}")
        case op
        when "W" then walk(scene,*row)
        when "D"
          check(!BlueKalosRouteSeven.bridge_open? && !flags.key?("r07_snorlax_result"),"R07 opened without encounter win")
          transfer(scene,row,true)
          trace(%w[BRIDGE_BLOCKED_BEFORE_FLUTE BRIDGE_BLOCKED_WITH_FLUTE_ONLY BRIDGE_BLOCKED_AFTER_REAL_ESCAPE][denials])
          denials+=1
        when "T"
          check(BlueKalosRouteSeven.bridge_open?,"session did not defeat actual encounter")
          transfer(scene,row,false)
          trace("ENTER "+DESTS.fetch(visits))
          visits+=1
        when "B"
          check(at[0]==ids["R07_OESTE"],"wrong cave frontier map")
          wall(scene,row)
        when "A"
          check(row[3]==501 && at[0]==ids[n==7 ? "R07_OESTE" : "R07_LESTE"],"wrong actual keeper/sign")
          BlueKalosRouteSeven.fixture_confirm=(n==4 || n==5)
          before_messages=BlueKalosRouteSeven.fixture_messages.length
          @mode=n==4 ? :escape : n==5 ? :fight : nil
          @keeper_action=n<7
          begin
            action(scene,row)
          ensure
            @keeper_action=false
            @mode=nil
          end
          if n<4
            check(NATIVE_RESULTS.empty? && NATIVE_ARGS.empty? && SCENES.empty? &&
              !flags.key?("r07_snorlax_result"),"a rejected action launched or claimed an encounter")
          end
          case n
          when 0
            check(BlueKalosRouteSeven.fixture_messages.length==before_messages+1,"no-flute refusal missing")
            trace("KEEPER_DENIED_BEFORE_FLUTE")
            # Prior Parfum native test already awarded this flag. It isn't
            # a Bag item and it cannot by itself open the bridge.
            flags["palace_flute_loan"]=true
          when 1
            check(BlueKalosRouteSeven.fixture_messages.length==before_messages+1 && $player.party.empty?,
              "no-team refusal missing")
            trace("KEEPER_DENIED_WITHOUT_PARTNER")
            lead=Pokemon.new(:HAWLUCHA,100)
            lead.learn_move(:FLYINGPRESS)
            $player.party<<lead
          when 2
            check(!BlueKalosRouteSeven.ready? && $game_temp.battle_rules.empty? &&
              BlueKalosRouteSeven.fixture_prompts.empty?,"unmounted encounter progressed")
            trace("KEEPER_DENIED_WITHOUT_QA_READINESS")
            check(GameData::Species.try_get(:SNORLAX) && GameData::Item.try_get(:SITRUSBERRY) &&
              BlueKalosRouteSeven::MOVES.all? { |m| GameData::Move.try_get(m) },"native encounter deps missing")
            File.open(marker,"wx") { |f| f.write(BlueKalosRouteSeven::READY_VALUE) }
          when 3
            check(BlueKalosRouteSeven.fixture_prompts.length==1 && $game_temp.battle_rules.empty?,
              "declining consent should not launch native battle")
            trace("DECLINED_REAL_FLUTE_PROMPT")
          when 4
            witness=SCENES.first
            check(NATIVE_RESULTS==[3] && NATIVE_ARGS.length==1 && SCENES.length==1 &&
              witness[0,3]==[:escape,3,3] && witness[3]>=1 && witness[4]==0 && witness[5]>0 &&
              !flags.key?("r07_snorlax_result") && !BlueKalosRouteSeven.bridge_open? &&
              $game_temp.battle_rules.empty?,"real escape settled incorrectly or unlocked bridge")
            trace("REAL_ESCAPE_EFFECTIVE_FOE_DOES_NOT_CLEAR_BRIDGE")
          when 5
            witness=SCENES.last
            check(NATIVE_RESULTS==[3,1] && NATIVE_ARGS.length==2 && SCENES.length==2 &&
              witness[0,3]==[:fight,1,1] && witness[4]>=1 && witness[5]==0 &&
              flags["r07_snorlax_result"]=="defeated" && BlueKalosRouteSeven.bridge_open? &&
              $game_temp.battle_rules.empty?,"native KO did not clear bridge")
            trace("REAL_EFFECTIVE_FOE_KO_OPENS_BRIDGE")
          when 6
            check(NATIVE_RESULTS==[3,1] && NATIVE_ARGS.length==2 && SCENES.length==2 &&
              BlueKalosRouteSeven.fixture_prompts.length==3 &&
              flags["r07_snorlax_result"]=="defeated","repeat keeper duplicated encounter")
            trace("EFFECTIVE_FOE_KO_RECEIPT_PREVENTS_REENCOUNTER")
          when 7
            check(BlueKalosRouteSeven.fixture_messages.length==before_messages+1,
              "authored west sign not triggered")
            trace("WEST_SIGN_NATIVE")
          end
          n+=1
        end
      end
    ensure
      File.delete(marker) if File.file?(marker)
      scene.send(:disposeSpritesets)
      $scene=old
    end
    check(n==8 && visits==2 && denials==3 && flags["r07_snorlax_result"]=="defeated" &&
      at==[ids["R07_LESTE"],1,9] && !File.exist?(marker),"wrong native end/return")
    File.write(File.join(root,"native-proof.txt"),fix? ? FIXED_MARKER : MARKER)
  end
  def self.frame(scene); Graphics.update; Input.update; scene.update; end
  def self.walk(scene,map,x,y,d)
    dx,dy=DIR.fetch(d)
    check($game_player.passable?(x,y,d),"authored step blocked at #{map}/#{x},#{y}")
    $game_player.move_generic(d,true)
    due=System.uptime+3
    while $game_player.moving? || $game_player.jumping?
      frame(scene)
      check(System.uptime<due,"footstep stalled")
    end
    check(at==[map,x+dx,y+dy],"ordinary footstep landed elsewhere")
  end
  def self.event(row,trigger)
    map,x,y,id,d=row
    e=$game_map.events[id]
    dx,dy=DIR.fetch(d)
    check(e && [e.x,e.y,e.trigger]==[x+dx,y+dy,trigger],"missing authored #{map}/#{id}")
    e
  end
  def self.action(scene,row)
    e=event(row,0)
    $game_player.turn_generic(row[4])
    check($game_player.check_event_trigger_there([0]) && e.starting,"native NPC action did not start")
    due=System.uptime+95
    loop do
      frame(scene)
      break if !e.starting && !$game_system.map_interpreter.running?
      check(System.uptime<due,"NPC action did not return")
    end
  end
  def self.transfer(scene,row,denied)
    map,x,y,_eid,d,dest,tx,ty,facing=row
    e=event(row,1)
    count=BlueKalosRouteSeven.fixture_messages.length
    $game_map.events.each_value(&:clear_starting)
    $game_player.move_generic(d,true)
    due=System.uptime+4
    until e.starting || System.uptime>=due
      break unless $game_player.moving? || $game_player.jumping?
      Graphics.update
      $game_player.update
    end
    check(e.starting,"native walk did not touch gate")
    due=System.uptime+8
    loop do
      frame(scene)
      if denied
        check(at[0]==map,"guarded transition crossed without prerequisite")
        break if BlueKalosRouteSeven.fixture_messages.length==count+1 && !e.starting &&
                 !$game_system.map_interpreter.running? && !$game_player.moving?
      else
        break if at==[dest,tx,ty] && $game_player.direction==facing &&
                 !$game_player.moving? && !$game_player.jumping?
      end
      check(System.uptime<due,"portal did not settle")
    end
    if denied && at!=[map,x,y]
      dx,dy=DIR.fetch(d)
      check(at==[map,x+dx,y+dy],"denial moved further than the adjacent tile")
      walk(scene,map,x+dx,y+dy,{2=>8,4=>6,6=>4,8=>2}.fetch(d))
    end
  end
  def self.wall(scene,row)
    map,x,y,d=row
    check([x,y,d]==[1,13,4],"sealed cave coordinates changed")
    tx=x-1
    tile=$game_map.data[tx,y,0]
    mask=$game_map.passages[tile]&15
    check([tile,mask]==[809,15] && $game_map.events.values.none? { |e| [e.x,e.y]==[tx,y] } &&
          !$game_player.passable?(x,y,d) && !$game_player.can_move_in_direction?(d),
          "bridge has a passage instead of an authored solid wall")
    count=$stats.bump_count
    $game_player.move_generic(d,true)
    due=System.uptime+3
    loop do
      check(at==[map,x,y] && !$game_player.jumping?,"blocked bridge moved logical coordinates")
      break unless $game_player.moving?
      frame(scene)
      check(System.uptime<due,"bridge collision did not settle")
    end
    check($stats.bump_count==count+1,"wall should register one native bump")
    trace("R07_WEST_CAVE_BLOCKED_TILE_809_MASK_15")
  end
end
