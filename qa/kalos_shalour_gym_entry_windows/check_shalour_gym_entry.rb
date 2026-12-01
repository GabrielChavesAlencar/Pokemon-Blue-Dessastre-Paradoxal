# Original Shalour gym entrance and arena gate, isolated Windows.
module KalosShalourGymEntryWindowsProof
  MARKER="KALOS_WINDOWS_SHALOUR_GYM_ENTRY_NATIVE_OK:TOWER_RECEIPT_ENTRY_BOTH_LANES_ARENA_LOCKED"
  COUNTS={"W"=>120,"T"=>2,"D"=>1,"G"=>1,"L"=>1,"R"=>1,"A"=>1}.freeze
  ARITY={"W"=>4,"T"=>9,"D"=>9,"G"=>5,"L"=>3,"R"=>3,"A"=>9}.freeze
  WINS=%w[glittering_flare_entrance glittering_flare_lower glittering_flare_pair].freeze
  PRIOR=%w[sycamore_won sycamore_partner r07_snorlax_result glittering_fossil].freeze

  def self.check(ok,msg); raise "Kalos Shalour Gym Entry Windows QA: #{msg}" unless ok; end
  def self.at; [$game_map.map_id,$game_player.x,$game_player.y]; end
  def self.trace(s); File.open(@trace,"a") { |f| f.puts(s) }; end
  def self.mode; @mode; end

  def self.run
    work=File.realpath(ENV.fetch("RUNNER_TEMP"))
    root=File.realpath(ENV.fetch("KALOS_WINDOWS_SHALOUR_GYM_ENTRY_RESULT"))
    game=File.realpath(Dir.pwd)
    check(ENV.fetch("GITHUB_ACTIONS")=="true" && ENV.fetch("RUNNER_ENVIRONMENT")=="github-hosted" &&
      root==File.join(work,"Kalos-Windows-QA-result") && game==File.join(work,"Kalos-Windows-Stock") &&
      !defined?(BlueKalosShalourGym) && !defined?(BlueRegions),"new standalone Windows QA only")
    @trace=File.join(root,"stages.txt")
    trace("STOCK_WINDOWS_BOOT_GAME_SETUP_COMPLETE")
    id_rows=File.readlines("Data/shalour-gym-entry-windows-ids.txt",chomp:true).map do |line|
      key,id,*extra=line.split(",")
      check(key.match?(/\A[A-Z0-9_]+\z/) && id.match?(/\A[1-9][0-9]{0,2}\z/) && extra.empty?,"bad fixture alias")
      [key,Integer(id,10)]
    end
    ids=id_rows.to_h
    check(id_rows.length==3 && ids.keys.sort==%w[ARENA_SHALOUR GINASIO_SHALOUR SHALOUR] &&
      ids.values.uniq.length==3,"not exactly three detached authored maps")
    town,rink,arena=ids.values_at("SHALOUR","GINASIO_SHALOUR","ARENA_SHALOUR")
    rows=File.readlines("Data/shalour-gym-entry-windows-steps.txt",chomp:true).map do |line|
      op,*row=line.split(",")
      check(row.length==ARITY[op],"malformed native itinerary")
      [op,row.map { |s| Integer(s,10) }]
    end
    entrance=[town,13,9,3,8,rink,14,22,8]
    check(rows.reject { |op,_| op=="W" }==[
      ["D",entrance],["T",entrance],["G",[rink,14,21,1501,8]],["L",[rink,7,11]],
      ["R",[rink,21,11]],["A",[rink,14,3,2,8,arena,9,13,8]],["T",[rink,14,22,1,2,town,13,9,2]]] &&
      COUNTS.all? { |op,n| rows.count { |k,_| k==op }==n },"wrong physical gym/rink itinerary")
    %w[RegionsData.rb Regions.rb KalosOpeningStory.rb KalosPostViola.rb KalosCamphrier.rb
       KalosRouteSeven.rb KalosConnecting.rb KalosAmbrette.rb KalosGlittering.rb
       KalosCyllage.rb KalosCyllageField.rb KalosGeosenge.rb KalosReflection.rb
       KalosShalourGym.rb KalosShalourTower.rb].each { |file| load File.join(game,"Data",file) }
    source=BlueKalosShalourGym
    tower=BlueKalosShalourTower
    source.singleton_class.attr_accessor :qa_messages
    source.qa_messages=[]
    def source.pbMessage(text,*); qa_messages<<text; nil; end
    Game.start_new
    check(!Input.press?(Input::CTRL),"cannot bypass native passability")
    $game_system.encounter_disabled=true
    check($PokemonGlobal.blue_regions.nil?,"region already initialized")
    state=$PokemonGlobal.blue_regions=BlueRegions.new_state("KALOS")
    flags=BlueKalosOpening.flags
    check(flags.empty? && !source.ready? && !source.gym_open?,"invalid fresh native prestate")
    check(BlueRegions.award(state,"KALOS","BUG") && BlueKalosPostViola.r04_open?,"prior Viola checkpoint rejected")
    flags.merge!("sycamore_won"=>true,"sycamore_partner"=>"BULBASAUR","r07_snorlax_result"=>"defeated")
    check(BlueKalosCamphrier.r05_open? && BlueKalosRouteSeven.bridge_open?,"prior R05/R07 checkpoint rejected")
    WINS.each { |key| flags[key]=true }
    flags["glittering_fossil"]="JAWFOSSIL"
    check(BlueKalosCyllage.coast_open? && !BlueKalosCyllageField.route_open?,"wrong prior coast state")
    check(BlueRegions.award(state,"KALOS","CLIFF") && BlueKalosCyllageField.route_open?,"prior Grant checkpoint rejected")
    flare=BlueKalosGeosenge::FLARE_KEYS
    flare.each { |key| flags[key]=true }
    flags["geosenge_korrina_won"]=true
    flags[BlueKalosReflection::R11_DUO_WON]=true # Real native receipt from 46699144832.
    win=tower::RIVAL_WIN
    check(BlueKalosGeosenge.r11_open? && source.flags.equal?(flags) && !source.ready? &&
      !flags.key?(win) && !source.gym_open? && !source.arena_open? && source.wins(flags)==0,
      "prior Shalour arrival already has Tower or gym wins")
    trace("ONLY_PREVIOUSLY_PROVEN_PRIOR_SHALOUR_ARRIVAL")
    badge_bits=$player.badges.dup
    achievements=Marshal.dump(state["achievements"])
    base_flags=flags.keys
    initial_bag=Marshal.dump($bag)
    $map_factory.setup(town)
    $game_player.moveto(1,18)
    scene,old=Scene_Map.new,$scene
    transfers=guide=0
    lanes=[]
    begin
      $scene=scene
      scene.send(:createSpritesets)
      rows.each do |op,row|
        check(at==row[0,3] && at[0]!=arena && $player.badges==badge_bits && source.wins(flags)==0 &&
          !source.ready? && !tower.ready? && !source.arena_open? &&
          $PokemonGlobal.partner.nil? && $game_temp.battle_rules.empty?,"unrelated route state or arena changed")
        @mode=op
        case op
        when "W"
          walk(scene,*row)
        when "D"
          check(!source.gym_open? && !flags.key?(win),"Town gym opened without Tower win")
          deny(scene,row,source,_INTL("Antes de desafiar Korrina no ginásio, vença seu rival na sala do conselho da Torre Mestra."))
          check(!source.gym_open? && at==row[0,3],"Town gym refusal modified original return point")
          trace("TOWN_GYM_DOOR_PHYSICAL_DENIAL_BEFORE_TOWER_WIN")
          flags[win]=true # Only the prior native Tower win from run 46711291760; no gym wins.
          check(tower.gym_open? && source.gym_open? && !source.arena_open?,"previously proven Tower gate did not open only rink")
        when "T"
          check(flags[win]==true && source.gym_open?,"physical gym transfer without prior Tower win")
          transfer(scene,row)
          trace(transfers.zero? ? "GYM_RINK_PHYSICAL_ENTRY_14_22" : "GYM_SOUTH_PHYSICAL_RETURN_SHALOUR_13_9")
          transfers+=1
        when "G"
          e=event(row,0)
          before=source.qa_messages.length
          check(e.name=="KALOS_SHALOUR_CIRCUIT_GUIDE","wrong original Circuit Guide")
          native_action(scene,row)
          check(source.qa_messages[before..]==[_INTL("Percorra as duas pistas e vença os quatro patinadores. A plataforma de Korrina abre quando as quatro vitórias estiverem registradas.")],
            "native guide omitted the real four-skater rule")
          guide+=1
        when "L","R"
          lanes<<op
          trace(op=="L" ? "GYM_AUTHORED_WEST_LANE_7_11" : "GYM_AUTHORED_EAST_LANE_21_11")
        when "A"
          check(flags[win]==true && source.gym_open? && source.wins(flags)==0 && !source.arena_open?,
            "wrong original arena precondition")
          deny(scene,row,source,_INTL("A plataforma está fechada. Treinadores vencidos na pista: {1}/{2}.",0,4))
          trace("ARENA_NORTH_PHYSICAL_DENIAL_0_OF_4_REAL_GYM_WINS")
        end
      end
    ensure
      @mode=nil
      scene.send(:disposeSpritesets)
      $scene=old
    end
    check(transfers==2 && guide==1 && lanes==%w[L R] && at==[town,1,18] &&
      source.gym_open? && !source.arena_open? && source.wins(flags)==0 &&
      Marshal.dump(state["achievements"])==achievements && Marshal.dump($bag)==initial_bag &&
      flags.keys.sort==(base_flags+[win]).sort,
      "wrong native return or unrelated gym progression")
    File.write(File.join(root,"native-proof.txt"),MARKER)
  end

  def self.deny(scene,row,npc,expected)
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
    check(e.starting,"failed to step onto the authored authored guarded door")
    due=System.uptime+8
    loop do
      frame(scene)
      check(at[0]==map,"native refusal unexpectedly transferred player")
      break if npc.qa_messages.length==messages+1 && !e.starting &&
        !$game_system.map_interpreter.running? && !$game_player.moving?
      check(System.uptime<due,"north gate refusal did not finish")
    end
    check(npc.qa_messages[messages..]==[expected],"wrong native refusal message #{npc.qa_messages[messages..].inspect}")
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
