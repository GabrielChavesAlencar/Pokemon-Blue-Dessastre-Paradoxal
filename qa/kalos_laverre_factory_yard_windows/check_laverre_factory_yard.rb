# Original post-Valerie Factory yard entrance and witnessed status.
module KalosLaverreFactoryYardWindowsProof
  MARKER="KALOS_WINDOWS_LAVERRE_FACTORY_YARD_NATIVE_OK:MISSING_FAIRY_DENIED_VALERIE_RECEIPT_REAL_YARD_STATUS_RETURN"
  COUNTS={"W"=>64,"T"=>2,"D"=>1,"S"=>1}.freeze
  KEYS=%w[LAVERRE_CENTRO FABRICA_POKEBOLAS_PATIO].freeze
  def self.check(ok,msg); raise "Kalos Laverre Factory Yard QA: #{msg}" unless ok; end
  def self.at; [$game_map.map_id,$game_player.x,$game_player.y]; end
  def self.trace(s); File.open(@trace,"a") { |f| f.puts(s) }; end
  def self.run
    work=File.realpath(ENV.fetch("RUNNER_TEMP"))
    root=File.realpath(ENV.fetch("KALOS_WINDOWS_LAVERRE_FACTORY_YARD_RESULT")); game=File.realpath(Dir.pwd)
    check(ENV.fetch("GITHUB_ACTIONS")=="true" && ENV.fetch("RUNNER_ENVIRONMENT")=="github-hosted" &&
      root==File.join(work,"Kalos-Windows-QA-result") && game==File.join(work,"Kalos-Windows-Stock") &&
      !defined?(BlueKalosCoumarineRail) && !defined?(BlueRegionTravel) && !defined?(BlueRegionalPolicy) &&
      !defined?(BlueRegions),"requires detached stock Windows")
    @trace=File.join(root,"stages.txt"); trace("STOCK_WINDOWS_BOOT_GAME_SETUP_COMPLETE")
    id_rows=File.readlines("Data/laverre-factory-yard-windows-ids.txt",chomp:true).map do |line|
      key,id,*extra=line.split(",")
      check(KEYS.include?(key) && id.match?(/\A[1-9][0-9]{0,2}\z/) && extra.empty?,"bad fixture alias")
      [key,Integer(id,10)]
    end
    ids=id_rows.to_h
    check(id_rows.length==2 && ids.keys.sort==KEYS.sort && ids.values.uniq.length==2,"expected exact district/yard endpoints")
    district,yard=ids.values_at(*KEYS)
    rows=File.readlines("Data/laverre-factory-yard-windows-steps.txt",chomp:true).map do |line|
      op,*row=line.split(",")
      check(COUNTS.key?(op) && row.length=={"W"=>4,"T"=>9,"D"=>9,"S"=>5}.fetch(op),"malformed native itinerary")
      ints=row.map { |s| Integer(s,10) }
      check(ids.value?(ints[0]) && (!%w[T D].include?(op) || ids.value?(ints[5])),"out-of-scope map")
      [op,ints]
    end
    entry=[district,21,1,5,8,yard,14,18,8]
    sign=[yard,12,14,3401,4]
    exit_route=[yard,14,18,2,2,district,21,1,2]
    check(rows.reject { |op,_| op=="W" }==[["D",entry],["T",entry],["S",sign],["T",exit_route]] &&
      COUNTS.all? { |op,n| rows.count { |k,_| k==op }==n },"wrong authored factory entrance itinerary")
    %w[RegionsData.rb Regions.rb KalosOpeningStory.rb KalosPostViola.rb KalosCamphrier.rb KalosRouteSeven.rb KalosConnecting.rb KalosAmbrette.rb KalosGlittering.rb KalosCyllage.rb KalosCyllageField.rb KalosGeosenge.rb KalosReflection.rb KalosRoute12Surf.rb KalosCoumarineCoast.rb KalosCoumarineRail.rb KalosCoumarineGym.rb KalosRoute13Fly.rb KalosPowerPlant.rb KalosPowerGenerator.rb KalosLumioseNorth.rb KalosPrismTower.rb KalosLaverreTrail.rb KalosLaverreServices.rb KalosLaverreGym.rb KalosBallFactory.rb].each { |f| load File.join(game,"Data",f) }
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
    services=BlueKalosLaverreServices; gym=BlueKalosLaverreGym; factory=BlueKalosBallFactory
    check(north.state.equal?(state) && tower.flags.equal?(flags) && laverre.flags.equal?(flags) &&
      services.flags.equal?(flags) && gym.flags.equal?(flags) && factory.flags.equal?(flags) &&
      !north.ready? && !gym.ready? && !services.ready? && !factory.ready? && !factory.factory_open? &&
      !defined?(BlueKalosLumioseCabBindings) && GameData::Trainer.try_get(:BLUE_KALOS_FACTORY_GRUNT_M,"Doca",0).nil?,
      "unexpected story, services or factory combat readiness before disposable QA")
    flags[gen::GRID]=gen::TRANSMITTING
    quizzes=(0...4).map { |i| tower.key(i) }
    clemont="prism_clemont_won"; valerie="laverre_valerie_won"
    wing=gym::TRAINERS.values.map(&:last)+gym::SEALS.values.map(&:first)
    check((quizzes+wing+[clemont,valerie,"laverre_tm99_received"]).none? { |k| flags.key?(k) } &&
      BlueRegions.local_achievements(state,"KALOS").none? { |k| %w[VOLTAGE FAIRY].include?(k) },
      "unexpected revived factory checkpoint")
    quizzes.each { |key| flags[key]=true }
    check(BlueRegions.award(state,"KALOS","VOLTAGE"),"verified prior local badge cannot be restored")
    flags[clemont]=true
    wing.each { |key| flags[key]=true } # Prior legitimate battles and seals; not replayed here.
    snapshot=Marshal.dump(flags); eligible=Marshal.dump(flags.merge(valerie=>true))
    before_ach=Marshal.dump(state["achievements"])
    after_preview=Marshal.load(before_ach); after_preview.fetch("KALOS")<<"FAIRY"
    after_ach=Marshal.dump(after_preview)
    family=Marshal.dump($player.party)
    bag=Marshal.dump($bag); badges=$player.badges.dup; money=$player.money; money_stat=$stats.battle_money_gained
    @dialogue=[]
    check(factory.method(:pbMessage).owner==Object,"stock dialogue receiver unavailable")
    factory.define_singleton_method(:pbMessage) { |text,*| KalosLaverreFactoryYardWindowsProof.record(text) }
    marks={power::READY_FILE=>power::READY_VALUE,gen::READY_FILE=>gen::READY_VALUE,north::READY_FILE=>north::READY_VALUE,
      tower::READY_FILE=>tower::READY_VALUE,laverre::READY_FILE=>laverre::READY_VALUE,
      gym::READY_FILE=>gym::READY_VALUE,factory::READY_FILE=>factory::READY_VALUE}
    check(marks.keys.none? { |p| File.exist?(p) || File.symlink?(p) },"local markers already exist")
    $map_factory.setup(district); $game_player.moveto(17,23)
    scene,old=Scene_Map.new,$scene
    visits=[]
    denied=_INTL("A segurança só admite quem venceu Valerie e recebeu a Insígnia Fada em Kalos.")
    status=_INTL("Produção parada: a Equipe Flare tomou as máquinas. A saída ao sul leva de volta a Laverre.")
    begin
      $scene=scene; scene.send(:createSpritesets)
      marks.each { |p,val| File.open(p,"wx") { |f| f.write(val) } }
      check(gen.power_online? && tower.voltage_open? && gym.gym_open? && gym.arena_open? &&
        !gym.fairy_open? && !factory.factory_open? && !factory.office_open?,"no earlier receipt may open yard without Valerie")
      rows.each do |op,row|
        open=snapshot==eligible
        invariants={
          map: at==row[0,3], state: state.equal?($PokemonGlobal.blue_regions) && north.state.equal?(state) &&
            gym.flags.equal?(flags) && factory.flags.equal?(flags),
          flags: Marshal.dump(flags)==snapshot && flags.keys.none? { |k| k.start_with?(factory::PREFIX) } &&
            !flags.key?("laverre_tm99_received"),
          ready: power.ready? && gen.ready? && north.ready? && tower.ready? && laverre.ready? &&
            gym.ready? && factory.ready? && !services.ready?,
          prior: gen.power_online? && tower.voltage_open? && gym.gym_open? && gym.arena_open?,
          gates: gym.fairy_open? == open && factory.factory_open? == open &&
            !factory.office_open? && !factory.combat_complete? && !factory.factory_safe?,
          sys_badges: $player.badges==badges, local_badges: Marshal.dump(state["achievements"])==(open ? after_ach : before_ach),
          unrelated: fly_disabled?(route) && !defined?(BlueKalosLumioseCabBindings) && !surf.route_open?,
          inventory: Marshal.dump($bag)==bag, party: Marshal.dump($player.party)==family,
          payout: $player.money==money && $stats.battle_money_gained==money_stat,
          battle: $scene.equal?(scene) && $PokemonGlobal.partner.nil? && $game_temp.battle_rules.empty?
        }
        invalid=invariants.reject { |_,ok| ok }.keys
        check(invalid.empty?,"op=#{op} at=#{at.inspect} expected=#{row[0,3].inspect} failed=#{invalid.inspect}")
        case op
        when "W"; walk(scene,*row)
        when "D"
          gate(row,"FABRICA_POKEBOLAS_PATIO",yard,14,18,8)
          blocked_port(scene,row,denied)
          check(@dialogue==[denied] && at==[district,21,1] && !factory.factory_open? && Marshal.dump(flags)==snapshot,
            "original yard door failed to reject state without Valerie and Fairy")
          trace("KALOS_NATIVE_FACTORY_YARD_ORIGINAL_FAIRY_GATE_DENIED")
          check(BlueRegions.award(state,"KALOS","FAIRY"),"verified prior Fairy cannot be restored")
          flags[valerie]=true # Actual prior Valerie native 46826180717. No reward, battle or money replay.
          snapshot=eligible
          check(gym.fairy_open? && factory.factory_open? && !factory.office_open? &&
            Marshal.dump(flags)==eligible && Marshal.dump(state["achievements"])==after_ach,
            "actual prior Valerie + Fairy receipt not accepted")
          trace("KALOS_NATIVE_FACTORY_YARD_VALERIE_FAIRY_RESTORED_NOT_REPLAYED")
        when "S"
          check($game_map.events.keys.sort==[2,3401] && visits==[yard],"production/future routes mounted unexpectedly")
          native_action(scene,row,"KALOS_FACTORY_PATIO_STATUS","yard_status")
          check(@dialogue==[denied,status] && Marshal.dump(flags)==eligible,
            "native yard status did not describe unchanged Flare shutdown")
          trace("KALOS_NATIVE_FACTORY_YARD_REAL_STATUS_PRODUCTION_UNMOUNTED")
        when "T"
          if row[5]==yard
            gate(row,"FABRICA_POKEBOLAS_PATIO",yard,14,18,8)
          else
            e=event(row,1)
            check(e.name=="Kalos Portal LAVERRE_CENTRO" &&
              e.list.map { |c| [c.code,c.indent,c.parameters] }==[[201,0,[0,district,21,1,2,0]],[0,0,[]]],
              "authored district return missing")
          end
          transfer(scene,row); visits<<$game_map.map_id
        end
      end
      check(@dialogue==[denied,status] && factory.factory_open? && !factory.office_open? &&
        !factory.factory_safe? && Marshal.dump(flags)==eligible,"actual yard roundtrip incomplete")
    ensure
      marks.keys.each { |p| File.delete(p) if File.file?(p) && !File.symlink?(p) }
      factory.singleton_class.send(:remove_method,:pbMessage)
      scene.send(:disposeSpritesets); $scene=old
    end
    check(visits==[yard,district] && at==[district,17,23] && !factory.ready? && !factory.factory_open? &&
          !factory.office_open? && !factory.factory_safe? && gym.fairy_open? && !gym.ready? && !laverre.ready? &&
          !north.ready? && !tower.ready? && !gen.ready? && !power.ready? &&
          fly_disabled?(route) && Marshal.dump($bag)==bag && Marshal.dump(flags)==eligible &&
          $player.money==money && $stats.battle_money_gained==money_stat && $player.badges==badges &&
          Marshal.dump(state["achievements"])==after_ach,"failed native yard entry, return or cleanup")
    File.write(File.join(root,"native-proof.txt"),MARKER)
  end

  def self.record(text)
    @dialogue << text
  end

  def self.blocked_port(scene,row,expected)
    map,x,y,_,d=row
    e=event(row,1)
    count=@dialogue.length
    dx,dy=DIR.fetch(d)
    $game_map.events.each_value(&:clear_starting)
    $game_player.move_generic(d,true)
    due=System.uptime+8
    until e.starting || System.uptime>=due
      break unless $game_player.moving? || $game_player.jumping?
      Graphics.update
      $game_player.update
    end
    check(e.starting,"native cold portal never activated")
    loop do
      frame(scene)
      check([ [map,x,y], [map,x+dx,y+dy] ].include?(at),"blackout portal transferred or displaced player")
      break unless e.starting || $game_player.moving? || $game_player.jumping? || $game_system.map_interpreter.running?
      check(System.uptime<due,"cold portal interpreter stalled")
    end
    check(@dialogue[count..]==[expected] && !$game_temp.player_transferring,
      "cold portal did not run authored blackout and finish without transfer")
    walk(scene,map,x+dx,y+dy,10-d) if at==[map,x+dx,y+dy]
  end

  def self.fly_disabled?(route)
    !defined?(BlueRegionalPolicy) && !defined?(BlueKalosFlyBindings) &&
      !File.exist?(route::POLICY_FILE) && !File.symlink?(route::POLICY_FILE) &&
      !route.policy_enabled? && route.field_result==:unavailable
  end

  def self.gate(row,target,dest,tx,ty,facing)
    e=event(row,1)
    check(e.name=="Kalos Portal #{target}" && e.list.map { |c| [c.code,c.indent,c.parameters] }==
      [[111,0,[12,"BlueKalosBallFactory.factory_open?"]],[201,1,[0,dest,tx,ty,facing,0]],
       [0,1,[]],[411,0,[]],[355,1,["BlueKalosBallFactory.factory_blocked"]],[0,1,[]],[412,0,[]],[0,0,[]]],
      "wrong authored Factory yard port")
    e
  end

  def self.native_action(scene,row,name,handler)
    e=event(row,0)
    check(e.name==name && e.list.map { |c| [c.code,c.parameters] }==
          [[355,["BlueKalosBallFactory.#{handler}"]],[0,[]]],"wrong authored Factory yard sign")
    $game_map.events.each_value(&:clear_starting); $game_player.turn_generic(row[4])
    check($game_player.check_event_trigger_there([0]) && e.starting,"native Factory yard sign did not start")
    due=System.uptime+12
    loop do
      frame(scene)
      check(at==row[0,3],"Factory yard sign moved the player")
      break if !e.starting && !$game_system.map_interpreter.running?
      check(System.uptime<due,"Factory yard sign stalled")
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
