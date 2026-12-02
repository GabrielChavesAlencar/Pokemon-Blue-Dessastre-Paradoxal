# Original Laverre south square, tree plaza and Pokémon Center nurse.
module KalosLaverreCenterWindowsProof
  MARKER="KALOS_WINDOWS_LAVERRE_CENTER_NATIVE_OK:PLAZA_DISTRICT_CLINIC_DECLINE_REAL_FULL_HEAL_RETURN"
  COUNTS={"W"=>92,"T"=>4,"D"=>1,"H"=>1}.freeze
  KEYS=%w[LAVERRE_ENTRADA LAVERRE_CENTRO CENTRO_POKEMON_LAVERRE].freeze
  def self.check(ok,msg); raise "Kalos Laverre Center QA: #{msg}" unless ok; end
  def self.at; [$game_map.map_id,$game_player.x,$game_player.y]; end
  def self.trace(s); File.open(@trace,"a") { |f| f.puts(s) }; end
  def self.run
    work=File.realpath(ENV.fetch("RUNNER_TEMP"))
    root=File.realpath(ENV.fetch("KALOS_WINDOWS_LAVERRE_CENTER_RESULT")); game=File.realpath(Dir.pwd)
    check(ENV.fetch("GITHUB_ACTIONS")=="true" && ENV.fetch("RUNNER_ENVIRONMENT")=="github-hosted" &&
      root==File.join(work,"Kalos-Windows-QA-result") && game==File.join(work,"Kalos-Windows-Stock") &&
      !defined?(BlueKalosCoumarineRail) && !defined?(BlueRegionTravel) && !defined?(BlueRegionalPolicy) &&
      !defined?(BlueRegions),"requires detached stock Windows")
    @trace=File.join(root,"stages.txt"); trace("STOCK_WINDOWS_BOOT_GAME_SETUP_COMPLETE")
    id_rows=File.readlines("Data/laverre-center-windows-ids.txt",chomp:true).map do |line|
      key,id,*extra=line.split(",")
      check(KEYS.include?(key) && id.match?(/\A[1-9][0-9]{0,2}\z/) && extra.empty?,"bad fixture alias")
      [key,Integer(id,10)]
    end
    ids=id_rows.to_h
    check(id_rows.length==3 && ids.keys.sort==KEYS.sort && ids.values.uniq.length==3,"expected exact plaza/district/clinic endpoints")
    plaza,district,clinic=ids.values_at(*KEYS)
    rows=File.readlines("Data/laverre-center-windows-steps.txt",chomp:true).map do |line|
      op,*row=line.split(",")
      check(COUNTS.key?(op) && row.length=={"W"=>4,"T"=>9,"D"=>5,"H"=>5}.fetch(op),"malformed native itinerary")
      ints=row.map { |s| Integer(s,10) }
      check(ids.value?(ints[0]) && (op!="T" || ids.value?(ints[5])),"out-of-scope map")
      [op,ints]
    end
    plaza_to_district=[plaza,12,1,2,8,district,17,23,8]
    clinic_entry=[district,26,8,3,8,clinic,9,10,8]
    nurse=[clinic,9,5,3201,8]
    clinic_exit=[clinic,9,10,1,2,district,26,8,2]
    district_exit=[district,17,23,1,2,plaza,12,1,2]
    check(rows.reject { |op,_| op=="W" }==[["T",plaza_to_district],["T",clinic_entry],["D",nurse],["H",nurse],
      ["T",clinic_exit],["T",district_exit]] && COUNTS.all? { |op,n| rows.count { |k,_| k==op }==n },
      "wrong authored Laverre Center itinerary")
    %w[RegionsData.rb Regions.rb KalosOpeningStory.rb KalosPostViola.rb KalosCamphrier.rb KalosRouteSeven.rb KalosConnecting.rb KalosAmbrette.rb KalosGlittering.rb KalosCyllage.rb KalosCyllageField.rb KalosGeosenge.rb KalosReflection.rb KalosRoute12Surf.rb KalosCoumarineCoast.rb KalosCoumarineRail.rb KalosCoumarineGym.rb KalosRoute13Fly.rb KalosPowerPlant.rb KalosPowerGenerator.rb KalosLumioseNorth.rb KalosPrismTower.rb KalosLaverreTrail.rb KalosLaverreServices.rb].each { |f| load File.join(game,"Data",f) }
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
    route=BlueKalosRoute13Fly
    power=BlueKalosPowerPlant; gen=BlueKalosPowerGenerator
    check(BlueRegions.award(state,"KALOS","RUMBLE") && BlueRegions.award(state,"KALOS","PLANT"),"previous badges rejected")
    flags.merge!("coumarine_rival_won"=>true,"coumarine_trellis_west"=>true,"coumarine_trellis_east"=>true,
      "coumarine_ramos_won"=>true,"r13_north_burn_heal"=>true,
      power::TRAINERS[:bridge][2]=>true,power::PASS=>true,power::TRAINERS[:entrance][2]=>true,
      power::TRAINERS[:corridor][2]=>true)
    gen::WING.each { |key| flags[gen::TRAINERS.fetch(key)[3]]=true }
    admin_key=gen::TRAINERS.fetch(:admin)[3]; aliana_key=gen::TRAINERS.fetch(:aliana)[3]
    flags[admin_key]=true; flags[aliana_key]=true # Only prior hosted receipts, not replayed here.
    check(power.flags.equal?(flags) && gen.flags.equal?(flags) && route.route_open? &&
      !gen.ready? && !power.ready? && gen::WING.all? { |key| gen.won?(flags,key) } &&
      gen.won?(flags,:admin) && gen.won?(flags,:aliana) && !gen.power_online?,"previous gallery and command receipts are wrong")
    north=BlueKalosLumioseNorth; tower=BlueKalosPrismTower; laverre=BlueKalosLaverreTrail
    services=BlueKalosLaverreServices
    check(north.state.equal?(state) && tower.flags.equal?(flags) && laverre.flags.equal?(flags) && services.flags.equal?(flags) &&
      !north.ready? && !tower.ready? && !laverre.ready? && !laverre.route_open? && !services.ready? &&
      !defined?(BlueKalosLumioseCabBindings) && !defined?(BlueKalosMountainDex) &&
      !defined?(BlueKalosLaverreGym) && !defined?(BlueKalosBallFactory),
      "unexpected optional or late city payload installed")
    flags[gen::GRID]=gen::TRANSMITTING
    keys=(0...4).map { |i| tower.key(i) }
    win="prism_clemont_won"
    check((keys+[win,"prism_tm24_received",laverre::RIVAL_RECEIPT,laverre::TREVOR_COMPARISON]).none? { |k| flags.key?(k) } &&
      !BlueRegions.local_achievements(state,"KALOS").include?("VOLTAGE"),"fresh earlier plot state required")
    keys.each { |key| flags[key]=true }
    check(BlueRegions.award(state,"KALOS","VOLTAGE"),"verified regional badge cannot be restored")
    flags[win]=true # Restore exact prior progression only.
    snapshot=Marshal.dump(flags)
    achievements=Marshal.dump(state["achievements"])
    lead=Pokemon.new(:CHESPIN,15)
    check(lead.hp>=18 && lead.moves.first && lead.moves.first.pp>1 && GameData::Status.exists?(:PARALYSIS),
      "native health test subject incomplete")
    lead.hp-=17
    lead.status=:PARALYSIS
    lead.moves.first.pp-=1
    $player.party.replace([lead])
    hurt=health(lead)
    healed_target=[lead.totalhp,:NONE,0,lead.moves.map { |m| [m.id,m.total_pp,m.total_pp] }]
    vitality=nil
    identity=[lead.species,lead.level,lead.personalID,lead.form,lead.item_id]
    check(hurt[0]==lead.totalhp-17 && hurt[1]==:PARALYSIS && hurt[3][0][1]==hurt[3][0][2]-1 &&
      hurt!=healed_target && $player.able_pokemon_count==1,"native injury fixture ineffective")
    vitality=hurt
    bag=Marshal.dump($bag); badges=$player.badges.dup; money=$player.money; money_stat=$stats.battle_money_gained
    @dialogue=[]; @prompts=[]
    check(services.method(:pbMessage).owner==Object && services.method(:pbConfirmMessage).owner==Object,
      "stock service dialogue unavailable")
    services.define_singleton_method(:pbMessage) { |text,*| KalosLaverreCenterWindowsProof.record(text) }
    services.define_singleton_method(:pbConfirmMessage) { |text,*| KalosLaverreCenterWindowsProof.confirm(text) }
    marks={power::READY_FILE=>power::READY_VALUE,gen::READY_FILE=>gen::READY_VALUE,north::READY_FILE=>north::READY_VALUE,
           tower::READY_FILE=>tower::READY_VALUE,laverre::READY_FILE=>laverre::READY_VALUE,
           services::READY_FILE=>services::READY_VALUE}
    check(marks.keys.none? { |p| File.exist?(p) || File.symlink?(p) },"local markers already exist")
    $map_factory.setup(plaza); $game_player.moveto(12,16)
    scene,old=Scene_Map.new,$scene
    visits=[]
    healed_text=_INTL("Sua equipe está recuperada.")
    begin
      $scene=scene; scene.send(:createSpritesets)
      marks.each { |p,val| File.open(p,"wx") { |f| f.write(val) } }
      check(gen.combat_complete? && gen.power_online? && tower.voltage_open? && laverre.route_open? && services.ready?,
        "prior native Laverre arrival does not match actual local claims")
      trace("KALOS_NATIVE_LAVERRE_CENTER_PRIOR_JOURNEY_RESTORED_NOT_REPLAYED")
      rows.each do |op,row|
        @mode=op
        invariants={
          map: at==row[0,3], shared: state.equal?($PokemonGlobal.blue_regions) && north.state.equal?(state) &&
            tower.flags.equal?(flags) && services.flags.equal?(flags),
          flags: Marshal.dump(flags)==snapshot, readiness: power.ready? && gen.ready? && north.ready? && tower.ready? &&
            laverre.ready? && services.ready?,
          prior: gen.power_online? && north.north_open? && tower.arena_open? && tower.voltage_open? && laverre.route_open?,
          badges: $player.badges==badges && Marshal.dump(state["achievements"])==achievements,
          optional_absent: !flags.key?(laverre::RIVAL_RECEIPT) && !flags.key?(laverre::TREVOR_COMPARISON) &&
            !flags.key?("laverre_gengarite_received") && !defined?(BlueKalosMountainDex) && !defined?(BlueKalosLaverreGym) &&
            !defined?(BlueKalosBallFactory),
          unrelated: fly_disabled?(route) && !defined?(BlueKalosLumioseCabBindings) &&
            !route.ready? && !surf.ready? && !surf.route_open?,
          inventory: Marshal.dump($bag)==bag, party: $player.party==[lead] &&
            [lead.species,lead.level,lead.personalID,lead.form,lead.item_id]==identity && health(lead)==vitality,
          payout: $player.money==money && $stats.battle_money_gained==money_stat,
          battle: $scene.equal?(scene) && $PokemonGlobal.partner.nil? && $game_temp.battle_rules.empty?
        }
        invalid=invariants.reject { |_,ok| ok }.keys
        check(invalid.empty?,"op=#{op} at=#{at.inspect} expected=#{row[0,3].inspect} failed=#{invalid.inspect}")
        case op
        when "W"; walk(scene,*row)
        when "D"
          check(visits==[district,clinic] && @prompts.empty? && @dialogue.empty?,"nurse not fresh in native clinic")
          native_action(scene,row,"KALOS_LAVERRE_NURSE","heal")
          check(@prompts==["D"] && @dialogue.empty? && health(lead)==hurt,"decline changed native HP/status/PP")
          trace("KALOS_NATIVE_LAVERRE_CENTER_DECLINE_NO_HEAL")
        when "H"
          native_action(scene,row,"KALOS_LAVERRE_NURSE","heal")
          check(@prompts==%w[D H] && @dialogue==[healed_text] && health(lead)==healed_target,
            "author nurse did not restore all real HP/status/PP through stock player")
          vitality=healed_target
          trace("KALOS_NATIVE_LAVERRE_CENTER_REAL_FREE_HP_STATUS_PP_HEALED")
        when "T"
          expected={
            plaza_to_district=>["LAVERRE_CENTRO",district,17,23,8],
            clinic_entry=>["CENTRO_POKEMON_LAVERRE",clinic,9,10,8],
            clinic_exit=>["LAVERRE_CENTRO",district,26,8,2],
            district_exit=>["LAVERRE_ENTRADA",plaza,12,1,2]
          }.fetch(row)
          verify_direct(row,*expected)
          transfer(scene,row); visits<<$game_map.map_id
        end
      end
      check(@dialogue==[healed_text] && vitality==healed_target && health(lead)==healed_target &&
        Marshal.dump(flags)==snapshot,"native clinic roundtrip or healed state not retained")
    ensure
      @mode=nil
      marks.keys.each { |p| File.delete(p) if File.file?(p) && !File.symlink?(p) }
      services.singleton_class.send(:remove_method,:pbMessage,:pbConfirmMessage)
      scene.send(:disposeSpritesets); $scene=old
    end
    check(visits==[district,clinic,district,plaza] && at==[plaza,12,16] && !services.ready? && !laverre.ready? &&
          !laverre.route_open? && !north.ready? && !tower.ready? && !gen.ready? && !power.ready? &&
          fly_disabled?(route) && health(lead)==healed_target && Marshal.dump($bag)==bag && Marshal.dump(flags)==snapshot &&
          $player.money==money && $stats.battle_money_gained==money_stat && $player.badges==badges &&
          Marshal.dump(state["achievements"])==achievements,"failed native clinic, return or cleanup")
    File.write(File.join(root,"native-proof.txt"),MARKER)
  end

  def self.record(text)
    @dialogue<<text
  end

  def self.confirm(text)
    check(text==_INTL("Enfermeira: Quer descansar seus Pokémon?") &&
      ((@mode=="D" && @prompts.empty?) || (@mode=="H" && @prompts==["D"])), "unexpected original nurse confirmation")
    @prompts<<@mode
    @mode=="H"
  end

  def self.health(pokemon)
    [pokemon.hp,pokemon.status,pokemon.statusCount,pokemon.moves.map { |m| [m.id,m.pp,m.total_pp] }]
  end

  def self.fly_disabled?(route)
    !defined?(BlueRegionalPolicy) && !defined?(BlueKalosFlyBindings) &&
      !File.exist?(route::POLICY_FILE) && !File.symlink?(route::POLICY_FILE) &&
      !route.policy_enabled? && route.field_result==:unavailable
  end

  def self.verify_direct(row,target,dest,tx,ty,facing)
    e=event(row,1)
    check(e.name=="Kalos Portal #{target}" && e.list.map { |c| [c.code,c.indent,c.parameters] }==
          [[201,0,[0,dest,tx,ty,facing,0]],[0,0,[]]],"authored pure walking port changed or requires an optional event")
  end

  def self.native_action(scene,row,name,handler)
    e=event(row,0)
    check(e.name==name && e.list.map { |c| [c.code,c.parameters] }==
          [[355,["BlueKalosLaverreServices.#{handler}"]],[0,[]]],"wrong authored Laverre nurse")
    $game_map.events.each_value(&:clear_starting); $game_player.turn_generic(row[4])
    check($game_player.check_event_trigger_there([0]) && e.starting,"native Laverre nurse did not start")
    due=System.uptime+12
    loop do
      frame(scene)
      check(at==row[0,3],"Laverre nurse moved the player")
      break if !e.starting && !$game_system.map_interpreter.running?
      check(System.uptime<due,"Laverre nurse stalled")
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
