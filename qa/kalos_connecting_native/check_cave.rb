# Physical tunnel QA only; no source fixes, real player saves, or new routes.
module KalosConnectingWindowsProof
  MARKER="KALOS_CONNECTING_NATIVE_OK:R07_CAVE_UPPER_R08_ROUNDTRIP_SCIENTIST_CHECKPOINT_PRESERVED"
  COUNTS={"W"=>156,"T"=>4,"A"=>4,"B"=>1}.freeze
  ARITY={"W"=>4,"T"=>9,"A"=>5,"B"=>4}.freeze
  DIR={2=>[0,1],4=>[-1,0],6=>[1,0],8=>[0,-1]}.freeze
  MAPS=%w[CAVERNA_CONEXAO R08_ALTA CAVERNA_CONEXAO R07_OESTE].freeze

  def self.check(ok,msg); raise "Kalos Connecting Cave QA: #{msg}" unless ok; end
  def self.at; [$game_map.map_id,$game_player.x,$game_player.y]; end
  def self.trace(s); File.open(@trace,"a") { |f| f.puts(s) }; end

  def self.run
    root=File.realpath(ENV.fetch("KALOS_CONNECTING_OVERLAY"))
    check(File.basename(root)=="kalos-connecting-native-overlay" && !defined?(BlueKalosConnecting),"detached profile required")
    @trace=File.join(root,"stages.txt")
    trace("BOOT")
    manifest=BlueSinnohQA.parse_json(File.binread(File.join(root,"manifest.qa.json")))
    ids=manifest.fetch("ids")
    check(ids.length==24 && ids.values.uniq.length==24 && manifest["transfers"]==MAPS &&
      manifest["walk"]==COUNTS && manifest["start"]==[ids["R07_OESTE"],35,11],"wrong native tunnel manifest")
    rows=File.readlines(File.join(root,"steps.txt"),chomp:true).map do |line|
      op,*r=line.split(",")
      check(r.length==ARITY[op],"malformed tunnel itinerary")
      [op,r.map { |s| Integer(s,10) }]
    end
    check(ARITY.keys.all? { |key| rows.count { |op,_| op==key }==COUNTS[key] } &&
      rows.select { |op,_| op=="T" }.map { |_,r| r[5] }==MAPS.map { |key| ids.fetch(key) },"wrong planned 4 transfers")
    %w[KalosOpeningStory.rb KalosPostViola.rb KalosCamphrier.rb KalosRouteSeven.rb KalosConnecting.rb].each do |p|
      load File.join(root,p)
    end
    BlueKalosConnecting.singleton_class.attr_accessor :fixture_messages,:fixture_accept,:fixture_prompts
    BlueKalosConnecting.fixture_messages=[]
    BlueKalosConnecting.fixture_prompts=[]
    def BlueKalosConnecting.pbMessage(text,*); fixture_messages<<text; nil; end
    def BlueKalosConnecting.pbConfirmMessage(text,*); fixture_prompts<<text; fixture_accept; end
    SaveData.initialize_bootup_values
    check(BlueRegionStart.request_initial("DECADES"),"neutral official base didn't start")
    Game.start_new
    check(!Input.press?(Input::CTRL),"cannot bypass passability or games")
    $game_system.encounter_disabled=true
    state=BlueRegions.new_state("KALOS")
    $PokemonGlobal.blue_regions=state
    check(BlueRegions.award(state,"KALOS","BUG"),"previous BUG proof unavailable")
    flags=BlueKalosOpening.flags
    flags.merge!("sycamore_won"=>true,"sycamore_partner"=>"BULBASAUR","shabboneau_briefed"=>true,
                 "palace_flute_loan"=>true,"r07_snorlax_result"=>"defeated")
    check(BlueKalosRouteSeven.bridge_open? && BlueKalosConnecting.flags.equal?(flags) &&
      !BlueKalosConnecting.ready?,"wrong scoped prerequisite or Château active")
    $player.party.clear
    mon=Pokemon.new(:BULBASAUR,10)
    $player.party<<mon
    # Create a real, nonempty checkpoint in this profile at the authored
    # earlier Santalune Center. This is prestate only, not a simulated save,
    # or proof of entering the Center or global blackout.
    $map_factory.setup(ids["CENTRO"])
    $game_player.moveto(7,5)
    pbSetPokemonCenter
    checkpoint=BlueRegionalRespawn.checkpoint
    check(checkpoint[0,3]==[ids["CENTRO"],7,5],"native checkpoint setup failed")
    home=manifest["start"]
    $map_factory.setup(home[0])
    $game_player.moveto(*home[1,2])
    mon.hp=1
    scene,old=Scene_Map.new,$scene
    visits=n=0
    begin
      $scene=scene
      scene.send(:createSpritesets)
      rows.each do |op,row|
        check(at==row[0,3],"coordinate continuity lost before #{op}")
        case op
        when "W" then walk(scene,*row)
        when "T"
          transfer(scene,row)
          if at[0]==ids["CAVERNA_CONEXAO"]
            x,y=at[1,2]
            tile=$game_map.data[x,y,0]
            check(tile==610 && ($game_map.passages[tile]&15)==0,"native cave floor changed")
          end
          trace("ENTER "+MAPS.fetch(visits))
          visits+=1
        when "A"
          before=BlueKalosConnecting.fixture_messages.length
          BlueKalosConnecting.fixture_accept=(n==2)
          action(scene,row)
          check(BlueRegionalRespawn.checkpoint==checkpoint,"non-Center NPC changed the native checkpoint")
          case n
          when 0
            check(at[0]==ids["R07_OESTE"] && row[3]==501 && BlueKalosConnecting.fixture_messages.length==before+1,"wrong west sign")
            trace("WEST_SIGN_NAMES_SOUTH_CAVE")
          when 1
            check(at[0]==ids["CAVERNA_CONEXAO"] && row[3]==601 && mon.hp==1 &&
              BlueKalosConnecting.fixture_prompts.length==1,"declined scientist treatment must not heal")
            trace("SCIENTIST_DECLINE_NO_HEAL_CHECKPOINT_UNCHANGED")
          when 2
            check(at[0]==ids["CAVERNA_CONEXAO"] && row[3]==601 && mon.hp==mon.totalhp &&
              BlueKalosConnecting.fixture_prompts.length==2 && BlueKalosConnecting.fixture_messages.length==before+1,
              "real scientist failed to heal")
            trace("SCIENTIST_HEALED_CHECKPOINT_UNCHANGED")
          when 3
            check(at[0]==ids["R08_ALTA"] && row[3]==601 && BlueKalosConnecting.fixture_messages.length==before+1,
              "wrong high R08 sign")
            trace("R08_CLIFF_SIGN_NATIVE")
          end
          n+=1
        when "B"
          check(row==[ids["R08_ALTA"],11,17,2],"wrong coastal frontier")
          wall(scene,row)
        end
      end
    ensure
      scene.send(:disposeSpritesets)
      $scene=old
    end
    check(visits==4 && n==4 && at==[ids["R07_OESTE"],1,13] &&
      BlueRegionalRespawn.checkpoint==checkpoint && !flags.key?("chateau_registered") &&
      !File.exist?(BlueKalosConnecting::READY_FILE),"wrong return/visited future content")
    File.write(File.join(root,"native-proof.txt"),MARKER)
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
    due=System.uptime+8
    loop do
      frame(scene)
      break if !e.starting && !$game_system.map_interpreter.running?
      check(System.uptime<due,"NPC action did not return")
    end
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
    check(e.starting,"did not step on native cave portal at #{x},#{y}")
    due=System.uptime+8
    loop do
      frame(scene)
      break if at==[dest,tx,ty] && $game_player.direction==facing &&
        !$game_player.moving? && !$game_player.jumping?
      check(System.uptime<due,"native cave transition did not settle")
    end
  end
  def self.wall(scene,row)
    map,x,y,d=row
    tile=$game_map.data[x,y+1,0]
    check(tile==809 && ($game_map.passages[tile]&15)==15 && !$game_player.passable?(x,y,d) &&
          !$game_player.can_move_in_direction?(d) &&
          $game_map.events.values.none? { |e| [e.x,e.y]==[x,y+1] },"R08 shore prematurely available")
    bumps=$stats.bump_count
    $game_player.move_generic(d,true)
    due=System.uptime+3
    loop do
      check(at==[map,x,y] && !$game_player.jumping?,"sealed R08 shore moved player")
      break unless $game_player.moving?
      frame(scene)
      check(System.uptime<due,"R08 frontier animation didn't settle")
    end
    check($stats.bump_count==bumps+1,"R08 registered wrong collision count")
    trace("R08_COASTAL_FRONTIER_PHYSICALLY_SEALED")
  end
end
