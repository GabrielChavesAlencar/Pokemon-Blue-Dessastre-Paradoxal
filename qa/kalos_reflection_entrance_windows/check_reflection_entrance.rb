# Original Route 11 double and entry to Echo Gallery. No subfloor or other battles.
module KalosReflectionEntranceWindowsProof
  MARKER="KALOS_WINDOWS_REFLECTION_ENTRANCE_NATIVE_OK:FRANK_SLY_DOUBLE_ECHO_GALLERY_ROUNDTRIP"
  COUNTS={"W"=>120,"T"=>2,"D"=>1,"N"=>1,"C"=>1,"F"=>1,"R"=>1,"A"=>1}.freeze
  ARITY={"W"=>4,"T"=>9,"D"=>9,"N"=>5,"C"=>5,"F"=>5,"R"=>5,"A"=>3}.freeze
  WINS=%w[glittering_flare_entrance glittering_flare_lower glittering_flare_pair].freeze
  PRIOR=%w[sycamore_won sycamore_partner r07_snorlax_result glittering_fossil].freeze
  SOURCE=[:BLUE_KALOS_R11_BRAINS_BRAWN,"Frank & Sly",0].freeze
  RAW=[[:MRMIME,26,0],[:MACHOKE,28,0]].freeze
  ATTACKS={MRMIME: :SHADOWBALL,MACHOKE: :PSYSTRIKE}.freeze
  CONFIRMS=[]
  LOADED=[]
  OUTCOMES=[]

  def self.check(ok,msg); raise "Kalos Reflection Entrance Windows QA: #{msg}" unless ok; end
  def self.at; [$game_map.map_id,$game_player.x,$game_player.y]; end
  def self.trace(s); File.open(@trace,"a") { |f| f.puts(s) }; end
  def self.mode; @mode; end
  def self.party_rows(foes)
    foes.map { |p| [p.species,p.level,p.gender] }
  end

  module LoaderWitness
    def generate_foes(*args)
      stage=KalosReflectionEntranceWindowsProof.mode
      return super unless stage
      KalosReflectionEntranceWindowsProof.check(stage=="F" && LOADED.empty?,"unexpected or repeated Frank & Sly fight")
      teams,_items,party,_starts=result=super
      identity=teams.map { |tr| [tr.trainer_type,tr.name,tr.version] }
      raw=KalosReflectionEntranceWindowsProof.party_rows(party.compact)
      LOADED<<[identity,raw]
      KalosReflectionEntranceWindowsProof.trace("R11_DOUBLE_NATIVE_LOAD #{LOADED.last.inspect}")
      KalosReflectionEntranceWindowsProof.check(identity==[SOURCE] && raw==RAW,
        "native loader did not select exact authored Frank & Sly roster")
      result
    end
  end

  module SceneWitness
    def create_battle_scene
      scene=super
      stage=KalosReflectionEntranceWindowsProof.mode
      return scene unless stage
      KalosReflectionEntranceWindowsProof.check(stage=="F" && scene.is_a?(Battle::Scene) &&
        %i[pbUpdateSubstituteSprite pbAnimateSubstitute pbForceEndSpeech].all? { |m| scene.respond_to?(m,true) },
        "actual stock battle scene missing")
      scene.extend(NativeInputs)
    end
  end

  module NativeInputs
    def pbStartBattle(battle)
      super
      @foes=battle.pbParty(1).compact
      @actions=0
      allies=battle.allSameSideBattlers(0)
      foes=battle.allOtherSideBattlers(0)
      KalosReflectionEntranceWindowsProof.trace("R11_DOUBLE_LIVE #{[@foes.map { |p| [p.species,p.level,p.hp] },allies.map(&:index),foes.map(&:index)].inspect}")
      KalosReflectionEntranceWindowsProof.check(battle.decision==0 && !battle.singleBattle? &&
        [battle.pbSideSize(0),battle.pbSideSize(1)]==[2,2] &&
        KalosReflectionEntranceWindowsProof.party_rows(@foes)==RAW && @foes.all? { |p| p.hp>0 } &&
        allies.length==2 && allies.all? { |p| battle.pbOwnedByPlayer?(p.index) } &&
        foes.length==2 && $PokemonGlobal.partner.nil?,"wrong two-against-two native field or partner")
    end
    def pbCommandMenu(idx,*)
      KalosReflectionEntranceWindowsProof.check(@battle.pbOwnedByPlayer?(idx),"automated command affects opponent")
      0
    end
    def pbDisplayPausedMessage(text,&block); pbDisplayMessage(text,false,&block); end
    def pbDisplayConfirmMessage(*); false; end
    def pbShowCommands(*); raise "Unmodeled native Frank & Sly battle UI"; end
    def pbChooseTarget(idx,target_data,*)
      foe=@battle.allOtherSideBattlers(idx).min_by(&:index)
      KalosReflectionEntranceWindowsProof.check(foe && target_data.num_targets==1 &&
        @battle.pbOwnedByPlayer?(idx),"unexpected native double choice")
      foe.index
    end
    def pbFightMenu(idx,*)
      foe=@battle.allOtherSideBattlers(idx).min_by(&:index)
      wanted=ATTACKS.fetch(foe.species)
      pick=@battle.battlers[idx].moves.index { |m| m && m.id==wanted }
      KalosReflectionEntranceWindowsProof.check(pick && (@actions+=1)<=16 && yield(pick),
        "native double command was rejected")
    end
    def pbEndBattle(result)
      OUTCOMES<<[result,@battle.decision,@actions,@foes.map(&:hp)]
      KalosReflectionEntranceWindowsProof.trace("R11_DOUBLE_NATIVE_END #{OUTCOMES.last.inspect}")
      super
    end
  end

  def self.run
    work=File.realpath(ENV.fetch("RUNNER_TEMP"))
    root=File.realpath(ENV.fetch("KALOS_WINDOWS_REFLECTION_ENTRANCE_RESULT"))
    game=File.realpath(Dir.pwd)
    check(ENV.fetch("GITHUB_ACTIONS")=="true" && ENV.fetch("RUNNER_ENVIRONMENT")=="github-hosted" &&
      root==File.join(work,"Kalos-Windows-QA-result") && game==File.join(work,"Kalos-Windows-Stock") &&
      !defined?(BlueKalosReflection) && !defined?(BlueRegions),"new standalone Windows QA only")
    @trace=File.join(root,"stages.txt")
    trace("STOCK_WINDOWS_BOOT_GAME_SETUP_COMPLETE")
    id_rows=File.readlines("Data/reflection-entrance-windows-ids.txt",chomp:true).map do |line|
      key,id,*extra=line.split(",")
      check(key.match?(/\A[A-Z0-9_]+\z/) && id.match?(/\A[1-9][0-9]{0,2}\z/) && extra.empty?,"bad fixture alias")
      [key,Integer(id,10)]
    end
    ids=id_rows.to_h
    check(id_rows.length==2 && ids.keys.sort==%w[R11 REFLEXOS_ENTRADA] && ids.values.uniq.length==2,
      "not exactly two ephemeral authored maps")
    road,cave=ids.values_at("R11","REFLEXOS_ENTRADA")
    rows=File.readlines("Data/reflection-entrance-windows-steps.txt",chomp:true).map do |line|
      op,*row=line.split(",")
      check(row.length==ARITY[op],"malformed native itinerary")
      [op,row.map { |s| Integer(s,10) }]
    end
    enters=[road,29,9,2,6,cave,3,21,8]
    contact=[road,23,9,1303,6]
    check(rows.reject { |op,_| op=="W" }==[
      ["D",enters],["N",contact],["C",contact],["F",contact],["R",contact],
      ["T",enters],["A",[cave,13,12]],["T",[cave,3,21,1,2,road,29,9,4]]] &&
      COUNTS.all? { |op,n| rows.count { |k,_| k==op }==n },"wrong authored Reflection entrance chain")
    %w[RegionsData.rb Regions.rb KalosOpeningStory.rb KalosPostViola.rb KalosCamphrier.rb
       KalosRouteSeven.rb KalosConnecting.rb KalosAmbrette.rb KalosGlittering.rb
       KalosCyllage.rb KalosCyllageField.rb KalosGeosenge.rb KalosReflection.rb].each { |file| load File.join(game,"Data",file) }
    source=BlueKalosReflection
    source.singleton_class.attr_accessor :qa_messages
    source.qa_messages=[]
    def source.pbMessage(text,*); qa_messages<<text; nil; end
    source.define_singleton_method(:pbConfirmMessage) do |text,*|
      stage=KalosReflectionEntranceWindowsProof.mode
      KalosReflectionEntranceWindowsProof.check(%w[C F].include?(stage) &&
        text==_INTL("Frank e Sly: Quer nos desafiar em uma Batalha em Dupla?"),"unexpected native approach confirmation #{stage}: #{text.inspect}")
      CONFIRMS<<stage
      stage=="F"
    end
    Game.start_new
    check(!Input.press?(Input::CTRL),"cannot bypass native passability or combat")
    $game_system.encounter_disabled=true
    check($PokemonGlobal.blue_regions.nil?,"region already initialized")
    state=$PokemonGlobal.blue_regions=BlueRegions.new_state("KALOS")
    flags=BlueKalosOpening.flags
    check(flags.empty? && !source.ready? && !source.cave_open?,"invalid fresh native prestate")
    check(BlueRegions.award(state,"KALOS","BUG") && BlueKalosPostViola.r04_open?,"prior Viola checkpoint rejected")
    flags.merge!("sycamore_won"=>true,"sycamore_partner"=>"BULBASAUR","r07_snorlax_result"=>"defeated")
    check(BlueKalosCamphrier.r05_open? && BlueKalosRouteSeven.bridge_open?,"prior R05/R07 checkpoint rejected")
    WINS.each { |key| flags[key]=true }
    flags["glittering_fossil"]="JAWFOSSIL"
    check(BlueKalosCyllage.coast_open? && !BlueKalosCyllageField.route_open?,"wrong prior coast state")
    check(BlueRegions.award(state,"KALOS","CLIFF") && BlueKalosCyllageField.route_open? &&
      !BlueKalosGeosenge.geo_open?,"prior Grant checkpoint unexpectedly opened R10 north")
    flare=BlueKalosGeosenge::FLARE_KEYS
    flare.each { |key| flags[key]=true } # Previously proven in Windows 46694665934.
    flags["geosenge_korrina_won"]=true # Previously proven in Windows 46696878786.
    won=source::R11_DUO_WON
    check(BlueKalosGeosenge.r11_open? && source.flags.equal?(flags) && !source.cave_open? &&
      !flags.key?(won),"prior R11 arrival opened Reflection before this phase")
    trace("ONLY_PREVIOUSLY_PROVEN_R11_ARRIVAL_SEEDED")
    %w[trainer_types trainers].each do |kind|
      paths=Dir.glob("PBS/#{kind}{,_*}.txt").select { |p| File.file?(p) && !File.symlink?(p) }.sort
      check(paths.include?("PBS/#{kind}.txt") && paths.include?("PBS/#{kind}_kalos_reflection.txt"),"native double sources missing")
      Compiler.send("compile_#{kind}",*paths)
    end
    mons=GameData::Trainer.get(*SOURCE).pokemon
    compiled=mons.map { |p| p.values_at(:species,:level,:gender) }
    check(compiled==RAW,"wrong compiled authored Frank & Sly roster #{compiled.inspect}")
    $player.party.clear
    lead,second=Array.new(2) do
      mon=Pokemon.new(:MEWTWO,100)
      ATTACKS.values.each { |move| mon.learn_move(move) }
      check(ATTACKS.values.all? { |move| mon.hasMove?(move) },"bad native attack input setup")
      mon
    end
    $player.party<<lead
    check(lead!=second && $PokemonGlobal.partner.nil? && $game_temp.battle_rules.empty? &&
      !BattleCreationHelperMethods.skip_battle?,"invalid native battle preflight")
    native_badges=$player.badges.dup
    achievements=Marshal.dump(state["achievements"])
    bag=Marshal.dump($bag)
    TrainerBattle.singleton_class.prepend(LoaderWitness)
    BattleCreationHelperMethods.singleton_class.prepend(SceneWitness)
    marker=source::READY_FILE
    check(!File.exist?(marker) && !File.symlink?(marker),"detached readiness preseeded")
    $map_factory.setup(road)
    $game_player.moveto(1,14)
    scene,old=Scene_Map.new,$scene
    arrived=visits=0
    begin
      $scene=scene
      scene.send(:createSpritesets)
      rows.each do |op,row|
        check(at==row[0,3] && $player.badges==native_badges &&
          $PokemonGlobal.partner.nil? && $game_temp.battle_rules.empty?,"route state or unrelated progression changed")
        @mode=op
        case op
        when "W"
          walk(scene,*row)
        when "D"
          check(!source.cave_open? && !source.ready?,"wrong locked Reflection precondition")
          deny(scene,row,source)
          check(!source.cave_open? && visits==0,"Reflection unlocked before double")
          File.open(marker,"wx") { |f| f.write(source::READY_VALUE) }
          check(source.ready? && !source.cave_open?,"isolated QA eligibility opened cave without double")
          trace("NATIVE_REFLECTION_GATE_DENIES_WITHOUT_DUO_WIN")
        when "N"
          check($player.able_pokemon_count==1,"ready party already contains second Pokémon")
          before=source.qa_messages.length
          native_action(scene,row)
          check(source.qa_messages.length==before+2 && CONFIRMS.empty? && LOADED.empty? &&
            OUTCOMES.empty? && !flags.key?(won) && !source.cave_open?,"one native fighter incorrectly allowed")
          $player.party<<second
          check($player.able_pokemon_count==2,"two player-owned allies required")
          trace("FRANK_SLY_NATIVE_REFUSAL_WITH_ONE_ABLE_PARTY_MEMBER")
        when "C"
          native_action(scene,row)
          check(CONFIRMS==["C"] && LOADED.empty? && OUTCOMES.empty? && !flags.key?(won) &&
            !source.cave_open?,"declining native contact unexpectedly started battle or opened cave")
          trace("FRANK_SLY_DECLINE_DID_NOT_OPEN_CAVE")
        when "F"
          e=event(row,0)
          check(e.name=="KALOS_R11_CAVE_SIGN" && e.id==1303 && !source.cave_open?,"not the original Frank & Sly event")
          native_action(scene,row,120)
          outcome=OUTCOMES.last
          check(CONFIRMS==%w[C F] && LOADED.length==1 && OUTCOMES.length==1 && outcome[0,2]==[1,1] &&
            outcome[2]>=2 && outcome[3]==[0,0] && flags[won]==true && source.cave_open? &&
            Marshal.dump(state["achievements"])==achievements && Marshal.dump($bag)==bag,
            "native double did not unlock only the cave or changed badges/items")
          trace("FRANK_SLY_TWO_REAL_KOS_EXACT_NATIVE_FLAG")
        when "R"
          count=source.qa_messages.length
          native_action(scene,row)
          check(LOADED.length==1 && OUTCOMES.length==1 && CONFIRMS==%w[C F] &&
            source.qa_messages.length==count+1 && source.cave_open?,"repeat original duo unexpectedly battled")
          trace("FRANK_SLY_REPEAT_NO_REMATCH")
        when "T"
          check(source.cave_open? && OUTCOMES.length==1,"transfer before original double victory")
          transfer(scene,row)
          visits+=1
          trace(visits==1 ? "REFLECTION_ECHO_GALLERY_SOUTH_3_21_NATIVE_ENTRY" : "R11_EAST_29_9_NATIVE_RETURN")
        when "A"
          check(visits==1 && at==[cave,13,12] && source.cave_open?,"original Echo Arch not reached")
          arrived+=1
          trace("REFLECTION_ECHO_ARCH_13_12_WALKED_PHYSICALLY")
        end
      end
    ensure
      @mode=nil
      File.delete(marker) if File.file?(marker) && !File.symlink?(marker)
      scene.send(:disposeSpritesets)
      $scene=old
    end
    check(visits==2 && arrived==1 && at==[road,1,14] && !source.ready? &&
      !source.cave_open? && Marshal.dump(state["achievements"])==achievements && Marshal.dump($bag)==bag &&
      $player.party==[lead,second] && flags.keys.sort==(PRIOR+WINS+flare+["geosenge_korrina_won",won]).sort,
      "wrong native return, cleanup or unrelated regional progression")
    File.write(File.join(root,"native-proof.txt"),MARKER)
  end

  def self.deny(scene,row,npc)
    map,x,y,_id,d,*_=row
    e=event(row,1)
    messages=npc.qa_messages.length
    $game_map.events.each_value(&:clear_starting)
    $game_player.move_generic(d,true)
    due=System.uptime+4
    until e.starting || System.uptime>=due
      break unless $game_player.moving? || $game_player.jumping?
      Graphics.update
      $game_player.update
    end
    check(e.starting,"failed to step onto the authored authored cave gate")
    due=System.uptime+8
    loop do
      frame(scene)
      check(at[0]==map,"cave unlocked before Frank & Sly")
      break if npc.qa_messages.length==messages+1 && !e.starting &&
        !$game_system.map_interpreter.running? && !$game_player.moving?
      check(System.uptime<due,"north gate refusal did not finish")
    end
    unless at==[map,x,y]
      dx,dy=DIR.fetch(d)
      check(at==[map,x+dx,y+dy],"gate refusal moved past trigger")
      walk(scene,map,x+dx,y+dy,{2=>8,4=>6,6=>4,8=>2}.fetch(d))
    end
  end

  DIR={2=>[0,1],4=>[-1,0],6=>[1,0],8=>[0,-1]}.freeze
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
  def self.native_action(scene,row,seconds=8)
    e=event(row,0)
    $game_player.turn_generic(row[4])
    check($game_player.check_event_trigger_there([0]) && e.starting,"native NPC action did not start")
    due=System.uptime+seconds
    loop do
      frame(scene)
      break if !e.starting && !$game_system.map_interpreter.running?
      check(System.uptime<due,"NPC action did not return")
    end
    check(at==row[0,3],"NPC action moved player")
  end
  def self.transfer(scene,row)
    _map,x,y,_id,d,dest,tx,ty,facing=row
    e=event(row,1)
    $game_map.events.each_value(&:clear_starting)
    $game_player.move_generic(d,true)
    due=System.uptime+4
    until e.starting || System.uptime>=due
      break unless $game_player.moving? || $game_player.jumping?
      Graphics.update
      $game_player.update
    end
    check(e.starting,"did not step on native author portal at #{x},#{y}")
    due=System.uptime+8
    loop do
      frame(scene)
      break if at==[dest,tx,ty] && $game_player.direction==facing &&
        !$game_player.moving? && !$game_player.jumping?
      check(System.uptime<due,"native author transition did not settle")
    end
  end
end
