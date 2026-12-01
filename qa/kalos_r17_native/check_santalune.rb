# Only the hosted disposable scene. No save, starter grant, or region selection.
module KalosR17DryWindowsProof
  MARKER = "KALOS_R03_SANTALUNE_GYM_NATIVE_OK:3_MAPS_4_TRANSFERS_120_STEPS_2_CLOSED"
  HOME = [297,12,1].freeze
  PORTALS = [[297,12,1,2,8,298,15,22,8], [298,25,6,2,8,299,11,18,8],
             [299,11,18,1,2,298,25,6,2], [298,15,22,3,2,297,12,1,2]].freeze
  POINTS = [[298,15,11],[299,11,3]].freeze
  BARRIERS = [[298,15,1,8],[298,31,12,6]].freeze
  ARITY = {"W"=>4,"T"=>9,"P"=>3,"B"=>4}.freeze
  DIRS = {2 => [0,1], 4 => [-1,0], 6 => [1,0], 8 => [0,-1]}.freeze

  def self.need(condition, why)
    raise "Kalos R03/Santalune/Gym fixture: #{why}" unless condition
  end

  def self.point
    [$game_map.map_id,$game_player.x,$game_player.y]
  end

  def self.run
    scratch = File.realpath(ENV.fetch("KALOS_R17_DRY_OVERLAY"))
    need(File.basename(scratch) == "kalos-santalune-corridor-overlay", "unexpected scope")
    rows = File.readlines(File.join(scratch,"itinerary.csv"),chomp:true).map do |row|
      op,*fields = row.split(",")
      need(ARITY[op] == fields.length, "bad itinerary")
      [op,fields.map { |v| Integer(v,10) }]
    end
    need(rows.count { |op, _| op=="W" }==120 &&
         rows.select { |op, _| op=="T" }.map(&:last)==PORTALS &&
         rows.select { |op, _| op=="P" }.map(&:last)==POINTS &&
         rows.select { |op, _| op=="B" }.map(&:last)==BARRIERS, "scope differs from pinned maps")
    SaveData.initialize_bootup_values
    need(BlueRegionStart.request_initial("DECADES"),"cannot start neutral published game")
    Game.start_new
    $game_system.encounter_disabled = true
    need(!Input.press?(Input::CTRL),"no debug bypass")
    $map_factory.setup(HOME[0])
    $game_player.moveto(*HOME[1,2])
    scene, old = Scene_Map.new, $scene
    begin
      $scene=scene
      scene.send(:createSpritesets)
      rows.each do |op, row|
        need(point==row[0,3],"discontinuous location #{point.inspect} before #{row.inspect}")
        case op
        when "W" then walk(scene,*row)
        when "T" then transfer(scene,*row)
        when "P"
          need($game_map.valid?(row[1],row[2]),"city or gym anchor absent")
        when "B"
          need(!$game_player.passable?(row[1],row[2],row[3]),"unmounted R04/R22 opened")
          $game_player.move_generic(row[3],true)
          18.times { frame(scene) }
          need(point==row[0,3] && !$game_player.moving?,"moved past sealed R04/R22 threshold")
        end
      end
    ensure
      scene.send(:disposeSpritesets)
      $scene=old
    end
    need(point==HOME,"round-trip landing missing")
    File.write(File.join(scratch,"native-proof.txt"),MARKER)
  end

  def self.frame(scene)
    Graphics.update
    Input.update
    scene.update
  end

  def self.walk(scene,map,x,y,dir)
    dx,dy=DIRS.fetch(dir)
    need($game_player.passable?(x,y,dir),"blocked authored path at #{map}/#{x},#{y}")
    $game_player.move_generic(dir,true)
    stop=System.uptime+3
    while $game_player.moving? || $game_player.jumping?
      frame(scene)
      need(System.uptime<stop,"walking did not settle at #{map}/#{x},#{y}")
    end
    need(point==[map,x+dx,y+dy],"footstep changed map or landed off path")
  end

  def self.transfer(scene,_map,x,y,id,dir,dest,tx,ty,facing)
    event=$game_map.events[id]
    dx,dy=DIRS.fetch(dir)
    need(event && event.trigger==1 && [event.x,event.y]==[x+dx,y+dy],"expected touch event absent")
    $game_map.events.each_value(&:clear_starting)
    $game_player.move_generic(dir,true)
    stop=System.uptime+4
    until event.starting || System.uptime>=stop
      break unless $game_player.moving? || $game_player.jumping?
      Graphics.update
      $game_player.update
    end
    need(event.starting,"native step did not start touch trigger")
    stop=System.uptime+8
    loop do
      frame(scene)
      break if point==[dest,tx,ty] && $game_player.direction==facing &&
               !$game_player.moving? && !$game_player.jumping?
      need(System.uptime<stop,"native transfer or arrival direction incorrect")
    end
  end
end
