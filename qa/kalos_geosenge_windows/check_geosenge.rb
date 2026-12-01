# Disposable Windows only. Native PBS trainer definitions, real KOs and portal transfer.
module KalosGeosengeWindowsProof
  MARKER="KALOS_WINDOWS_GEOSENGE_NATIVE_OK:THREE_FLARE_WINS_GATE_DENIES_TWO_NATIVE_ROUNDTRIP"
  COUNTS={"W"=>108,"T"=>2,"D"=>1,"N"=>1,"F"=>3,"R"=>1,"S"=>1}.freeze
  ARITY={"W"=>4,"T"=>9,"D"=>9,"N"=>5,"F"=>5,"R"=>5,"S"=>5}.freeze
  WINS=%w[glittering_flare_entrance glittering_flare_lower glittering_flare_pair].freeze
  PRIOR=%w[sycamore_won sycamore_partner r07_snorlax_result glittering_fossil].freeze
  SOURCES=[[:BLUE_KALOS_R10_FLARE_M,"Recruta",1],
           [:BLUE_KALOS_R10_FLARE_F,"Recruta",2],[:BLUE_KALOS_R10_FLARE_F,"Recruta",3]].freeze
  RAW=[[[:HOUNDOUR,21],[:GOLBAT,23]],[[:ELECTRIKE,23],[:CROAGUNK,21]],[[:GULPIN,24]]].freeze
  GENDERS=[[0,0],[1,1],[1]].freeze
  LOADED=[]
  OUTCOMES=[]

  def self.check(ok,msg); raise "Kalos Geosenge Windows QA: #{msg}" unless ok; end
  def self.at; [$game_map.map_id,$game_player.x,$game_player.y]; end
  def self.trace(s); File.open(@trace,"a") { |f| f.puts(s) }; end
  def self.candidate; @candidate; end
  def self.mode; @mode; end

  module LoaderWitness
    def generate_foes(*args)
      stage=KalosGeosengeWindowsProof.mode
      return super unless stage
      slot=KalosGeosengeWindowsProof.candidate
      KalosGeosengeWindowsProof.check(stage=="F" && slot==LOADED.length,
        "unexpected or repeated Flare fight")
      teams,_items,party,_starts=result=super
      identity=teams.map { |tr| [tr.trainer_type,tr.name,tr.version] }
      raw=party.compact.map { |p| [p.species,p.level] }
      LOADED<<[identity,raw]
      KalosGeosengeWindowsProof.trace("FLARE_NATIVE_LOAD #{slot+1}: #{LOADED.last.inspect}")
      KalosGeosengeWindowsProof.check(identity==[SOURCES.fetch(slot)] && raw==RAW.fetch(slot),
        "native loader did not select exact authored Flare roster")
      result
    end
  end

  module SceneWitness
    def create_battle_scene
      scene=super
      stage=KalosGeosengeWindowsProof.mode
      return scene unless stage
      KalosGeosengeWindowsProof.check(stage=="F" && scene.is_a?(Battle::Scene) &&
        %i[pbUpdateSubstituteSprite pbAnimateSubstitute pbForceEndSpeech].all? { |m| scene.respond_to?(m,true) },
        "actual stock battle scene missing")
      scene.extend(NativeInputs)
    end
  end

  module NativeInputs
    def pbStartBattle(battle)
      super
      @flare_foes=battle.pbParty(1).compact
      @flare_actions=0
      expected=RAW.fetch(KalosGeosengeWindowsProof.candidate)
      KalosGeosengeWindowsProof.trace("FLARE_LIVE #{@flare_foes.map { |p| [p.species,p.level,p.hp] }.inspect}")
      KalosGeosengeWindowsProof.check(battle.decision==0 && battle.singleBattle? &&
        @flare_foes.map { |p| [p.species,p.level] }==expected &&
        @flare_foes.all? { |p| p.hp>0 } && $PokemonGlobal.partner.nil?,"wrong living native Flare foes")
    end
    def pbCommandMenu(idx,*)
      KalosGeosengeWindowsProof.check(@battle.pbOwnedByPlayer?(idx),"automated command affects opponent")
      0
    end
    def pbDisplayPausedMessage(text,&block); pbDisplayMessage(text,false,&block); end
    def pbDisplayConfirmMessage(*); false; end
    def pbShowCommands(*); raise "Unmodeled native Flare battle UI"; end
    def pbFightMenu(idx,*)
      foe=@flare_foes.find { |p| p.hp>0 }
      type=(foe&.species==:HOUNDOUR ? :AURASPHERE : :PSYSTRIKE)
      pick=@battle.battlers[idx].moves.index { |m| m && m.id==type }
      KalosGeosengeWindowsProof.check(foe && pick && (@flare_actions+=1)<=12 && yield(pick),
        "native Flare battle command rejected")
    end
    def pbEndBattle(result)
      OUTCOMES<<[result,@battle.decision,@flare_actions,@flare_foes.map(&:hp)]
      KalosGeosengeWindowsProof.trace("FLARE_NATIVE_END #{OUTCOMES.last.inspect}")
      super
    end
  end

  def self.run
    work=File.realpath(ENV.fetch("RUNNER_TEMP"))
    root=File.realpath(ENV.fetch("KALOS_WINDOWS_GEOSENGE_RESULT"))
    game=File.realpath(Dir.pwd)
    check(ENV.fetch("GITHUB_ACTIONS")=="true" && ENV.fetch("RUNNER_ENVIRONMENT")=="github-hosted" &&
      root==File.join(work,"Kalos-Windows-QA-result") && game==File.join(work,"Kalos-Windows-Stock") &&
      !defined?(BlueKalosGeosenge) && !defined?(BlueRegions),"new standalone Windows QA only")
    @trace=File.join(root,"stages.txt")
    trace("STOCK_WINDOWS_BOOT_GAME_SETUP_COMPLETE")
    id_rows=File.readlines("Data/geosenge-windows-ids.txt",chomp:true).map do |line|
      key,id,*extra=line.split(",")
      check(key.match?(/\A[A-Z0-9_]+\z/) && id.match?(/\A[1-9][0-9]{0,2}\z/) && extra.empty?,"bad fixture alias")
      [key,Integer(id,10)]
    end
    ids=id_rows.to_h
    check(id_rows.length==2 && ids.keys.sort==%w[GEOSENGE R10] && ids.values.uniq.length==2,
      "not exactly two ephemeral authored maps")
    road,town=ids.values_at("R10","GEOSENGE")
    rows=File.readlines("Data/geosenge-windows-steps.txt",chomp:true).map do |line|
      op,*row=line.split(",")
      check(row.length==ARITY[op],"malformed native itinerary")
      [op,row.map { |s| Integer(s,10) }]
    end
    enters=[road,17,1,2,8,town,15,21,8]
    check(rows.reject { |op,_| op=="W" }==[
      ["N",[road,16,20,1301,8]],["F",[road,16,20,1301,8]],["F",[road,14,11,1302,4]],["D",enters],
      ["F",[road,17,6,1303,6]],["R",[road,17,6,1303,6]],["T",enters],
      ["S",[town,9,6,1301,8]],["T",[town,15,21,2,2,road,17,1,2]]] &&
      COUNTS.all? { |op,n| rows.count { |k,_| k==op }==n },"wrong authored R10-to-Geosenge chain")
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
      source.flags.equal?(flags) && !source.geo_open? &&
      source::FLARE_KEYS.none? { |key| flags.key?(key) },"prior Grant checkpoint unexpectedly opened R10 north")
    trace("ONLY_PREVIOUSLY_PROVEN_PORTION_SEEDED_NO_R10_FLARE_RESULTS")
    %w[trainer_types trainers].each do |kind|
      paths=Dir.glob("PBS/#{kind}{,_*}.txt").select { |p| File.file?(p) && !File.symlink?(p) }.sort
      check(paths.include?("PBS/#{kind}.txt") && paths.include?("PBS/#{kind}_kalos_geosenge.txt"),"native Flare sources missing")
      Compiler.send("compile_#{kind}",*paths)
    end
    SOURCES.each_with_index do |identity,i|
      mons=GameData::Trainer.get(*identity).pokemon
      check(mons.map { |p| [p[:species],p[:level]] }==RAW.fetch(i) &&
        mons.map { |p| p[:gender] }==GENDERS.fetch(i),"wrong compiled authored roster #{identity.inspect}: #{mons.inspect}")
    end
    $player.party.clear
    lead=Pokemon.new(:MEWTWO,100)
    lead.learn_move(:PSYSTRIKE)
    lead.learn_move(:AURASPHERE)
    $player.party<<lead
    check(lead.hasMove?(:PSYSTRIKE) && lead.hasMove?(:AURASPHERE) &&
      $PokemonGlobal.partner.nil? && $game_temp.battle_rules.empty? &&
      !BattleCreationHelperMethods.skip_battle?,"invalid native battle preflight")
    native_badges=$player.badges.dup
    TrainerBattle.singleton_class.prepend(LoaderWitness)
    BattleCreationHelperMethods.singleton_class.prepend(SceneWitness)
    marker=source::READY_FILE
    check(!File.exist?(marker) && !File.symlink?(marker),"detached readiness preseeded")
    $map_factory.setup(road)
    $game_player.moveto(16,25)
    scene,old=Scene_Map.new,$scene
    arrived=visits=0
    wins=0
    begin
      $scene=scene
      scene.send(:createSpritesets)
      rows.each do |op,row|
        check(at==row[0,3] && $player.badges==native_badges && !source.r11_open? &&
          !flags.key?("r10_boulder_moved") && !flags.key?("geosenge_korrina_won") &&
          !$bag.has?(:HM04) && !$bag.has?(:TM73) &&
          $PokemonGlobal.partner.nil? && $game_temp.battle_rules.empty?,"route state or unrelated progression changed")
        @mode=op
        case op
        when "W"
          walk(scene,*row)
        when "N"
          native_action(scene,row)
          check(LOADED.empty? && OUTCOMES.empty? &&
            source::FLARE_KEYS.none? { |key| flags.key?(key) },"unready Flare allowed native combat")
          File.open(marker,"wx") { |f| f.write(source::READY_VALUE) }
          check(source.ready? && !source.geo_open?,"isolated fight eligibility opened future gate")
          trace("AUTHORED_EVENT_REFUSES_BATTLE_BEFORE_LOCAL_SETUP")
        when "F"
          @candidate=wins
          name="KALOS_R10_FLARE_#{wins+1}"
          e=event(row,0)
          check(e.name==name && !source.geo_open? && !flags.key?(source::FLARE_KEYS[wins]),"wrong native recruiter #{name}")
          native_action(scene,row,120)
          wins+=1
          outcome=OUTCOMES.last
          known=source::FLARE_KEYS.select { |key| flags.key?(key) }
          check(LOADED.length==wins && OUTCOMES.length==wins && outcome[0,2]==[1,1] &&
            outcome[2]>=RAW.fetch(wins-1).length && outcome[3]==[0]*RAW.fetch(wins-1).length &&
            known==source::FLARE_KEYS.first(wins) && known.all? { |key| flags[key]==true } &&
            source.geo_open? == (wins==3),"native KOs did not produce exactly this isolated Flare result")
        when "D"
          check(wins==2 && !source.geo_open?,"wrong exact two-win precondition")
          deny(scene,row,source)
          check(!source.geo_open? && visits==0,"two wins opened the gate")
          trace("R10_NORTH_DENIED_AFTER_EXACT_TWO_ACTUAL_WINS")
        when "R"
          native_action(scene,row)
          check(LOADED.length==3 && OUTCOMES.length==3 && source.geo_open?,"third recruit rematched unexpectedly")
          trace("THIRD_FLARE_REPEAT_NO_NATIVE_REMATCH")
        when "T"
          check(wins==3 && source.geo_open?,"future transfer without all three native wins")
          transfer(scene,row)
          visits+=1
          trace(visits==1 ? "GEOSENGE_SOUTH_15_21_REACHED_PHYSICALLY" : "R10_NORTH_17_1_NATIVE_RETURN")
        when "S"
          e=event(row,0)
          before=source.qa_messages.length
          check(e.name=="KALOS_GEOSENGE_SCOUT","wrong town NPC")
          native_action(scene,row)
          check(source.qa_messages.length==before+2 && source.geo_open? && !source.r11_open?,
            "town Scout did not respond as authored or unlocked more content")
          arrived+=1
          trace("GEOSENGE_SCOUT_NATIVE_DIALOGUE_WITNESSED_NO_R11_UNLOCK")
        end
      end
    ensure
      @mode=nil
      File.delete(marker) if File.file?(marker) && !File.symlink?(marker)
      scene.send(:disposeSpritesets)
      $scene=old
    end
    check(visits==2 && arrived==1 && at==[road,16,25] && wins==3 && !source.ready? &&
      BlueRegions.local_achievements(state,"KALOS")==["BUG","CLIFF"] && $player.party==[lead] &&
      flags.keys.sort==(PRIOR+WINS+source::FLARE_KEYS).sort,"wrong return or unrelated regional progression")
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
    check(e.starting,"failed to step onto the authored authored northern gate")
    due=System.uptime+8
    loop do
      frame(scene)
      check(at[0]==map,"native Flare gate unlocked after two wins")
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
