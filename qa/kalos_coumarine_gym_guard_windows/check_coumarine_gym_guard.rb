# Only the native Coumarine gym denial and cold outdoor rival.
module KalosCoumarineGymGuardWindowsProof
  MARKER="KALOS_WINDOWS_COUMARINE_GYM_GUARD_NATIVE_OK:REAL_DOOR_DENIED_RIVAL_NOT_READY"
  COUNTS={"W"=>43,"N"=>1,"D"=>1}.freeze
  KEYS=%w[COUMARINE_ALTA GINASIO_COUMARINE].freeze
  def self.check(ok,msg); raise "Kalos Coumarine Gym Guard QA: #{msg}" unless ok; end
  def self.at; [$game_map.map_id,$game_player.x,$game_player.y]; end
  def self.trace(s); File.open(@trace,"a") { |f| f.puts(s) }; end
  def self.prior_record(state,flags,rail,surf)
    check(BlueRegions.award(state,"KALOS","BUG") && BlueKalosPostViola.r04_open?,"prior Viola checkpoint rejected")
    flags.merge!("sycamore_won"=>true,"sycamore_partner"=>"BULBASAUR","r07_snorlax_result"=>"defeated")
    check(BlueKalosCamphrier.r05_open? && BlueKalosRouteSeven.bridge_open?,"prior Sycamore/Route 7 checkpoint rejected")
    %w[glittering_flare_entrance glittering_flare_lower glittering_flare_pair].each { |key| flags[key]=true }
    flags["glittering_fossil"]="JAWFOSSIL"
    check(BlueKalosCyllage.coast_open? && BlueRegions.award(state,"KALOS","CLIFF") && BlueKalosCyllageField.route_open?,"prior fossil/Cyllage checkpoint rejected")
    BlueKalosGeosenge::FLARE_KEYS.each { |key| flags[key]=true }
    flags["geosenge_korrina_won"]=true
    check(BlueKalosGeosenge.r11_open? && rail.flags.equal?(flags) && !surf.ready? && !surf.route_open?,"prior checkpoint did not expose native rail record or improperly opened Route 12")
  end
  def self.run
    work=File.realpath(ENV.fetch("RUNNER_TEMP"))
    root=File.realpath(ENV.fetch("KALOS_WINDOWS_COUMARINE_GYM_GUARD_RESULT")); game=File.realpath(Dir.pwd)
    check(ENV.fetch("GITHUB_ACTIONS")=="true" && ENV.fetch("RUNNER_ENVIRONMENT")=="github-hosted" &&
      root==File.join(work,"Kalos-Windows-QA-result") && game==File.join(work,"Kalos-Windows-Stock") &&
      !defined?(BlueKalosCoumarineRail) && !defined?(BlueRegionTravel) && !defined?(BlueRegionalPolicy) &&
      !defined?(BlueRegions),"requires detached stock Windows")
    @trace=File.join(root,"stages.txt"); trace("STOCK_WINDOWS_BOOT_GAME_SETUP_COMPLETE")
    id_rows=File.readlines("Data/coumarine-gym-guard-windows-ids.txt",chomp:true).map do |line|
      key,id,*extra=line.split(",")
      check(KEYS.include?(key) && id.match?(/\A[1-9][0-9]{0,2}\z/) && extra.empty?,"bad fixture alias")
      [key,Integer(id,10)]
    end
    ids=id_rows.to_h
    check(id_rows.length==2 && ids.keys.sort==KEYS.sort && ids.values.uniq.length==2,"expected two native Coumarine maps")
    hill,foyer=ids.values_at(*KEYS)
    rows=File.readlines("Data/coumarine-gym-guard-windows-steps.txt",chomp:true).map do |line|
      op,*row=line.split(",")
      check(COUNTS.key?(op) && row.length=={"W"=>4,"N"=>5,"D"=>5}.fetch(op),"malformed native itinerary")
      ints=row.map { |s| Integer(s,10) }
      check(ints[0]==hill,"out-of-scope map")
      [op,ints]
    end
    check(rows.reject { |op,_| op=="W" }==[["N",[hill,27,11,2101,8]],["D",[hill,28,9,3,8]]] &&
          COUNTS.all? { |op,n| rows.count { |k,_| k==op }==n },"wrong authored gym gate itinerary")
    %w[RegionsData.rb Regions.rb KalosOpeningStory.rb KalosPostViola.rb KalosCamphrier.rb KalosRouteSeven.rb KalosConnecting.rb KalosAmbrette.rb KalosGlittering.rb KalosCyllage.rb KalosCyllageField.rb KalosGeosenge.rb KalosReflection.rb KalosRoute12Surf.rb KalosCoumarineCoast.rb KalosCoumarineRail.rb KalosCoumarineGym.rb].each { |f| load File.join(game,"Data",f) }
    rail=BlueKalosCoumarineRail
    Game.start_new
    check(!Input.press?(Input::CTRL) && $PokemonGlobal.blue_regions.nil? && !rail.ready? &&
          !File.exist?("Data/blue-kanto-install.json") && !File.exist?("Data/blue-kalos-r12-surf-ready.txt"),"fresh isolated local checkpoint required")
    $game_system.encounter_disabled=true
    state=$PokemonGlobal.blue_regions=BlueRegions.new_state("KALOS")
    flags=BlueKalosOpening.flags
    check(flags && flags.empty? && rail.flags.nil?,"wrong fresh Coumarine checkpoint")
    surf=BlueKalosRoute12Surf
    gym=BlueKalosCoumarineGym
    prior_record(state,flags,rail,surf)
    check(gym.flags.equal?(flags) && !gym.ready? && !gym.gym_open? && !gym.canopy_open? &&
          !flags.key?("coumarine_rival_won") && !flags.key?("coumarine_ramos_won") &&
          !BlueRegions.local_achievements(state,"KALOS").include?("PLANT"),"cold outdoor Gym state invalid")
    state_before=Marshal.dump(state); bag_before=Marshal.dump($bag); party_before=Marshal.dump($player.party)
    @dialogue=[]
    check(gym.method(:pbMessage).owner==Object,"not the stock message receiver")
    gym.define_singleton_method(:pbMessage) { |text,*| KalosCoumarineGymGuardWindowsProof.record_message(text) }
    $map_factory.setup(hill); $game_player.moveto(9,10)
    scene,old=Scene_Map.new,$scene
    begin
      $scene=scene; scene.send(:createSpritesets)
      rows.each do |op,row|
        check(at==row[0,3] && !gym.ready? && !gym.gym_open? && !gym.canopy_open? &&
          !surf.route_open? && state.equal?($PokemonGlobal.blue_regions) && Marshal.dump(state)==state_before &&
          Marshal.dump($bag)==bag_before && Marshal.dump($player.party)==party_before &&
          $PokemonGlobal.partner.nil? && $game_temp.battle_rules.empty?,"unexpected location, battle or story mutation")
        case op
        when "W"; walk(scene,*row)
        when "N"
          check(@dialogue.empty?,"rival not cold")
          rival_action(scene,row)
          check(@dialogue.empty? && !flags.key?("coumarine_rival_won"),"cold rival invoked battle dialogue or opened Gym")
          trace("COUMARINE_NATIVE_OUTDOOR_RIVAL_REFUSED_WITHOUT_READY")
        when "D"
          deny_door(scene,row,foyer)
          expected=_INTL("Desafie seu rival em frente ao ginásio de Coumarine. A entrada só abre depois que você vencer.")
          check(@dialogue==[expected],"native denied door did not say the precise rival requirement")
          trace("COUMARINE_NATIVE_FOYER_DOOR_DENIED_NO_RIVAL_WIN")
        end
      end
    ensure
      gym.singleton_class.send(:remove_method,:pbMessage)
      scene.send(:disposeSpritesets); $scene=old
    end
    check(at==[hill,9,10] && !gym.gym_open? && !gym.canopy_open? &&
          Marshal.dump(state)==state_before && Marshal.dump($bag)==bag_before &&
          Marshal.dump($player.party)==party_before,"failed native refusal isolation")
    File.write(File.join(root,"native-proof.txt"),MARKER)
  end

  def self.record_message(text)
    @dialogue << text
  end

  def self.rival_action(scene,row)
    e=event(row,0)
    check(e.name=="KALOS_COUMARINE_RIVAL" && e.list.map { |c| [c.code,c.parameters] }==
          [[355,["BlueKalosCoumarineGym.rival"]],[0,[]]],"wrong authored rival action")
    $game_map.events.each_value(&:clear_starting); $game_player.turn_generic(row[4])
    check($game_player.check_event_trigger_there([0]) && e.starting,"native rival action did not start")
    due=System.uptime+8
    loop do
      frame(scene)
      check(at==row[0,3],"rival moved the player")
      break if !e.starting && !$game_system.map_interpreter.running?
      check(System.uptime<due,"native cold rival action did not settle")
    end
  end

  def self.deny_door(scene,row,foyer)
    map,x,y,_id,d=row
    e=event(row,1)
    check(e.name=="Kalos Portal GINASIO_COUMARINE" &&
      e.list.map { |c| [c.code,c.indent,c.parameters] }==
      [[111,0,[12,"BlueKalosCoumarineGym.gym_open?"]],[201,1,[0,foyer,14,22,8,0]],
       [0,1,[]],[411,0,[]],[355,1,["BlueKalosCoumarineGym.gym_blocked"]],[0,1,[]],[412,0,[]],[0,0,[]]],
       "wrong authored rival-gated Gym door")
    $game_map.events.each_value(&:clear_starting)
    check($game_player.passable?(x,y,d),"authored touch doorway not approachable")
    $game_player.move_generic(d,true)
    due=System.uptime+4
    until e.starting || System.uptime>=due
      break unless $game_player.moving? || $game_player.jumping?
      Graphics.update; $game_player.update
    end
    check(e.starting,"did not step on real Gym doorway")
    due=System.uptime+8
    loop do
      frame(scene)
      check($game_map.map_id==map,"native refusal unexpectedly entered foyer")
      break if !e.starting && !$game_system.map_interpreter.running? && !$game_player.moving? && !$game_player.jumping?
      check(System.uptime<due,"native gym refusal did not settle")
    end
    check(at==[map,28,8],"refusal did not settle on original outdoor threshold")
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
end
