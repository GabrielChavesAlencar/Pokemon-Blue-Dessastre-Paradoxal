# Genuine garden events and real route in isolated hosted Game.exe.
module KalosParfumWindowsProof
  MARKER="KALOS_R06_PARFUM_NATIVE_OK:4_TRANSFERS_2_STAGE_FURFROU_FLUTE_FLAG_ONCE_BRIDGE_SEALED"
  ARITY={"W"=>4,"T"=>9,"D"=>5,"A"=>5,"B"=>4}.freeze
  COUNTS={"W"=>176,"T"=>4,"D"=>1,"A"=>10,"B"=>1}.freeze
  DIR={2=>[0,1],4=>[-1,0],6=>[1,0],8=>[0,-1]}.freeze
  MAPS=%w[R06 PARFUM_JARDIM R06 R07_LESTE].freeze
  # Each authored action must reproduce these exact state-machine transitions.
  CASES=[
    [401,nil,nil,false,false,"BUTLER_DENIED_BEFORE_FURFROU"],
    [404,nil,nil,false,false,"WRONG_TRACKS_BEFORE_SHAUNA"],
    [402,"middle","west",false,false,"SHAUNA_REAL_WEST_POST"],
    [404,"middle","west",false,false,"WEST_TRACKS_KEEP_MIDDLE_STAGE"],
    [405,"north",nil,false,false,"EAST_TRACKS_ADVANCE_NORTH"],
    [403,"north","east",false,false,"SHAUNA_REAL_EAST_POST"],
    [405,"north","east",false,false,"EAST_TRACKS_KEEP_NORTH_STAGE"],
    [404,nil,nil,true,false,"FURFROU_FOUND_TWO_REAL_STAGES"],
    [401,nil,nil,true,true,"BUTLER_REAL_FLUTE_STORY_LOAN"],
    [401,nil,nil,true,true,"SECOND_BUTLER_CALL_NO_NEW_LOAN"]
  ].freeze

  def self.check(ok,message); raise "Kalos R06 Parfum QA: #{message}" unless ok; end
  def self.trace(s); File.open(@trace,"a") { |f| f.puts(s) }; end
  def self.at; [$game_map.map_id,$game_player.x,$game_player.y]; end

  def self.run
    root=File.realpath(ENV.fetch("KALOS_R06_OVERLAY"))
    check(File.basename(root)=="kalos-r06-parfum-overlay" && !defined?(BlueKalosCamphrier),"wrong QA namespace")
    @trace=File.join(root,"stages.txt")
    trace("BOOT")
    meta=BlueSinnohQA.parse_json(File.binread(File.join(root,"manifest.qa.json")))
    ids=meta.fetch("ids")
    check(ids.length==20 && ids.values.uniq.length==20 &&
          meta["start"]==[ids.fetch("R07_LESTE"),19,9] && meta["steps"]==COUNTS &&
          meta["transfers"]==MAPS,"wrong geometry receipt")
    rows=File.readlines(File.join(root,"steps.txt"),chomp:true).map do |line|
      op,*args=line.split(",")
      check(ARITY[op]==args.length,"wrong itinerary row")
      [op,args.map { |s| Integer(s,10) }]
    end
    check(ARITY.keys.all? { |op| rows.count { |a,_| a==op }==COUNTS[op] } &&
          rows.select { |op,_| op=="T" }.map { |_,step| step[5] }==MAPS.map { |m| ids.fetch(m) } &&
          rows.select { |op,_| op=="A" }.map { |_,step| step[3] }==CASES.map(&:first),"itinerary drift")
    %w[KalosOpeningStory.rb KalosPostViola.rb KalosCamphrier.rb].each { |p| load File.join(root,p) }
    BlueKalosCamphrier.singleton_class.attr_accessor :fixture_messages,:fixture_confirms
    BlueKalosCamphrier.fixture_messages=[]
    BlueKalosCamphrier.fixture_confirms=[]
    def BlueKalosCamphrier.pbMessage(text,options=nil,*)
      fixture_messages << text
      return nil unless options
      # On the west post the native dialog may also offer an opt-in Cut
      # reward. Select the actual spoken Shauna branch, never that reward.
      raise "Unmodeled optional reward menu" unless options.length==3 && options[1].include?("Shauna")
      1
    end
    def BlueKalosCamphrier.pbConfirmMessage(text,*)
      fixture_confirms << text
      true
    end
    SaveData.initialize_bootup_values
    check(BlueRegionStart.request_initial("DECADES"),"published neutral start unavailable")
    Game.start_new
    check(!Input.press?(Input::CTRL),"no debug movement bypass")
    $game_system.encounter_disabled=true
    state=BlueRegions.new_state("KALOS")
    $PokemonGlobal.blue_regions=state
    check(BlueRegions.award(state,"KALOS","BUG"),"previous badge prerequisite not recognized")
    flags=BlueKalosOpening.flags
    flags["sycamore_won"]=true
    flags["sycamore_partner"]="BULBASAUR"
    $player.party.clear
    $player.party << Pokemon.new(:BULBASAUR,10)
    pristine_bag=Marshal.dump($bag)
    check(BlueKalosCamphrier.r05_open? && !BlueKalosCamphrier.r06_open? &&
          flags.keys.sort==%w[sycamore_partner sycamore_won],"initial story scope changed")
    home=meta.fetch("start")
    $map_factory.setup(home[0])
    $game_player.moveto(*home[1,2])
    scene,old=Scene_Map.new,$scene
    n=0
    visits=0
    begin
      $scene=scene
      scene.send(:createSpritesets)
      rows.each do |op,row|
        check(at==row[0,3],"wrong current tile before #{op}")
        case op
        when "W" then walk(scene,*row)
        when "D"
          transfer(scene,row,true)
          check(!flags.key?("shabboneau_briefed") && !BlueKalosCamphrier.r06_open?,
                "denial unexpectedly advanced story")
          trace("R06_DENIED_WITHOUT_PRIOR_CASTLE_KEEPER")
          # The preceding native proof already witnessed the original
          # guard dialogue. Restore just that prerequisite in this profile.
          flags["shabboneau_briefed"]=true
          check(BlueKalosCamphrier.r06_open?,"previous valid briefing did not open the authored path")
        when "T"
          transfer(scene,row,false)
          trace("ENTER "+MAPS.fetch(visits))
          visits+=1
        when "A"
          check(at[0]==ids["PARFUM_JARDIM"] && row[3]==CASES.fetch(n)[0],"wrong author NPC")
          before=BlueKalosCamphrier.fixture_messages.length
          previous_flags=Marshal.dump(flags)
          action(scene,row)
          _,stage,side,found,loan,label=CASES.fetch(n)
          check(BlueKalosCamphrier.fixture_messages.length>before &&
                [flags["furfrou_stage"],flags["furfrou_post"],flags["furfrou_found"]==true,
                 flags["palace_flute_loan"]==true]==[stage,side,found,loan] &&
                !flags.key?("parfum_cut_hm") && Marshal.dump($bag)==pristine_bag,
                "#{label}: wrong native maze state or Bag changed")
          check(Marshal.dump(flags)==previous_flags,"#{label}: refusal or repeated action mutated state") if [0,1,3,6,9].include?(n)
          if n==8 || n==9
            message=BlueKalosCamphrier.fixture_messages.last
            check(n==8 ? message.include?("Empresto") : message.include?("emprestada"),
                  "#{label}: first loan and repeat did not use distinct authored branches")
          end
          trace(label)
          n+=1
        when "B"
          check(flags["palace_flute_loan"]==true && at[0]==ids["R07_LESTE"],"wrong bridge scope")
          wall(scene,row)
        end
      end
    ensure
      scene.send(:disposeSpritesets)
      $scene=old
    end
    check(n==10 && visits==4 && at==[ids["R07_LESTE"],5,9] && flags["furfrou_found"]==true &&
          flags["palace_flute_loan"]==true && !flags.key?("r07_snorlax_result") &&
          BlueKalosCamphrier.fixture_confirms.length==2 && Marshal.dump($bag)==pristine_bag,
          "wrong terminal authored progress")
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
  def self.transfer(scene,row,denied)
    map,x,y,_eid,d,dest,tx,ty,facing=row
    e=event(row,1)
    count=BlueKalosCamphrier.fixture_messages.length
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
        break if BlueKalosCamphrier.fixture_messages.length==count+1 && !e.starting &&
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
    check([x,y,d]==[5,9,4],"western barrier coordinates changed")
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
    trace("R07_WEST_BRIDGE_STILL_BLOCKED_AFTER_LOAN")
  end
end
