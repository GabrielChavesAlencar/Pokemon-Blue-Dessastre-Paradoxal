# Original post-Clemont Route 14 gate, dry marsh causeway and return.
module KalosRoute14EntryWindowsProof
  MARKER="KALOS_WINDOWS_ROUTE14_ENTRY_NATIVE_OK:POWER_ONLY_DENIED_VOLTAGE_RECEIPT_DRY_CAUSEWAY_RETURN"
  COUNTS={"W"=>64,"T"=>2,"D"=>1,"S"=>1,"C"=>1}.freeze
  KEYS=%w[LUMIOSE_NORTE R14].freeze
  def self.check(ok,msg); raise "Kalos Route 14 Entry QA: #{msg}" unless ok; end
  def self.at; [$game_map.map_id,$game_player.x,$game_player.y]; end
  def self.trace(s); File.open(@trace,"a") { |f| f.puts(s) }; end
  def self.run
    work=File.realpath(ENV.fetch("RUNNER_TEMP"))
    root=File.realpath(ENV.fetch("KALOS_WINDOWS_ROUTE14_ENTRY_RESULT")); game=File.realpath(Dir.pwd)
    check(ENV.fetch("GITHUB_ACTIONS")=="true" && ENV.fetch("RUNNER_ENVIRONMENT")=="github-hosted" &&
      root==File.join(work,"Kalos-Windows-QA-result") && game==File.join(work,"Kalos-Windows-Stock") &&
      !defined?(BlueKalosCoumarineRail) && !defined?(BlueRegionTravel) && !defined?(BlueRegionalPolicy) &&
      !defined?(BlueRegions),"requires detached stock Windows")
    @trace=File.join(root,"stages.txt"); trace("STOCK_WINDOWS_BOOT_GAME_SETUP_COMPLETE")
    id_rows=File.readlines("Data/route14-entry-windows-ids.txt",chomp:true).map do |line|
      key,id,*extra=line.split(",")
      check(KEYS.include?(key) && id.match?(/\A[1-9][0-9]{0,2}\z/) && extra.empty?,"bad fixture alias")
      [key,Integer(id,10)]
    end
    ids=id_rows.to_h
    check(id_rows.length==2 && ids.keys.sort==KEYS.sort && ids.values.uniq.length==2,"expected exact city/trail endpoints")
    city,trail=ids.values_at(*KEYS)
    rows=File.readlines("Data/route14-entry-windows-steps.txt",chomp:true).map do |line|
      op,*row=line.split(",")
      check(COUNTS.key?(op) && row.length=={"W"=>4,"T"=>9,"D"=>9,"S"=>5,"C"=>3}.fetch(op),"malformed native itinerary")
      ints=row.map { |s| Integer(s,10) }
      check(ids.value?(ints[0]) && (!%w[T D].include?(op) || ids.value?(ints[5])),"out-of-scope map")
      [op,ints]
    end
    entry=[city,25,1,5,8,trail,17,27,8]
    sign=[trail,16,23,3101,8]
    causeway=[trail,15,18]
    exit_route=[trail,17,27,2,2,city,25,1,2]
    check(rows.reject { |op,_| op=="W" }==[["D",entry],["T",entry],["S",sign],["C",causeway],["T",exit_route]] &&
      COUNTS.all? { |op,n| rows.count { |k,_| k==op }==n },"wrong authored Route 14 itinerary")
    %w[RegionsData.rb Regions.rb KalosOpeningStory.rb KalosPostViola.rb KalosCamphrier.rb KalosRouteSeven.rb KalosConnecting.rb KalosAmbrette.rb KalosGlittering.rb KalosCyllage.rb KalosCyllageField.rb KalosGeosenge.rb KalosReflection.rb KalosRoute12Surf.rb KalosCoumarineCoast.rb KalosCoumarineRail.rb KalosCoumarineGym.rb KalosRoute13Fly.rb KalosPowerPlant.rb KalosPowerGenerator.rb KalosLumioseNorth.rb KalosPrismTower.rb KalosLaverreTrail.rb].each { |f| load File.join(game,"Data",f) }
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
    check(north.state.equal?(state) && tower.flags.equal?(flags) && laverre.flags.equal?(flags) &&
      !north.ready? && !tower.ready? && !laverre.ready? && !laverre.route_open? &&
      !defined?(BlueKalosLumioseCabBindings) && !defined?(BlueKalosMountainDex) &&
      !defined?(BlueKalosLaverreServices) && !defined?(BlueKalosLaverreGym) &&
      GameData::Trainer.try_get(:BLUE_KALOS_R14_RIVAL_F,"Serena",0).nil?,
      "unexpected installed city readiness or future route proof")
    flags[gen::GRID]=gen::TRANSMITTING # Prior native console receipt only.
    keys=(0...4).map { |i| tower.key(i) }
    win="prism_clemont_won"
    check((keys+[win,"prism_tm24_received"]).none? { |k| flags.key?(k) } && !flags.key?("starter") &&
      !BlueRegions.local_achievements(state,"KALOS").include?("VOLTAGE"),"fresh Clemont checkpoint required")
    keys.each { |key| flags[key]=true } # Four previous independently proven quiz results; no replay.
    snapshot=Marshal.dump(flags)
    eligible=Marshal.dump(flags.merge(win=>true))
    before_ach=Marshal.dump(state["achievements"])
    after_preview=Marshal.load(before_ach); after_preview.fetch("KALOS")<<"VOLTAGE"
    after_ach=Marshal.dump(after_preview)
    family=Marshal.dump($player.party)
    bag=Marshal.dump($bag); badges=$player.badges.dup; money=$player.money; money_stat=$stats.battle_money_gained
    @dialogue=[]
    check(laverre.method(:pbMessage).owner==Object,"stock dialogue receiver unavailable")
    laverre.define_singleton_method(:pbMessage) { |text,*| KalosRoute14EntryWindowsProof.record(text) }
    laverre.define_singleton_method(:pbConfirmMessage) { |*| raise "Rival or optional interaction is out of scope" }
    marks={power::READY_FILE=>power::READY_VALUE,gen::READY_FILE=>gen::READY_VALUE,north::READY_FILE=>north::READY_VALUE,
           tower::READY_FILE=>tower::READY_VALUE,laverre::READY_FILE=>laverre::READY_VALUE}
    check(marks.keys.none? { |p| File.exist?(p) || File.symlink?(p) },"local markers already exist")
    $map_factory.setup(city); $game_player.moveto(4,1)
    scene,old=Scene_Map.new,$scene
    visits=[]; reached=false
    denied=_INTL("A Rota 14 só abre depois que a usina voltar a funcionar e você vencer Clemont.")
    sign_text=_INTL("Trilha de Laverre. Use a passarela para seguir a pé, ou explore as lagoas com Surf.")
    begin
      $scene=scene; scene.send(:createSpritesets)
      marks.each { |p,val| File.open(p,"wx") { |f| f.write(val) } }
      check(gen.combat_complete? && gen.power_online? && tower.arena_open? &&
        !tower.voltage_open? && !laverre.route_open?,"power and quiz wins alone must not open the trail")
      rows.each do |op,row|
        open=snapshot==eligible
        invariants={
          map: at==row[0,3], shared_state: state.equal?($PokemonGlobal.blue_regions) && north.state.equal?(state) &&
            tower.flags.equal?(flags) && laverre.flags.equal?(flags),
          flags: Marshal.dump(flags)==snapshot, readiness: power.ready? && gen.ready? && north.ready? && tower.ready? && laverre.ready?,
          prior: gen.combat_complete? && gen.power_online? && north.north_open? && tower.arena_open?,
          gate: tower.voltage_open? == open && laverre.route_open? == open,
          sys_badges: $player.badges==badges, local_badges: Marshal.dump(state["achievements"])==(open ? after_ach : before_ach),
          unrelated: fly_disabled?(route) && !defined?(BlueKalosLumioseCabBindings) && !defined?(BlueKalosMountainDex) &&
            !route.ready? && !surf.ready? && !surf.route_open? && !flags.key?(laverre::RIVAL_RECEIPT) &&
            !flags.key?(laverre::TREVOR_COMPARISON) && !flags.key?("r14_tm06_received"),
          inventory: Marshal.dump($bag)==bag, party: Marshal.dump($player.party)==family,
          payout: $player.money==money && $stats.battle_money_gained==money_stat,
          battle: $scene.equal?(scene) && $PokemonGlobal.partner.nil? && $game_temp.battle_rules.empty?
        }
        invalid=invariants.reject { |_,ok| ok }.keys
        check(invalid.empty?,"op=#{op} at=#{at.inspect} expected=#{row[0,3].inspect} failed=#{invalid.inspect}")
        case op
        when "W"; walk(scene,*row)
        when "D"
          gate(row,"R14",trail,17,27,8)
          blocked_port(scene,row,denied)
          check(@dialogue==[denied] && at==[city,25,1] && !laverre.route_open? && Marshal.dump(flags)==snapshot,
            "original gate failed to reject restored power without Clemont")
          trace("KALOS_NATIVE_R14_POWER_ONLY_PORT_DENIED")
          # Restore only the exact required state from 46807361904. No battle, money or TM replay.
          check(BlueRegions.award(state,"KALOS","VOLTAGE"),"verified regional badge cannot be restored")
          flags[win]=true
          snapshot=eligible
          check(laverre.route_open? && Marshal.dump(flags)==eligible && Marshal.dump(state["achievements"])==after_ach,
            "original gate does not recognize the actual Clemont receipt")
          trace("KALOS_NATIVE_R14_CLEMONT_VOLTAGE_RECEIPT_RESTORED_NOT_REPLAYED")
        when "S"
          native_action(scene,row,"KALOS_R14_TRAIL_SIGN","trail_sign")
          check(@dialogue==[denied,sign_text] && Marshal.dump(flags)==eligible,
            "original trail sign not observed or unsafe optional interaction")
        when "C"
          check(at==[trail,15,18] && !$game_map.events.key?(1) && @dialogue==[denied,sign_text] &&
            !$game_player.moving? && !$game_player.jumping?,"original dry causeway or isolated closure missing")
          reached=true
          trace("KALOS_NATIVE_R14_ORIGINAL_DRY_CAUSEWAY_REACHED")
        when "T"
          if row[5]==trail
            gate(row,"R14",trail,17,27,8)
          else
            e=event(row,1)
            check(reached && e.name=="Kalos Portal LUMIOSE_NORTE" &&
              e.list.map { |c| [c.code,c.indent,c.parameters] }==[[201,0,[0,city,25,1,2,0]],[0,0,[]]],
              "authored city return missing")
          end
          transfer(scene,row); visits<<$game_map.map_id
        end
      end
      check(reached && laverre.route_open? && Marshal.dump(flags)==eligible &&
        @dialogue==[denied,sign_text],"Route 14 checkpoint did not finish")
    ensure
      marks.keys.each { |p| File.delete(p) if File.file?(p) && !File.symlink?(p) }
      laverre.singleton_class.send(:remove_method,:pbMessage,:pbConfirmMessage)
      scene.send(:disposeSpritesets); $scene=old
    end
    check(visits==[trail,city] && at==[city,4,1] && !laverre.ready? && !laverre.route_open? &&
          !north.ready? && !north.north_open? && !tower.ready? && !gen.ready? && !power.ready? && tower.voltage_open? &&
          fly_disabled?(route) && Marshal.dump($bag)==bag && Marshal.dump(flags)==eligible &&
          $player.money==money && $stats.battle_money_gained==money_stat && $player.badges==badges &&
          Marshal.dump(state["achievements"])==after_ach,"failed native trail visit, return or cleanup")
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
      [[111,0,[12,"BlueKalosLaverreTrail.route_open?"]],[201,1,[0,dest,tx,ty,facing,0]],
       [0,1,[]],[411,0,[]],[355,1,["BlueKalosLaverreTrail.route_blocked"]],[0,1,[]],[412,0,[]],[0,0,[]]],
      "wrong authored Route 14 port")
    e
  end

  def self.native_action(scene,row,name,handler)
    e=event(row,0)
    check(e.name==name && e.list.map { |c| [c.code,c.parameters] }==
          [[355,["BlueKalosLaverreTrail.#{handler}"]],[0,[]]],"wrong authored Route 14 sign")
    $game_map.events.each_value(&:clear_starting); $game_player.turn_generic(row[4])
    check($game_player.check_event_trigger_there([0]) && e.starting,"native Route 14 sign did not start")
    due=System.uptime+12
    loop do
      frame(scene)
      check(at==row[0,3],"Route 14 sign moved the player")
      break if !e.starting && !$game_system.map_interpreter.running?
      check(System.uptime<due,"Route 14 sign stalled")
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
