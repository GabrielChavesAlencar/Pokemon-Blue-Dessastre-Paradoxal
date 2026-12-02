# Authored north Route 13 dust: native movement, RGSS render and lifecycle.
module KalosR13DustWindowsProof
  MARKER="KALOS_WINDOWS_R13_DUST_NATIVE_OK:PLANT_ROUTE_FIVE_REAL_STEPS_RENDER_MOUND_EXIT_DISPOSE_PHYSICAL_RETURN"
  COUNTS={"W"=>40,"T"=>2,"Z"=>5,"Q"=>1}.freeze
  KEYS=%w[COUMARINE_ALTA R13_NORTE].freeze
  ZONES=[[8,10,12,12],[18,8,20,10],[18,15,22,17]].freeze
  def self.check(ok,msg); raise "Kalos R13 dust QA: #{msg}" unless ok; end
  def self.at; [$game_map.map_id,$game_player.x,$game_player.y]; end
  def self.trace(s); File.open(@trace,"a") { |f| f.puts(s) }; end
  def self.read(dust,key); dust.instance_variable_get(key); end

  def self.run
    work=File.realpath(ENV.fetch("RUNNER_TEMP"))
    root=File.realpath(ENV.fetch("KALOS_WINDOWS_R13_DUST_RESULT")); game=File.realpath(Dir.pwd)
    check(ENV.fetch("GITHUB_ACTIONS")=="true" && ENV.fetch("RUNNER_ENVIRONMENT")=="github-hosted" &&
      root==File.join(work,"Kalos-Windows-QA-result") && game==File.join(work,"Kalos-Windows-Stock") &&
      !defined?(BlueKalosR13Dust) && !defined?(BlueRegionalPolicy) && !defined?(BlueRegions),"requires detached stock Windows")
    @trace=File.join(root,"stages.txt"); trace("STOCK_WINDOWS_BOOT_GAME_SETUP_COMPLETE")
    source=File.readlines("Data/r13-dust-windows-ids.txt",chomp:true).map do |line|
      key,id,*extra=line.split(",")
      check(KEYS.include?(key) && id.match?(/\A[1-9][0-9]{0,2}\z/) && extra.empty?,"bad fixture alias")
      [key,Integer(id,10)]
    end
    ids=source.to_h
    check(source.length==2 && ids.keys==KEYS && ids.values.uniq.length==2,"wrong two original map scope")
    hill,north=ids.values_at(*KEYS)
    steps=File.readlines("Data/r13-dust-windows-steps.txt",chomp:true).map do |line|
      op,*row=line.split(",")
      check(COUNTS.key?(op) && row.length==(op=="T" ? 9 : 4),"bad dust itinerary")
      ints=row.map { |v| Integer(v,10) }
      check(ids.value?(ints.first) && (op!="T" || ids.value?(ints[5])),"out-of-scope map")
      [op,ints]
    end
    enter=[hill,18,22,4,2,north,13,1,2]; leave=[north,13,1,1,8,hill,18,22,8]
    spec=[["T",enter],["Z",[north,12,9,2]],["Z",[north,12,10,4]],["Z",[north,11,10,2]],
      ["Z",[north,11,11,6]],["Z",[north,12,11,8]],["Q",[north,12,10,8]],["T",leave]]
    check(steps.reject { |op,_| op=="W" }==spec &&
      COUNTS.all? { |op,n| steps.count { |k,_| k==op }==n },"wrong original dune itinerary")
    %w[RegionsData.rb Regions.rb KalosOpeningStory.rb KalosPostViola.rb KalosCamphrier.rb KalosRouteSeven.rb KalosConnecting.rb KalosAmbrette.rb KalosGlittering.rb KalosCyllage.rb KalosCyllageField.rb KalosGeosenge.rb KalosReflection.rb KalosRoute12Surf.rb KalosCoumarineCoast.rb KalosCoumarineRail.rb KalosCoumarineGym.rb KalosRoute13Fly.rb KalosPowerPlant.rb KalosR13DustBindings.rb KalosR13Dust.rb].each { |f| load File.join(game,"Data",f) }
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
    gym=BlueKalosCoumarineGym; route=BlueKalosRoute13Fly
    check(BlueRegions.award(state,"KALOS","RUMBLE"),"prior Rumble receipt rejected")
    flags.merge!("coumarine_rival_won"=>true,"coumarine_trellis_west"=>true,"coumarine_trellis_east"=>true)
    marker=route::READY_FILE
    check(gym.flags.equal?(flags) && route.flags.equal?(flags) && !gym.plant_open? && !route.route_open? &&
      !route.ready? && !File.exist?(marker) && !File.symlink?(marker) && fly_disabled?(route),
      "cold Route 13 must deny without Plant; no shared Fly policy or bindings")
    dust=BlueKalosR13Dust; power=BlueKalosPowerPlant
    check(BlueKalosR13DustBindings::ZONES=={north=>ZONES} &&
      BlueKalosR13DustBindings::DIRTS==[[40,:DUGTRIO,26,28],[40,:TRAPINCH,26,28],[20,:GIBLE,26,28]] &&
      BlueKalosR13DustBindings::DIRTS.all? { |_,species,_,_| GameData::Species.try_get(species) } &&
      dust::STEPS_TO_MOUND==5 && dust::MOUND_STEPS==11 && !dust.ready? && !dust.install,
      "exact author dust table or readiness preflight changed")
    check(BlueRegions.award(state,"KALOS","PLANT"),"prior Ramos Plant receipt rejected")
    flags["coumarine_ramos_won"]=true
    check(gym.plant_open? && route.route_open? && power.flags.equal?(flags) && !power.ready? &&
      power.crisis_phase==:power_cut && !route.ready? && fly_disabled?(route),
      "verified prior gate rejected or a nonlocal policy started")
    $player.party.replace([Pokemon.new(:CHESPIN,15)])
    state_copy=Marshal.load(Marshal.dump(state)); badges=$player.badges.dup
    bag=Marshal.dump($bag); party=Marshal.dump($player.party); money=$player.money
    burn=$bag.quantity(:BURNHEAL); weather=$game_screen.weather_type
    mark=dust::READY_FILE
    check(!File.exist?(mark) && !File.symlink?(mark),"dust marker already present")
    $map_factory.setup(hill); $game_player.moveto(19,12)
    scene,old=Scene_Map.new,$scene
    visited=[]; entered=0; cleared=false; rendered=nil; bitmap=nil
    begin
      $scene=scene; scene.send(:createSpritesets)
      File.open(mark,"wx") { |f| f.write(dust::READY_VALUE) }
      check(dust.ready? && dust.install && Game_Player.ancestors.count(dust::LocalGust)==1 && !dust.route_map,
        "original scoped dust hook installation failed or leaked to Coumarine")
      trace("KALOS_NATIVE_R13_DUST_PRIOR_PLANT_RECEIPT_RESTORED_NOT_REPLAYED")
      steps.each do |op,row|
        check(at==row[0,3] && $scene.equal?(scene) && $PokemonGlobal.blue_regions.equal?(state) &&
          state.eql?(state_copy) && $player.badges==badges && Marshal.dump($bag)==bag && Marshal.dump($player.party)==party &&
          $player.money==money && $game_screen.weather_type==weather && $bag.quantity(:BURNHEAL)==burn &&
          $PokemonGlobal.partner.nil? && $game_temp.battle_rules.empty? && !power.ready? &&
          power.crisis_phase==:power_cut && fly_disabled?(route) && !surf.route_open?,
          "op=#{op} unexpected map, inventory, weather or policy state actual=#{at.inspect}")
        case op
        when "T"
          gate(row,north) if row==enter
          transfer(scene,row); frame(scene); visited<<$game_map.map_id
          check((row==enter ? dust.route_map&.first.equal?($game_map) : dust.route_map.nil?) &&
            !read(dust,:@mound) && !read(dust,:@sprite),"native dust scope did not follow physical map transition")
        when "W"
          walk(scene,*row); frame(scene)
          check(!read(dust,:@mound) && !read(dust,:@sprite) && !read(dust,:@pending),
            "dust spawned outside the original rectangle")
        when "Z"
          walk(scene,*row); frame(scene); entered+=1
          check(dust.zone(ZONES,at[1,2])==ZONES.first && !read(dust,:@pending),"wrong true dust terrain")
          trace("KALOS_NATIVE_R13_DUST_ZONE_STEP #{entered} native_count=#{read(dust,:@steps).inspect}")
          if entered<5
            check(read(dust,:@steps)==entered && !read(dust,:@mound) && !read(dust,:@sprite),"mound spawned before the fifth actual step")
          else
            mound=read(dust,:@mound); rendered=read(dust,:@sprite); bitmap=rendered&.bitmap
            check(mound.is_a?(Hash) && mound[:rect]==ZONES.first && mound[:life]==11 &&
              dust.zone(ZONES,mound[:position])==ZONES.first && dust.distance(mound[:position],at[1,2])>=2 &&
              rendered.is_a?(Sprite) && !rendered.disposed? && bitmap.is_a?(Bitmap) && !bitmap.disposed? &&
              bitmap.width==20 && bitmap.height==12 && bitmap.get_pixel(1,9).alpha>0,
              "no live native dust mound/render at exact fifth step")
          end
        when "Q"
          check(entered==5 && rendered && bitmap,"native pre-exit mound proof missing")
          walk(scene,*row); frame(scene)
          check(!dust.zone(ZONES,at[1,2]) && !read(dust,:@mound) && !read(dust,:@sprite) &&
            !read(dust,:@pending) && rendered.disposed? && bitmap.disposed?,"native exit did not dispose only the dust resources")
          cleared=true
        end
      end
      check(cleared && visited==[north,hill] && at==[hill,19,12] && dust.route_map.nil?,
        "authored dry return or native dust disposal incomplete")
    ensure
      File.delete(mark) if File.file?(mark) && !File.symlink?(mark)
      scene.send(:disposeSpritesets); $scene=old
    end
    check(state.eql?(state_copy) && !dust.ready? && !route.ready? &&
      !defined?(BlueKalosPowerGenerator) && !defined?(BlueKalosBallFactory),
      "unexpected readiness or nonlocal progression after disposal")
    File.write(File.join(root,"native-proof.txt"),MARKER)
  end

  def self.fly_disabled?(route)
    !defined?(BlueRegionalPolicy) && !defined?(BlueKalosFlyBindings) &&
      !File.exist?(route::POLICY_FILE) && !File.symlink?(route::POLICY_FILE) &&
      !route.policy_enabled? && route.field_result==:unavailable
  end

  def self.gate(row,north)
    e=event(row,1)
    check(e.name=="Kalos Portal R13_NORTE" && e.list.map { |c| [c.code,c.indent,c.parameters] }==
      [[111,0,[12,"BlueKalosRoute13Fly.route_open?"]],[201,1,[0,north,13,1,2,0]],
       [0,1,[]],[411,0,[]],[355,1,["BlueKalosRoute13Fly.route_blocked"]],[0,1,[]],[412,0,[]],[0,0,[]]],
       "wrong original Plant-only route gate")
    e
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
