# Actual post-Viola route in a single disposable runtime. Only test inputs
# and the already-proven pre-gym letter are seeded; BUG comes from combat.
module KalosR04WindowsProof
  MARKER="KALOS_R04_LUMIOSE_NATIVE_OK:VIOLA_BUG_8_TRANSFERS_LAB_FUTURE_GATES_CLOSED"
  ARITY={"W"=>4,"T"=>9,"D"=>5,"V"=>5,"A"=>5,"S"=>5,"B"=>4}.freeze
  COUNTS={"W"=>274,"T"=>8,"D"=>1,"V"=>1,"A"=>2,"S"=>1,"B"=>2}.freeze
  DIR={2=>[0,1],4=>[-1,0],6=>[1,0],8=>[0,-1]}.freeze
  TRANSFERS=%w[GINASIO SANTALUNE R04 LUMIOSE_SUL LAB_SYCAMORE LUMIOSE_SUL R04 SANTALUNE].freeze
  FRONTIERS={
    [21,7,8]=>["LUMIOSE_NORTH_SEALED",809],
    [1,18,4]=>["LUMIOSE_R05_SEALED",808]
  }.freeze

  def self.check(ok, reason)
    raise "Kalos R04 QA: #{reason}" unless ok
  end
  def self.trace(label)
    File.open(@trace,"a") { |log| log.puts(label) }
  end
  def self.at
    [$game_map.map_id,$game_player.x,$game_player.y]
  end

  def self.run
    root=File.realpath(ENV.fetch("KALOS_R04_OVERLAY"))
    check(File.basename(root)=="kalos-r04-lumiose-overlay" && !defined?(BlueKalosPostViola),"wrong runtime scope")
    @trace=File.join(root,"stages.txt")
    trace("BOOT")
    cfg=BlueSinnohQA.parse_json(File.binread(File.join(root,"manifest.qa.json")))
    ids=cfg.fetch("ids")
    check(ids.keys.size==14 && ids.values.uniq.size==14 && cfg["start"]==[ids.fetch("SANTALUNE"),15,11] &&
          cfg["counts"]==COUNTS,"unexpected authored graph")
    rows=File.readlines(File.join(root,"steps.txt"),chomp:true).map do |line|
      op,*fc=line.split(",")
      check(ARITY[op]==fc.length,"invalid itinerary")
      [op,fc.map { |f| Integer(f,10) }]
    end
    check(ARITY.keys.all? { |op| rows.count { |name,_| name==op }==COUNTS[op] } &&
          rows.select { |op,_| op=="T" }.map { |_,row| row[5] }==TRANSFERS.map { |k| ids.fetch(k) },"unexpected native route")
    %w[KalosOpeningStory.rb KalosOpeningBattle.rb KalosPostViola.rb ViolaNativeShared.rb].each do |name|
      load File.join(root,name)
    end
    fighter=KalosR17DryWindowsProof
    fighter.instance_variable_set(:@trace,@trace)
    def BlueKalosOpeningBattle.pbMessage(*); nil; end
    BlueKalosPostViola.singleton_class.attr_accessor :fixture_messages
    BlueKalosPostViola.fixture_messages=[]
    def BlueKalosPostViola.pbMessage(text,*)
      fixture_messages << text
      nil
    end
    SaveData.initialize_bootup_values
    check(BlueRegionStart.request_initial("DECADES"),"neutral published start unavailable")
    Game.start_new
    check(!Input.press?(Input::CTRL),"do not bypass native combat")
    $game_system.encounter_disabled=true
    state=BlueRegions.new_state("KALOS")
    $PokemonGlobal.blue_regions=state
    flags=BlueKalosOpening.flags
    # Starting just before the gym instead of rerunning the pre-gym saga.
    # This is not the badge or an unlock for R04.
    flags["letter_delivered"]=true
    $player.party.clear
    pika=Pokemon.new(:PIKACHU,100)
    pika.learn_move(:THUNDERBOLT)
    $player.party << pika
    check(BlueKalosOpeningBattle.can_fight? && BlueStory.stage==0 &&
          !BlueKalosPostViola.r04_open? && !BlueKalosPostViola.ready?,"preconditions invented a progression flag")
    %w[trainer_types trainers].each do |key|
      paths=Dir.glob("PBS/#{key}{,_*}.txt").select { |p| File.file?(p) && !File.symlink?(p) }.sort
      check(paths.include?("PBS/#{key}.txt") && paths.include?("PBS/#{key}_kalos_opening.txt"),"native trainer PBS missing")
      Compiler.send("compile_#{key}",*paths)
    end
    check(GameData::Trainer.get(:BLUE_KALOS_VIOLA,"Viola",0).pokemon.map { |mon| [mon[:species],mon[:level]] }==fighter::AUTHORED,
          "wrong authored Santalune opponent")
    TrainerBattle.singleton_class.prepend(fighter::AuthoredFoeObserver)
    BattleCreationHelperMethods.singleton_class.prepend(fighter::SceneSelector)
    marker=BlueKalosOpeningBattle::READY_FILE
    check(!File.exist?(marker) && !File.symlink?(marker) &&
          !File.exist?(BlueKalosPostViola::READY_FILE),"unexpected persistent readiness")
    # Local preflight only enables the existing authored Viola bout. It does
    # not grant badges and never enables the later Professor battle.
    File.open(marker,"wx") { |f| f.write(BlueKalosOpeningBattle::READY_VALUE) }
    home=cfg["start"]
    $map_factory.setup(home[0])
    $game_player.moveto(*home[1,2])
    scene,old=Scene_Map.new,$scene
    visits=0
    begin
      $scene=scene
      scene.send(:createSpritesets)
      rows.each do |op,row|
        check(at==row[0,3],"discontinuous location before #{op}")
        case op
        when "W" then walk(scene,*row)
        when "D"
          check(BlueRegions.local_achievements(state,"KALOS").empty? && !BlueKalosPostViola.r04_open?,"gate opened before battle")
          transfer(scene,row,true)
          trace("R04_DENIED_BEFORE_BUG")
        when "T"
          transfer(scene,row,false)
          trace("ENTER "+TRANSFERS.fetch(visits))
          visits+=1
        when "V"
          check(at[0]==ids["GINASIO"],"not Viola's map")
          fighter.instance_variable_set(:@active,true)
          begin
            action(scene,row)
          ensure
            fighter.instance_variable_set(:@active,false)
          end
          win=fighter::WITNESS
          check(win.length==1 && win[0][0,2]==[1,1] && win[0][3]==[0,0] &&
                flags["viola_defeated"]==true && BlueRegions.local_achievements(state,"KALOS")==["BUG"] &&
                BlueKalosPostViola.r04_open?,"actual fight did not award the local badge or open R04")
          trace("NATIVE_VIOLA_WIN_BUG")
        when "A"
          count=BlueKalosPostViola.fixture_messages.size
          action(scene,row)
          check(BlueKalosPostViola.fixture_messages.size==count+1,"authored post-Viola guidance did not run")
          trace(at[0]==ids["R04"] ? "DEXIO_NATIVE_NPC" : "RECEPTION_NATIVE_NPC")
        when "S"
          check(at[0]==ids["LAB_SYCAMORE"] && !BlueKalosPostViola.ready? &&
                !GameData::Trainer.exists?(:BLUE_KALOS_SYCAMORE,"Sycamore",0),"later readiness unexpectedly configured")
          before=$player.party.dup
          action(scene,row)
          check(!$PokemonGlobal.blue_regions["kalos_opening"].key?("sycamore_won") &&
                !flags.key?("sycamore_partner") && before==$player.party,"unmounted Professor granted progress")
          trace("SYCAMORE_LATER_BATTLE_STAYS_DISABLED")
        when "B"
          check(at[0]==ids["LUMIOSE_SUL"],"wrong map for future frontier")
          test_closed_frontier(scene,row)
        end
      end
    ensure
      if File.file?(marker); File.delete(marker); end
      scene.send(:disposeSpritesets)
      $scene=old
    end
    check(visits==8 && at==[ids["SANTALUNE"],15,1] && BlueKalosPostViola.r04_open?,"missing final return or local badge")
    File.write(File.join(root,"native-proof.txt"),MARKER)
  end

  def self.frame(scene)
    Graphics.update
    Input.update
    scene.update
  end
  def self.walk(scene,map,x,y,d)
    dx,dy=DIR.fetch(d)
    check($game_player.passable?(x,y,d),"authored dry path blocked at #{map}/#{x},#{y}")
    $game_player.move_generic(d,true)
    due=System.uptime+3
    while $game_player.moving? || $game_player.jumping?
      frame(scene)
      check(System.uptime<due,"ordinary step stalled")
    end
    check(at==[map,x+dx,y+dy],"ordinary step landed elsewhere")
  end
  def self.test_closed_frontier(scene,row)
    map,x,y,d=row
    label,wanted_tile=FRONTIERS.fetch([x,y,d])
    prev=row[0,3]
    dx,dy=DIR.fetch(d)
    tx,ty=x+dx,y+dy
    tile=$game_map.data[tx,ty,0]
    mask=$game_map.passages[tile] & 15
    check([tile,mask]==[wanted_tile,15] &&
          $game_map.events.values.none? { |e| [e.x,e.y]==[tx,ty] },
          "#{label}: missing solid donor tile or unexpected event at #{tx},#{ty}; tile=#{tile}, mask=#{mask}")
    check(at==prev && !$game_player.moving? && !$game_player.jumping? &&
          !$game_player.passable?(x,y,d) && !$game_player.can_move_in_direction?(d),
          "#{label}: future boundary walkable or probe started mid-motion")
    count=$stats.bump_count
    trace("#{label}_ATTEMPT map=#{map} from=#{x},#{y} to=#{tx},#{ty} tile=#{tile} passage=#{mask}")
    $game_player.move_generic(d,true)
    check(at==prev && !$game_player.jumping? && $game_player.direction==d &&
          $stats.bump_count==count+1,"#{label}: real move crossed frontier or did not collide, pos=#{at.inspect}")
    # Native bump starts @move_timer even when logical x/y didn't change.
    # Check coordinates on every frame; animation settling is time based
    # and does not correspond to a fixed number of rendered frames.
    deadline=System.uptime+3
    frames=0
    loop do
      frame(scene)
      frames+=1
      check(at==prev && !$game_player.jumping?,"#{label}: crossed after frame #{frames}, pos=#{at.inspect}")
      break unless $game_player.moving?
      check(System.uptime<deadline,"#{label}: blocked collision animation did not settle at #{at.inspect}")
    end
    check($stats.bump_count==count+1,"#{label}: invalid extra collision")
    trace("#{label} unchanged=#{x},#{y} bump=1 settled_frames=#{frames}")
  end

  def self.target(row, trigger)
    map,x,y,id,d=row
    event=$game_map.events[id]
    dx,dy=DIR.fetch(d)
    check(event && event.trigger==trigger && [event.x,event.y]==[x+dx,y+dy],"native event #{map}/#{id} absent")
    event
  end
  def self.action(scene,row)
    event=target(row,0)
    $game_player.turn_generic(row[4])
    check($game_player.check_event_trigger_there([0]) && event.starting,"native click failed")
    due=System.uptime+80
    loop do
      frame(scene)
      break if !event.starting && !$game_system.map_interpreter.running?
      check(System.uptime<due,"NPC action stalled")
    end
    check(at==row[0,3],"action changed map")
  end
  def self.transfer(scene,row,denied)
    map,x,y,_event,d,dest,tx,ty,facing=row
    event=target(row,1)
    count=BlueKalosPostViola.fixture_messages.length
    $game_map.events.each_value(&:clear_starting)
    $game_player.move_generic(d,true)
    due=System.uptime+4
    until event.starting || System.uptime>=due
      break unless $game_player.moving? || $game_player.jumping?
      Graphics.update
      $game_player.update
    end
    check(event.starting,"physical step did not trigger transfer")
    due=System.uptime+8
    loop do
      frame(scene)
      if denied
        check(at[0]==map,"BUG gate was bypassed")
        break if BlueKalosPostViola.fixture_messages.length==count+1 && !event.starting &&
                 !$game_system.map_interpreter.running? && !$game_player.moving?
      else
        break if at==[dest,tx,ty] && $game_player.direction==facing &&
                 !$game_player.moving? && !$game_player.jumping?
      end
      check(System.uptime<due,"transfer did not arrive")
    end
    if denied && at!=[map,x,y]
      dx,dy=DIR.fetch(d)
      check(at==[map,x+dx,y+dy],"blocked gate went further than adjacent step")
      walk(scene,map,x+dx,y+dy,{2=>8,4=>6,6=>4,8=>2}.fetch(d))
    end
  end
end
