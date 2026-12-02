# Original Laverre arena threshold; do not engage Valerie.
module KalosLaverreArenaEntryWindowsProof
  MARKER="KALOS_WINDOWS_LAVERRE_ARENA_ENTRY_NATIVE_OK:MISSING_EAST_DENIED_CERTIFIED_SEALS_PHYSICAL_ARENA_RETURN_NO_BATTLE"
  COUNTS={"W"=>58,"T"=>2,"D"=>1,"A"=>1}.freeze
  KEYS=%w[LAVERRE_ALA_LESTE LAVERRE_VALERIE].freeze
  def self.check(ok,msg); raise "Kalos Laverre Arena Entry QA: #{msg}" unless ok; end
  def self.at; [$game_map.map_id,$game_player.x,$game_player.y]; end
  def self.trace(s); File.open(@trace,"a") { |f| f.puts(s) }; end
  def self.run
    work=File.realpath(ENV.fetch("RUNNER_TEMP"))
    root=File.realpath(ENV.fetch("KALOS_WINDOWS_LAVERRE_ARENA_ENTRY_RESULT")); game=File.realpath(Dir.pwd)
    check(ENV.fetch("GITHUB_ACTIONS")=="true" && ENV.fetch("RUNNER_ENVIRONMENT")=="github-hosted" &&
      root==File.join(work,"Kalos-Windows-QA-result") && game==File.join(work,"Kalos-Windows-Stock") &&
      !defined?(BlueKalosCoumarineRail) && !defined?(BlueRegionTravel) && !defined?(BlueRegionalPolicy) &&
      !defined?(BlueRegions),"requires detached stock Windows")
    @trace=File.join(root,"stages.txt"); trace("STOCK_WINDOWS_BOOT_GAME_SETUP_COMPLETE")
    id_rows=File.readlines("Data/laverre-arena-entry-windows-ids.txt",chomp:true).map do |line|
      key,id,*extra=line.split(",")
      check(KEYS.include?(key) && id.match?(/\A[1-9][0-9]{0,2}\z/) && extra.empty?,"bad fixture alias")
      [key,Integer(id,10)]
    end
    ids=id_rows.to_h
    check(id_rows.length==2 && ids.keys.sort==KEYS.sort && ids.values.uniq.length==2,"expected exact east wing/arena endpoints")
    east,arena=ids.values_at(*KEYS)
    rows=File.readlines("Data/laverre-arena-entry-windows-steps.txt",chomp:true).map do |line|
      op,*row=line.split(",")
      check(COUNTS.key?(op) && row.length=={"W"=>4,"T"=>9,"D"=>9,"A"=>5}.fetch(op),"malformed native itinerary")
      ints=row.map { |s| Integer(s,10) }
      check(ids.value?(ints[0]) && (!%w[T D].include?(op) || ids.value?(ints[5])),"out-of-scope map")
      [op,ints]
    end
    entry=[east,10,3,3,8,arena,10,14,8]
    leader=[arena,10,5,3301,8]
    exit_route=[arena,10,14,1,2,east,10,3,2]
    check(rows.reject { |op,_| op=="W" }==[["D",entry],["T",entry],["A",leader],["T",exit_route]] &&
      COUNTS.all? { |op,n| rows.count { |k,_| k==op }==n },"wrong authored arena entrance itinerary")
    %w[RegionsData.rb Regions.rb KalosOpeningStory.rb KalosPostViola.rb KalosCamphrier.rb KalosRouteSeven.rb KalosConnecting.rb KalosAmbrette.rb KalosGlittering.rb KalosCyllage.rb KalosCyllageField.rb KalosGeosenge.rb KalosReflection.rb KalosRoute12Surf.rb KalosCoumarineCoast.rb KalosCoumarineRail.rb KalosCoumarineGym.rb KalosRoute13Fly.rb KalosPowerPlant.rb KalosPowerGenerator.rb KalosLumioseNorth.rb KalosPrismTower.rb KalosLaverreTrail.rb KalosLaverreServices.rb KalosLaverreGym.rb].each { |f| load File.join(game,"Data",f) }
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
    services=BlueKalosLaverreServices; gym=BlueKalosLaverreGym
    check(north.state.equal?(state) && tower.flags.equal?(flags) && laverre.flags.equal?(flags) &&
      services.flags.equal?(flags) && gym.flags.equal?(flags) && !north.ready? && !tower.ready? &&
      !laverre.ready? && !laverre.route_open? && !services.ready? && !gym.ready? &&
      !defined?(BlueKalosLumioseCabBindings) && !defined?(BlueKalosBallFactory) &&
      GameData::Trainer.try_get(:BLUE_KALOS_VALERIE_LEADER,"Valerie",0).nil? &&
      GameData::Trainer.try_get(:BLUE_KALOS_LAVERRE_FURISODE,"Linnea",0).nil?,
      "unexpected service or battle assets before detached setup")
    flags[gen::GRID]=gen::TRANSMITTING
    quiz_keys=(0...4).map { |i| tower.key(i) }
    win="prism_clemont_won"
    gym_wins=gym::TRAINERS.values.map(&:last)
    west=gym::SEALS.fetch(:west).first
    east_key=gym::SEALS.fetch(:east).first
    later=%w[laverre_valerie_won laverre_tm99_received]
    check((gym_wins+[west,east_key,win,"prism_tm24_received"]+later+quiz_keys).none? { |k| flags.key?(k) } &&
      BlueRegions.local_achievements(state,"KALOS").none? { |k| %w[VOLTAGE FAIRY].include?(k) },
      "detached arena flags not fresh")
    quiz_keys.each { |key| flags[key]=true }
    check(BlueRegions.award(state,"KALOS","VOLTAGE"),"verified earlier regional badge cannot be restored")
    flags[win]=true
    gym_wins.each { |k| flags[k]=true } # Both independently verified wing pairs: 46820726422 and 46822775266.
    flags[west]=true
    snapshot=Marshal.dump(flags)
    eligible=Marshal.dump(flags.merge(east_key=>true))
    achievements=Marshal.dump(state["achievements"])
    family=Marshal.dump($player.party)
    bag=Marshal.dump($bag); badges=$player.badges.dup; money=$player.money; money_stat=$stats.battle_money_gained
    @dialogue=[]
    check(gym.method(:pbMessage).owner==Object,"stock dialogue receiver unavailable")
    gym.define_singleton_method(:pbMessage) { |text,*| KalosLaverreArenaEntryWindowsProof.record(text) }
    marks={power::READY_FILE=>power::READY_VALUE,gen::READY_FILE=>gen::READY_VALUE,north::READY_FILE=>north::READY_VALUE,
           tower::READY_FILE=>tower::READY_VALUE,laverre::READY_FILE=>laverre::READY_VALUE,gym::READY_FILE=>gym::READY_VALUE}
    check(marks.keys.none? { |p| File.exist?(p) || File.symlink?(p) },"local markers already exist")
    $map_factory.setup(east); $game_player.moveto(14,15)
    scene,old=Scene_Map.new,$scene
    visits=[]; reached=false
    denied=_INTL("A porta de Valerie precisa dos dois selos. Vença as treinadoras de cada ala e toque nos painéis.")
    begin
      $scene=scene; scene.send(:createSpritesets)
      marks.each { |p,val| File.open(p,"wx") { |f| f.write(val) } }
      check(gen.power_online? && tower.voltage_open? && gym.gym_open? && !gym.arena_open? &&
        gym_wins.all? { |k| flags[k]==true } && flags[west]==true && !flags.key?(east_key),
        "four wins and only one seal must not open Valerie")
      rows.each do |op,row|
        open=snapshot==eligible
        invariants={
          map: at==row[0,3], shared_state: state.equal?($PokemonGlobal.blue_regions) && north.state.equal?(state) &&
            tower.flags.equal?(flags) && laverre.flags.equal?(flags) && services.flags.equal?(flags) && gym.flags.equal?(flags),
          flags: Marshal.dump(flags)==snapshot && later.none? { |k| flags.key?(k) },
          readiness: power.ready? && gen.ready? && north.ready? && tower.ready? && laverre.ready? && gym.ready? && !services.ready?,
          prior: gen.combat_complete? && gen.power_online? && north.north_open? && tower.voltage_open? && gym.gym_open?,
          gate: gym.arena_open? == open && flags.key?(east_key)==open && !gym.fairy_open?,
          badges: $player.badges==badges && Marshal.dump(state["achievements"])==achievements,
          unrelated: fly_disabled?(route) && !defined?(BlueKalosLumioseCabBindings) && !defined?(BlueKalosBallFactory) &&
            !route.ready? && !surf.ready? && !surf.route_open?,
          inventory: Marshal.dump($bag)==bag, party: Marshal.dump($player.party)==family,
          payout: $player.money==money && $stats.battle_money_gained==money_stat,
          battle: $scene.equal?(scene) && $PokemonGlobal.partner.nil? && $game_temp.battle_rules.empty?
        }
        invalid=invariants.reject { |_,ok| ok }.keys
        check(invalid.empty?,"op=#{op} at=#{at.inspect} expected=#{row[0,3].inspect} failed=#{invalid.inspect}")
        case op
        when "W"; walk(scene,*row)
        when "D"
          gate(row,"LAVERRE_VALERIE",arena,10,14,8)
          blocked_port(scene,row,denied)
          check(@dialogue==[denied] && at==[east,10,3] && !gym.arena_open? && Marshal.dump(flags)==snapshot,
            "original arena entrance did not reject one seal")
          trace("KALOS_NATIVE_LAVERRE_ARENA_MISSING_EAST_SEAL_DENIED")
          flags[east_key]=true # Last actual panel receipt verified in 46822775266; not replayed here.
          snapshot=eligible
          check(gym.arena_open? && !gym.fairy_open? && Marshal.dump(flags)==eligible,
            "arena did not recognize both seals with all four true wins")
          trace("KALOS_NATIVE_LAVERRE_ARENA_EAST_SEAL_PRIOR_RECEIPT_RESTORED_NOT_REPLAYED")
        when "A"
          e=event(row,0)
          check(e.name=="KALOS_FAIRY_VALERIE" && e.list.map { |c| [c.code,c.parameters] }==
            [[355,["BlueKalosLaverreGym.valerie"]],[0,[]]] && !e.starting &&
            !$game_system.map_interpreter.running? && @dialogue==[denied] &&
            at==[arena,10,5] && visits==[arena],"wrong original leader approach or unexpected interaction")
          reached=true
          trace("KALOS_NATIVE_LAVERRE_ARENA_VALERIE_APPROACH_NO_INTERACTION")
        when "T"
          if row[5]==arena
            gate(row,"LAVERRE_VALERIE",arena,10,14,8)
          else
            e=event(row,1)
            check(reached && e.name=="Kalos Portal LAVERRE_ALA_LESTE" &&
              e.list.map { |c| [c.code,c.indent,c.parameters] }==[[201,0,[0,east,10,3,2,0]],[0,0,[]]],
              "authored east return missing")
          end
          transfer(scene,row); visits<<$game_map.map_id
        end
      end
      check(reached && @dialogue==[denied] && gym.arena_open? && !gym.fairy_open? && Marshal.dump(flags)==eligible &&
        GameData::Trainer.try_get(:BLUE_KALOS_VALERIE_LEADER,"Valerie",0).nil?,"isolated arena walk did not finish")
    ensure
      marks.keys.each { |p| File.delete(p) if File.file?(p) && !File.symlink?(p) }
      gym.singleton_class.send(:remove_method,:pbMessage)
      scene.send(:disposeSpritesets); $scene=old
    end
    check(visits==[arena,east] && at==[east,14,15] && !gym.ready? && !gym.gym_open? &&
          !gym.arena_open? && !gym.fairy_open? && !laverre.ready? && !laverre.route_open? &&
          !north.ready? && !north.north_open? && !tower.ready? && !gen.ready? && !power.ready? && tower.voltage_open? &&
          fly_disabled?(route) && Marshal.dump($bag)==bag && Marshal.dump(flags)==eligible &&
          $player.money==money && $stats.battle_money_gained==money_stat && $player.badges==badges &&
          Marshal.dump(state["achievements"])==achievements,"failed native arena entry, return or cleanup")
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
      [[111,0,[12,"BlueKalosLaverreGym.arena_open?"]],[201,1,[0,dest,tx,ty,facing,0]],
       [0,1,[]],[411,0,[]],[355,1,["BlueKalosLaverreGym.arena_blocked"]],[0,1,[]],[412,0,[]],[0,0,[]]],
      "wrong authored Laverre arena port")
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
