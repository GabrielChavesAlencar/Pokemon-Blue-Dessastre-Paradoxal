# Only the two authored uphill doors and the original guarded street sign.
module KalosCoumarineHillWindowsProof
  MARKER="KALOS_WINDOWS_COUMARINE_HILL_NATIVE_OK:UPPER_DOORS_HILL_SIGN_RECORD_ROUNDTRIP"
  COUNTS={"W"=>36,"T"=>2,"N"=>1,"S"=>1}.freeze
  KEYS=%w[COUMARINE_ESTACAO_ALTA COUMARINE_ALTA].freeze
  def self.check(ok,msg); raise "Kalos Coumarine Hill QA: #{msg}" unless ok; end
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
    root=File.realpath(ENV.fetch("KALOS_WINDOWS_COUMARINE_HILL_RESULT")); game=File.realpath(Dir.pwd)
    check(ENV.fetch("GITHUB_ACTIONS")=="true" && ENV.fetch("RUNNER_ENVIRONMENT")=="github-hosted" &&
      root==File.join(work,"Kalos-Windows-QA-result") && game==File.join(work,"Kalos-Windows-Stock") &&
      !defined?(BlueKalosCoumarineRail) && !defined?(BlueRegionTravel) && !defined?(BlueRegionalPolicy) &&
      !defined?(BlueRegions),"requires detached stock Windows")
    @trace=File.join(root,"stages.txt"); trace("STOCK_WINDOWS_BOOT_GAME_SETUP_COMPLETE")
    id_rows=File.readlines("Data/coumarine-hill-windows-ids.txt",chomp:true).map do |line|
      key,id,*extra=line.split(",")
      check(KEYS.include?(key) && id.match?(/\A[1-9][0-9]{0,2}\z/) && extra.empty?,"bad fixture alias")
      [key,Integer(id,10)]
    end
    ids=id_rows.to_h
    check(id_rows.length==2 && ids.keys.sort==KEYS.sort && ids.values.uniq.length==2,"expected two native Coumarine maps")
    upper,hill=ids.values_at(*KEYS)
    rows=File.readlines("Data/coumarine-hill-windows-steps.txt",chomp:true).map do |line|
      op,*row=line.split(",")
      check(COUNTS.key?(op) && row.length=={"W"=>4,"T"=>9,"N"=>5,"S"=>5}.fetch(op),"malformed native itinerary")
      ints=row.map { |s| Integer(s,10) }
      check(ids.value?(ints[0]) && (op!="T" || ids.value?(ints[5])),"out-of-scope map")
      [op,ints]
    end
    sign=[hill,18,11,2001,8]
    check(rows.reject { |op,_| op=="W" }==[["T",[upper,8,11,1,2,hill,9,10,2]],
          ["N",sign],["S",sign],["T",[hill,9,10,1,8,upper,8,11,8]]] &&
          COUNTS.all? { |op,n| rows.count { |k,_| k==op }==n },"wrong authored hill itinerary")
    %w[RegionsData.rb Regions.rb KalosOpeningStory.rb KalosPostViola.rb KalosCamphrier.rb KalosRouteSeven.rb KalosConnecting.rb KalosAmbrette.rb KalosGlittering.rb KalosCyllage.rb KalosCyllageField.rb KalosGeosenge.rb KalosReflection.rb KalosRoute12Surf.rb KalosCoumarineCoast.rb KalosCoumarineRail.rb].each { |f| load File.join(game,"Data",f) }
    rail=BlueKalosCoumarineRail
    Game.start_new
    check(!Input.press?(Input::CTRL) && $PokemonGlobal.blue_regions.nil? && !rail.ready? &&
          !File.exist?("Data/blue-kanto-install.json") && !File.exist?("Data/blue-kalos-r12-surf-ready.txt"),"fresh isolated local checkpoint required")
    $game_system.encounter_disabled=true
    state=$PokemonGlobal.blue_regions=BlueRegions.new_state("KALOS")
    flags=BlueKalosOpening.flags
    check(flags && flags.empty? && rail.flags.nil?,"wrong fresh Coumarine checkpoint")
    surf=BlueKalosRoute12Surf
    flags_before=Marshal.dump(flags)
    stated_before=Marshal.dump(state)
    @dialogue=[]
    check(rail.method(:pbMessage).owner==Object,"not the stock message receiver")
    rail.define_singleton_method(:pbMessage) { |text,*| KalosCoumarineHillWindowsProof.record_message(text) }
    bag_before=Marshal.dump($bag); party_before=Marshal.dump($player.party)
    $map_factory.setup(upper); $game_player.moveto(8,5)
    scene,old=Scene_Map.new,$scene
    begin
      $scene=scene; scene.send(:createSpritesets)
      rows.each do |op,row|
        check(at==row[0,3] && flags_before==Marshal.dump(flags) && stated_before==Marshal.dump(state) &&
          !rail.ready? && !surf.ready? && !surf.route_open? && state.equal?($PokemonGlobal.blue_regions) &&
          Marshal.dump($bag)==bag_before && Marshal.dump($player.party)==party_before,"unexpected map, readiness or story mutation")
        case op
        when "W"; walk(scene,*row)
        when "T"
          transfer(scene,row)
          trace(row[5]==hill ? "COUMARINE_NATIVE_DOOR_TO_HILL_WITHOUT_RAIL_READY" : "COUMARINE_NATIVE_DOOR_BACK_TO_UPPER")
        when "N"
          check(rail.flags.nil? && @dialogue.empty?,"sign not cold")
          signed(scene,row)
          check(@dialogue.empty?,"guarded sign spoke without a regional story record")
          trace("COUMARINE_NATIVE_HILL_SIGN_SILENT_WITHOUT_RECORD")
        when "S"
          prior_record(state,flags,rail,surf)
          flags_before=Marshal.dump(flags)
          stated_before=Marshal.dump(state)
          signed(scene,row)
          expected=_INTL("Bairro Alto. O Centro Pokémon fica a leste. Para voltar à Marina, entre na estação a oeste e fale com a atendente.")
          check(@dialogue==[expected],"authored hill directions absent, repeated or changed")
          trace("COUMARINE_NATIVE_HILL_SIGN_DIRECTIONS_ONCE")
        end
      end
    ensure
      rail.singleton_class.send(:remove_method,:pbMessage)
      scene.send(:disposeSpritesets); $scene=old
    end
    check(at==[upper,8,5] && !rail.ready? && !surf.route_open? &&
          Marshal.dump(flags)==flags_before && Marshal.dump(state)==stated_before &&
          Marshal.dump($bag)==bag_before && Marshal.dump($player.party)==party_before,"failed native hill roundtrip, cleanup or isolation")
    File.write(File.join(root,"native-proof.txt"),MARKER)
  end

  def self.record_message(text)
    @dialogue << text
  end

  def self.signed(scene,row)
    e=event(row,0)
    check(e.name=="KALOS_COUMARINE_HILL_SIGN" && e.list.map { |c| [c.code,c.parameters] }==
          [[355,["BlueKalosCoumarineRail.hill_sign"]],[0,[]]],"wrong authored directional sign action")
    $game_map.events.each_value(&:clear_starting); $game_player.turn_generic(row[4])
    check($game_player.check_event_trigger_there([0]) && e.starting,"native sign action did not start")
    due=System.uptime+8
    loop do
      frame(scene)
      check(at==row[0,3],"sign moved the player")
      break if !e.starting && !$game_system.map_interpreter.running?
      check(System.uptime<due,"native sign action did not settle")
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
