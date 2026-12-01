# Scoped Windows QA; no real saves, publication, or synthetic future unlock.
module KalosCamphrierWindowsProof
  MARKER="KALOS_R05_CAMPHRIER_NATIVE_OK:8_TRANSFERS_3_DENIALS_CASTLE_AND_BRIDGE"
  ARITY={"W"=>4,"T"=>9,"D"=>5,"A"=>5,"P"=>3,"B"=>4}.freeze
  COUNTS={"W"=>226,"T"=>8,"D"=>3,"A"=>3,"P"=>2,"B"=>1}.freeze
  DIR={2=>[0,1],4=>[-1,0],6=>[1,0],8=>[0,-1]}.freeze
  EXPECTED=%w[R05 CAMPHRIER R07_LESTE CAMPHRIER SHABBONEAU CAMPHRIER R05 LUMIOSE_SUL].freeze

  def self.check(ok,reason)
    raise "Kalos Camphrier QA: #{reason}" unless ok
  end
  def self.trace(line); File.open(@trace,"a") { |log| log.puts(line) }; end
  def self.at; [$game_map.map_id,$game_player.x,$game_player.y]; end

  def self.run
    root=File.realpath(ENV.fetch("KALOS_R05_OVERLAY"))
    check(File.basename(root)=="kalos-r05-camphrier-overlay" && !defined?(BlueKalosCamphrier),"untrusted native scope")
    @trace=File.join(root,"stages.txt")
    trace("BOOT")
    rcpt=BlueSinnohQA.parse_json(File.binread(File.join(root,"manifest.qa.json")))
    ids=rcpt.fetch("ids")
    check(ids.length==20 && ids.values.uniq.length==20 && rcpt["start"]==[ids.fetch("LUMIOSE_SUL"),15,18] &&
          rcpt["steps"]==COUNTS && rcpt["transfers"]==EXPECTED,"unexpected authored graph")
    rows=File.readlines(File.join(root,"steps.txt"),chomp:true).map do |line|
      op,*vals=line.split(",")
      check(vals.length==ARITY[op],"malformed authored input")
      [op,vals.map { |v| Integer(v,10) }]
    end
    check(ARITY.keys.all? { |key| rows.count { |step,_| step==key }==COUNTS[key] } &&
          rows.select { |op,_| op=="T" }.map { |_,row| row[5] }==EXPECTED.map { |key| ids.fetch(key) },
          "native proof sequence changed")
    %w[KalosOpeningStory.rb KalosPostViola.rb KalosCamphrier.rb].each { |p| load File.join(root,p) }
    BlueKalosCamphrier.singleton_class.attr_accessor :fixture_messages
    BlueKalosCamphrier.fixture_messages=[]
    def BlueKalosCamphrier.pbMessage(text,*); fixture_messages << text; nil; end
    SaveData.initialize_bootup_values
    check(BlueRegionStart.request_initial("DECADES"),"neutral published start failed")
    Game.start_new
    check(!Input.press?(Input::CTRL),"debug bypass disabled")
    $game_system.encounter_disabled=true
    state=BlueRegions.new_state("KALOS")
    $PokemonGlobal.blue_regions=state
    local=BlueKalosOpening.flags
    check(local.empty? && !BlueKalosCamphrier.r05_open? && !BlueKalosCamphrier.r06_open? &&
          !BlueKalosPostViola.ready?,"assumed prior content present")
    # The preceding native phases proved BUG and the actual gift. In this
    # separate test supply only those fixture prerequisites while proving
    # the two missing-gift denials; don't seed Shabboneau/Palace flags.
    check(BlueRegions.award(state,"KALOS","BUG"),"cannot seed the already verified badge")
    $player.party.clear
    home=rcpt["start"]
    $map_factory.setup(home[0])
    $game_player.moveto(*home[1,2])
    scene,old=Scene_Map.new,$scene
    visits=0
    r05_denials=0
    begin
      $scene=scene
      scene.send(:createSpritesets)
      rows.each do |op,row|
        check(at==row[0,3],"discontinuous #{op} at #{at.inspect}")
        case op
        when "W" then walk(scene,*row)
        when "T"
          transfer(scene,row,false)
          trace("ENTER "+EXPECTED.fetch(visits))
          visits+=1
        when "D"
          if at[0]==ids["LUMIOSE_SUL"]
            check(!BlueKalosCamphrier.r05_open? && !local.key?("sycamore_partner") &&
                  r05_denials<2,"wrong fixture progression")
            transfer(scene,row,true)
            r05_denials+=1
            if r05_denials==1
              check(!local.key?("sycamore_won"),"denial wrote a milestone")
              trace("R05_DENIED_BEFORE_SYCAMORE")
              local["sycamore_won"]=true
            else
              check(local["sycamore_won"]==true && !local.key?("sycamore_partner"),
                    "win alone changed gift ownership")
              trace("R05_DENIED_AFTER_WIN_WITHOUT_GIFT")
              local["sycamore_partner"]="BULBASAUR"
              $player.party << Pokemon.new(:BULBASAUR,10)
              check(BlueKalosCamphrier.r05_open? && !BlueKalosCamphrier.r06_open?,
                    "only the previously verified gift should open R05")
              trace("PREVIOUSLY_PROVEN_SYCAMORE_GIFT_SEEDED_QA_ONLY")
            end
          else
            check(at[0]==ids["R07_LESTE"] && !BlueKalosCamphrier.r06_open? &&
                  !local.key?("shabboneau_briefed"),"R06 gate not in its initial state")
            transfer(scene,row,true)
            check(!BlueKalosCamphrier.r06_open?,"denial opened R06")
            trace("R06_DENIED_BEFORE_CASTLE_KEEPER")
          end
        when "P"
          check(at[0]==ids["R05"] && [[29,18],[17,10]].include?(row[1,2]),"not actual R05 landmarks")
          trace(row[2]==18 ? "R05_SKATE_PARK_REACHED_ON_FOOT" : "R05_HILLSIDE_REACHED_ON_FOOT")
        when "B"
          check(at[0]==ids["R07_LESTE"],"wrong bridge map")
          wall(scene,row)
        when "A"
          count=BlueKalosCamphrier.fixture_messages.length
          action(scene,row)
          check(BlueKalosCamphrier.fixture_messages.length==count+1,"actual local NPC did not run")
          if at[0]==ids["SHABBONEAU"]
            check(local["shabboneau_briefed"]==true && BlueKalosCamphrier.r06_open? &&
                  !local.key?("palace_flute_loan"),"keeper did not brief without premature flute")
            trace("REAL_CASTLE_KEEPER_R06_PREDICATE_ONLY")
          else
            check(!local.key?("shabboneau_briefed"),"guide/sign granted future progress")
            trace(at[0]==ids["CAMPHRIER"] ? "REAL_CAMPHRIER_GUIDE" : "REAL_EAST_BRIDGE_SIGN")
          end
        end
      end
    ensure
      scene.send(:disposeSpritesets)
      $scene=old
    end
    check(visits==8 && r05_denials==2 && at==[ids.fetch("LUMIOSE_SUL"),1,18] &&
          BlueRegions.local_achievements(state,"KALOS")==["BUG"] &&
          !local.key?("palace_flute_loan") && !local.key?("r07_snorlax_result") &&
          !File.exist?(BlueKalosPostViola::READY_FILE),"wrong native return or fabricated later milestone")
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
    trace("R07_WEST_BRIDGE_BLOCKED_TILE_809_MASK_15")
  end
end
