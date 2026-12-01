# Native story fight only: no Shalour Gym badge, Mega Ring, or Reflection opening.
module KalosKorrinaWindowsProof
  MARKER="KALOS_WINDOWS_KORRINA_NATIVE_OK:TWO_LUCARIO_NO_BADGE_NO_MEGA_R11_ROUNDTRIP"
  COUNTS={"W"=>116,"T"=>2,"D"=>1,"N"=>1,"F"=>1,"R"=>1,"S"=>1}.freeze
  ARITY={"W"=>4,"T"=>9,"D"=>9,"N"=>5,"F"=>5,"R"=>5,"S"=>5}.freeze
  WINS=%w[glittering_flare_entrance glittering_flare_lower glittering_flare_pair].freeze
  PRIOR=%w[sycamore_won sycamore_partner r07_snorlax_result glittering_fossil].freeze
  SOURCE=[:BLUE_KALOS_KORRINA_ROUTE,"Korrina",0].freeze
  MOVES=%i[SWORDSDANCE POWERUPPUNCH METALSOUND FEINT].freeze
  RAW=[[:LUCARIO,25,0,0,MOVES],[:LUCARIO,25,0,0,MOVES]].freeze
  LOADED=[]
  OUTCOMES=[]

  def self.check(ok,msg); raise "Kalos Korrina Windows QA: #{msg}" unless ok; end
  def self.at; [$game_map.map_id,$game_player.x,$game_player.y]; end
  def self.trace(s); File.open(@trace,"a") { |f| f.puts(s) }; end
  def self.mode; @mode; end
  def self.party_rows(foes)
    foes.map { |p| [p.species,p.level,p.gender,p.ability_index,p.moves.map(&:id)] }
  end

  module LoaderWitness
    def generate_foes(*args)
      stage=KalosKorrinaWindowsProof.mode
      return super unless stage
      KalosKorrinaWindowsProof.check(stage=="F" && LOADED.empty?,"unexpected or repeated Korrina fight")
      teams,_items,party,_starts=result=super
      identity=teams.map { |tr| [tr.trainer_type,tr.name,tr.version] }
      raw=KalosKorrinaWindowsProof.party_rows(party.compact)
      LOADED<<[identity,raw]
      KalosKorrinaWindowsProof.trace("KORRINA_NATIVE_LOAD #{LOADED.last.inspect}")
      KalosKorrinaWindowsProof.check(identity==[SOURCE] && raw==RAW,
        "native loader did not select exact authored two-Lucario roster")
      result
    end
  end

  module SceneWitness
    def create_battle_scene
      scene=super
      stage=KalosKorrinaWindowsProof.mode
      return scene unless stage
      KalosKorrinaWindowsProof.check(stage=="F" && scene.is_a?(Battle::Scene) &&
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
      KalosKorrinaWindowsProof.trace("KORRINA_LIVE #{@foes.map { |p| [p.species,p.level,p.hp] }.inspect}")
      KalosKorrinaWindowsProof.check(battle.decision==0 && battle.singleBattle? &&
        KalosKorrinaWindowsProof.party_rows(@foes)==RAW && @foes.uniq.length==2 &&
        @foes.all? { |p| p.hp>0 && !p.mega? } && !battle.pbHasMegaRing?(0) && !battle.pbHasMegaRing?(1) &&
        $PokemonGlobal.partner.nil?,"wrong living native Korrina roster or early Mega battle")
    end
    def pbCommandMenu(idx,*)
      KalosKorrinaWindowsProof.check(@battle.pbOwnedByPlayer?(idx),"automated command affects opponent")
      0
    end
    def pbDisplayPausedMessage(text,&block); pbDisplayMessage(text,false,&block); end
    def pbDisplayConfirmMessage(*); false; end
    def pbShowCommands(*); raise "Unmodeled native Korrina battle UI"; end
    def pbFightMenu(idx,*)
      foe=@foes.find { |p| p.hp>0 }
      pick=@battle.battlers[idx].moves.index { |m| m && m.id==:EARTHQUAKE }
      KalosKorrinaWindowsProof.check(foe && pick && (@actions+=1)<=12 && yield(pick),
        "native Korrina battle command rejected")
    end
    def pbEndBattle(result)
      OUTCOMES<<[result,@battle.decision,@actions,@foes.map(&:hp),
                 !@battle.pbHasMegaRing?(0) && !@battle.pbHasMegaRing?(1) && @foes.none?(&:mega?)]
      KalosKorrinaWindowsProof.trace("KORRINA_NATIVE_END #{OUTCOMES.last.inspect}")
      super
    end
  end

  def self.run
    work=File.realpath(ENV.fetch("RUNNER_TEMP"))
    root=File.realpath(ENV.fetch("KALOS_WINDOWS_KORRINA_RESULT"))
    game=File.realpath(Dir.pwd)
    check(ENV.fetch("GITHUB_ACTIONS")=="true" && ENV.fetch("RUNNER_ENVIRONMENT")=="github-hosted" &&
      root==File.join(work,"Kalos-Windows-QA-result") && game==File.join(work,"Kalos-Windows-Stock") &&
      !defined?(BlueKalosGeosenge) && !defined?(BlueRegions),"new standalone Windows QA only")
    @trace=File.join(root,"stages.txt")
    trace("STOCK_WINDOWS_BOOT_GAME_SETUP_COMPLETE")
    id_rows=File.readlines("Data/korrina-windows-ids.txt",chomp:true).map do |line|
      key,id,*extra=line.split(",")
      check(key.match?(/\A[A-Z0-9_]+\z/) && id.match?(/\A[1-9][0-9]{0,2}\z/) && extra.empty?,"bad fixture alias")
      [key,Integer(id,10)]
    end
    ids=id_rows.to_h
    check(id_rows.length==2 && ids.keys.sort==%w[GEOSENGE R11] && ids.values.uniq.length==2,
      "not exactly two ephemeral authored maps")
    town,road=ids.values_at("GEOSENGE","R11")
    rows=File.readlines("Data/korrina-windows-steps.txt",chomp:true).map do |line|
      op,*row=line.split(",")
      check(row.length==ARITY[op],"malformed native itinerary")
      [op,row.map { |s| Integer(s,10) }]
    end
    enters=[town,31,12,3,6,road,1,14,6]
    battle=[town,25,12,1302,8]
    check(rows.reject { |op,_| op=="W" }==[
      ["D",enters],["N",battle],["F",battle],["R",battle],["T",enters],
      ["S",[road,23,9,1303,6]],["T",[road,1,14,1,4,town,31,12,4]]] &&
      COUNTS.all? { |op,n| rows.count { |k,_| k==op }==n },"wrong authored Geosenge-to-R11 chain")
    %w[RegionsData.rb Regions.rb KalosOpeningStory.rb KalosPostViola.rb KalosCamphrier.rb
       KalosRouteSeven.rb KalosConnecting.rb KalosAmbrette.rb KalosGlittering.rb
       KalosCyllage.rb KalosCyllageField.rb KalosGeosenge.rb].each { |file| load File.join(game,"Data",file) }
    source=BlueKalosGeosenge
    source.singleton_class.attr_accessor :qa_messages
    source.qa_messages=[]
    def source.pbMessage(text,*); qa_messages<<text; nil; end
    Game.start_new
    check(!Input.press?(Input::CTRL),"cannot bypass native passability or combat")
    $game_system.encounter_disabled=true
    check($PokemonGlobal.blue_regions.nil?,"region already initialized")
    state=$PokemonGlobal.blue_regions=BlueRegions.new_state("KALOS")
    flags=BlueKalosOpening.flags
    check(flags.empty? && !source.ready? && !source.geo_open? && !source.r11_open?,"invalid fresh native prestate")
    check(BlueRegions.award(state,"KALOS","BUG") && BlueKalosPostViola.r04_open?,"prior Viola checkpoint rejected")
    flags.merge!("sycamore_won"=>true,"sycamore_partner"=>"BULBASAUR","r07_snorlax_result"=>"defeated")
    check(BlueKalosCamphrier.r05_open? && BlueKalosRouteSeven.bridge_open?,"prior R05/R07 checkpoint rejected")
    WINS.each { |key| flags[key]=true }
    flags["glittering_fossil"]="JAWFOSSIL"
    check(BlueKalosCyllage.coast_open? && !BlueKalosCyllageField.route_open?,"wrong prior coast state")
    check(BlueRegions.award(state,"KALOS","CLIFF") && BlueKalosCyllageField.route_open? &&
      source.flags.equal?(flags) && !source.geo_open?,"prior Grant checkpoint unexpectedly opened R10 north")
    source::FLARE_KEYS.each { |key| flags[key]=true } # Previously proven native in run 46694665934.
    check(source.geo_open? && !source.r11_open? && !flags.key?("geosenge_korrina_won"),
      "reproducing exact Geosenge arrival opened R11 without Korrina")
    trace("PREVIOUSLY_PROVEN_FLARE_AND_GEOSENGE_CHECKPOINT_ONLY")
    %w[trainer_types trainers].each do |kind|
      paths=Dir.glob("PBS/#{kind}{,_*}.txt").select { |p| File.file?(p) && !File.symlink?(p) }.sort
      check(paths.include?("PBS/#{kind}.txt") && paths.include?("PBS/#{kind}_kalos_geosenge.txt"),"native Korrina sources missing")
      Compiler.send("compile_#{kind}",*paths)
    end
    mons=GameData::Trainer.get(*SOURCE).pokemon
    compiled=mons.map { |p| p.values_at(:species,:level,:gender,:ability_index,:moves) }
    check(compiled==RAW,"wrong compiled authored two-Lucario roster #{compiled.inspect}")
    $player.party.clear
    lead=Pokemon.new(:GARCHOMP,100)
    lead.learn_move(:EARTHQUAKE)
    $player.party<<lead
    check(lead.hasMove?(:EARTHQUAKE) && $PokemonGlobal.partner.nil? && $game_temp.battle_rules.empty? &&
      !BattleCreationHelperMethods.skip_battle?,"invalid native battle preflight")
    native_badges=$player.badges.dup
    achievements=Marshal.dump(state["achievements"])
    bag=Marshal.dump($bag)
    TrainerBattle.singleton_class.prepend(LoaderWitness)
    BattleCreationHelperMethods.singleton_class.prepend(SceneWitness)
    marker=source::READY_FILE
    check(!File.exist?(marker) && !File.symlink?(marker),"detached readiness preseeded")
    $map_factory.setup(town)
    $game_player.moveto(15,21)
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
          check(!source.r11_open? && !source.ready?,"wrong locked east-gate precondition")
          deny(scene,row,source)
          check(!source.r11_open? && visits==0,"east gate unlocked without Korrina")
          trace("GEOSENGE_EAST_NATIVE_REFUSAL_BEFORE_KORRINA")
        when "N"
          native_action(scene,row)
          check(LOADED.empty? && OUTCOMES.empty? && !flags.key?("geosenge_korrina_won"),
            "unready Korrina allowed native battle")
          File.open(marker,"wx") { |f| f.write(source::READY_VALUE) }
          check(source.ready? && !source.r11_open?,"isolated combat eligibility opened future gate")
        when "F"
          e=event(row,0)
          check(e.id==1302 && e.name=="KALOS_KORRINA_GEOSENGE" && !source.r11_open?,"wrong Korrina state")
          native_action(scene,row,120)
          outcome=OUTCOMES.last
          check(LOADED.length==1 && OUTCOMES.length==1 && outcome[0,2]==[1,1] &&
            outcome[2]>=2 && outcome[3..]==[[0,0],true] && flags["geosenge_korrina_won"]==true &&
            source.r11_open? && Marshal.dump(state["achievements"])==achievements && Marshal.dump($bag)==bag,
            "native KOs did not unlock only east route, or unrelated badge/item was granted")
          trace("TWO_REAL_LUCARIO_KOS_NO_BADGE_OR_MEGA_AWARD")
        when "R"
          count=source.qa_messages.length
          native_action(scene,row)
          check(LOADED.length==1 && OUTCOMES.length==1 && source.qa_messages.length==count+1 &&
            source.r11_open?,"Korrina repeat did not use native already-defeated dialogue")
          trace("KORRINA_REPEAT_NO_NATIVE_REMATCH")
        when "T"
          check(source.r11_open? && OUTCOMES.length==1,"future transfer before original native victory")
          transfer(scene,row)
          visits+=1
          trace(visits==1 ? "ROUTE_11_WEST_1_14_REACHED_PHYSICALLY" : "GEOSENGE_EAST_31_12_NATIVE_RETURN")
        when "S"
          e=event(row,0)
          before=source.qa_messages.length
          check(e.name=="KALOS_R11_CAVE_SIGN","wrong original R11 lookout sign")
          native_action(scene,row)
          check(source.qa_messages.length==before+1 && source.r11_open?,"R11 sign did not respond as authored")
          arrived+=1
          trace("R11_SIGN_NATIVE_DIALOGUE_WITNESSED_NO_REFLECTION_MAP")
        end
      end
    ensure
      @mode=nil
      File.delete(marker) if File.file?(marker) && !File.symlink?(marker)
      scene.send(:disposeSpritesets)
      $scene=old
    end
    check(visits==2 && arrived==1 && at==[town,15,21] && !source.ready? && source.r11_open? &&
      Marshal.dump(state["achievements"])==achievements && Marshal.dump($bag)==bag && $player.party==[lead] &&
      flags.keys.sort==(PRIOR+WINS+source::FLARE_KEYS+["geosenge_korrina_won"]).sort,
      "wrong return or unrelated regional progression")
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
    check(e.starting,"failed to step onto the authored authored eastern gate")
    due=System.uptime+8
    loop do
      frame(scene)
      check(at[0]==map,"east gate unlocked before Korrina")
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
