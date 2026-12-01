# Detached native Coumarine Marina and monorail QA, independent from Route 12.
module KalosCoumarineRailWindowsProof
  MARKER="KALOS_WINDOWS_COUMARINE_RAIL_NATIVE_OK:MARINA_STATIONS_ROUNDTRIP_READY_DECLINE_ESCAPE"
  COUNTS={"W"=>36,"T"=>2,"N"=>1,"D"=>1,"U"=>1,"E"=>1}.freeze
  KEYS=%w[COUMARINE_MARINA COUMARINE_ESTACAO_MARINA COUMARINE_ESTACAO_ALTA].freeze
  def self.check(ok,msg); raise "Kalos Coumarine Rail QA: #{msg}" unless ok; end
  def self.at; [$game_map.map_id,$game_player.x,$game_player.y]; end
  def self.trace(s); File.open(@trace,"a") { |f| f.puts(s) }; end
  def self.confirm(text)
    kind=@mode
    check(%w[D U E].include?(kind) && @prompts.none? { |k,_| k==kind },"early/invalid/repeated conductor prompt")
    want=kind=="E" ? _INTL("Embarcar no monotrilho para a Marina?") : _INTL("Embarcar no monotrilho para o Bairro Alto?")
    check(text==want,"wrong native conductor prompt")
    @prompts << [kind,text]
    kind!="D"
  end
  def self.run
    work=File.realpath(ENV.fetch("RUNNER_TEMP"))
    root=File.realpath(ENV.fetch("KALOS_WINDOWS_COUMARINE_RAIL_RESULT")); game=File.realpath(Dir.pwd)
    check(ENV.fetch("GITHUB_ACTIONS")=="true" && ENV.fetch("RUNNER_ENVIRONMENT")=="github-hosted" &&
      root==File.join(work,"Kalos-Windows-QA-result") && game==File.join(work,"Kalos-Windows-Stock") &&
      !defined?(BlueKalosCoumarineRail) && !defined?(BlueRegionTravel) && !defined?(BlueRegionalPolicy) &&
      !defined?(BlueRegions),"requires detached stock Windows")
    @trace=File.join(root,"stages.txt"); trace("STOCK_WINDOWS_BOOT_GAME_SETUP_COMPLETE")
    id_rows=File.readlines("Data/coumarine-rail-windows-ids.txt",chomp:true).map do |line|
      key,id,*extra=line.split(",")
      check(KEYS.include?(key) && id.match?(/\A[1-9][0-9]{0,2}\z/) && extra.empty?,"bad fixture alias")
      [key,Integer(id,10)]
    end
    ids=id_rows.to_h
    check(id_rows.length==3 && ids.keys.sort==KEYS.sort && ids.values.uniq.length==3,"expected three native Coumarine maps")
    marina,lower,upper=ids.values_at(*KEYS)
    rows=File.readlines("Data/coumarine-rail-windows-steps.txt",chomp:true).map do |line|
      op,*row=line.split(",")
      check(COUNTS.key?(op) && row.length==(op=="W" ? 4 : 9),"malformed native itinerary")
      ints=row.map { |s| Integer(s,10) }
      check(ids.value?(ints[0]) && (op=="W" || ids.value?(ints[5])),"out-of-scope map")
      [op,ints]
    end
    up=[lower,9,5,2,8,upper,8,5,2]; down=[upper,8,5,2,8,lower,9,5,2]
    check(rows.reject { |op,_| op=="W" }==[["T",[marina,23,8,2,8,lower,9,13,8]],["N",up],
          ["D",up],["U",up],["E",down],["T",[lower,9,13,1,2,marina,23,8,2]]] &&
          COUNTS.all? { |op,n| rows.count { |k,_| k==op }==n },"wrong native monorail itinerary")
    %w[RegionsData.rb Regions.rb KalosOpeningStory.rb KalosPostViola.rb KalosCamphrier.rb KalosRouteSeven.rb KalosConnecting.rb KalosAmbrette.rb KalosGlittering.rb KalosCyllage.rb KalosCyllageField.rb KalosGeosenge.rb KalosReflection.rb KalosRoute12Surf.rb KalosCoumarineCoast.rb KalosCoumarineRail.rb].each { |f| load File.join(game,"Data",f) }
    rail=BlueKalosCoumarineRail
    Game.start_new
    check(!Input.press?(Input::CTRL) && $PokemonGlobal.blue_regions.nil? && !rail.ready? &&
          !File.exist?("Data/blue-kanto-install.json") && !File.exist?("Data/blue-kalos-r12-surf-ready.txt"),"fresh isolated local checkpoint required")
    $game_system.encounter_disabled=true
    state=$PokemonGlobal.blue_regions=BlueRegions.new_state("KALOS")
    flags=BlueKalosOpening.flags
    check(flags && flags.empty? && rail.flags.nil?,"wrong fresh Coumarine checkpoint")
    check(BlueRegions.award(state,"KALOS","BUG") && BlueKalosPostViola.r04_open?,"prior Viola checkpoint rejected")
    flags.merge!("sycamore_won"=>true,"sycamore_partner"=>"BULBASAUR","r07_snorlax_result"=>"defeated")
    check(BlueKalosCamphrier.r05_open? && BlueKalosRouteSeven.bridge_open?,"prior Sycamore/Route 7 checkpoint rejected")
    %w[glittering_flare_entrance glittering_flare_lower glittering_flare_pair].each { |key| flags[key]=true }
    flags["glittering_fossil"]="JAWFOSSIL"
    check(BlueKalosCyllage.coast_open? && BlueRegions.award(state,"KALOS","CLIFF") && BlueKalosCyllageField.route_open?,"prior fossil/Cyllage checkpoint rejected")
    BlueKalosGeosenge::FLARE_KEYS.each { |key| flags[key]=true }
    flags["geosenge_korrina_won"]=true
    surf=BlueKalosRoute12Surf
    check(BlueKalosGeosenge.r11_open? && rail.flags.equal?(flags) && !surf.ready? && !surf.route_open?,"prior checkpoint did not expose native rail record or improperly opened Route 12")
    flags_before=Marshal.dump(flags)
    trace("COUMARINE_ONLY_PRIOR_VERIFIED_CHECKPOINT_RESTORED_NO_ROUTE_12")
    @prompts=[]
    check(rail.method(:pbConfirmMessage).owner==Object,"not the stock prompt receiver")
    rail.define_singleton_method(:pbConfirmMessage) { |text,*| KalosCoumarineRailWindowsProof.confirm(text) }
    bag_before=Marshal.dump($bag); party_before=Marshal.dump($player.party)
    marker=rail::READY_FILE
    check(!File.exist?(marker) && !File.symlink?(marker),"Coumarine marker already present")
    made=false
    $map_factory.setup(marina); $game_player.moveto(17,12)
    scene,old=Scene_Map.new,$scene
    begin
      $scene=scene; scene.send(:createSpritesets)
      rows.each do |op,row|
        check(at==row[0,3] && Marshal.dump(flags)==flags_before && !surf.ready? && !surf.route_open? && state.equal?($PokemonGlobal.blue_regions) &&
          Marshal.dump($bag)==bag_before && Marshal.dump($player.party)==party_before,"unexpected checkpoint or story mutation")
        @mode=op
        case op
        when "W"; walk(scene,*row)
        when "T"; transfer(scene,row)
        when "N"
          check(!rail.ready? && @prompts.empty?,"platform not cold"); platform(scene,row,false)
          check(@prompts.empty?,"unprepared conductor prompted")
          trace("COUMARINE_NATIVE_OUTBOUND_DENIED_NOT_READY")
          File.open(marker,"wx") { |f| f.write(rail::READY_VALUE) }; made=true
        when "D"
          check(rail.ready?,"QA rail bytes not ready"); platform(scene,row,false)
          check(@prompts.map(&:first)==["D"],"decline did not reach real conductor")
          trace("COUMARINE_NATIVE_OUTBOUND_DECLINED_STAYS_LOWER")
        when "U"
          platform(scene,row,true); check(@prompts.map(&:first)==%w[D U],"outbound did not reach real conductor")
          trace("COUMARINE_NATIVE_CONDUCTOR_MARINA_TO_UPPER")
          File.delete(marker); made=false
        when "E"
          check(!rail.ready?,"descent must be tested without local readiness"); platform(scene,row,true)
          check(@prompts.map(&:first)==%w[D U E],"return did not reach real conductor")
          trace("COUMARINE_NATIVE_DESCENT_ESCAPE_WITHOUT_READY")
        end
      end
    ensure
      @mode=nil
      File.delete(marker) if made && File.file?(marker) && !File.symlink?(marker)
      rail.singleton_class.send(:remove_method,:pbConfirmMessage)
      scene.send(:disposeSpritesets); $scene=old
    end
    check(at==[marina,17,12] && !rail.ready? && Marshal.dump(flags)==flags_before && !surf.ready? && !surf.route_open? &&
          Marshal.dump($bag)==bag_before && Marshal.dump($player.party)==party_before,"failed native roundtrip, cleanup, or isolation")
    File.write(File.join(root,"native-proof.txt"),MARKER)
  end

  def self.platform(scene,row,succeeds)
    map,x,y,_id,d,dest,tx,ty,facing=row
    e=event(row,0)
    rail=BlueKalosCoumarineRail; direction=@mode=="E" ? :harbor : :hill
    check(rail.station_transfer(direction,$game_map)==[e,[0,dest,tx,ty,facing,0]] &&
          $game_player.can_map_transfer_with_follower?,"wrong canonical platform or follower context")
    $game_map.events.each_value(&:clear_starting); $game_player.turn_generic(d)
    check($game_player.check_event_trigger_there([0]) && e.starting,"native conductor action did not start")
    due=System.uptime+8; target=succeeds ? [dest,tx,ty] : [map,x,y]
    loop do
      frame(scene)
      check(succeeds || at==target,"refusal or decline transferred the player")
      done=!e.starting && !$game_system.map_interpreter.running? && !$game_player.moving? && !$game_player.jumping?
      break if done && at==target && (!succeeds || $game_player.direction==facing)
      check(System.uptime<due,"native conductor did not settle to #{target.inspect}, actual #{at.inspect}")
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
