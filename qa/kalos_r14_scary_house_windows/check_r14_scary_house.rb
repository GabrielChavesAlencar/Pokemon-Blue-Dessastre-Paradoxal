# Original Route 14 Casarão: physical guard, story and optional tip.
module KalosR14ScaryHouseWindowsProof
  MARKER="KALOS_WINDOWS_R14_SCARY_HOUSE_NATIVE_OK:RIVAL_RECEIPT_GATES_REAL_DOOR_STORY_OPTIONAL_500_ONCE_RETURN"
  COUNTS={"W"=>68,"T"=>2,"D"=>1,"B"=>1,"R"=>1}.freeze
  KEYS=%w[R14 R14_CASARAO].freeze
  def self.check(ok,msg); raise "Kalos R14 Scary House QA: #{msg}" unless ok; end
  def self.at; [$game_map.map_id,$game_player.x,$game_player.y]; end
  def self.trace(s); File.open(@trace,"a") { |f| f.puts(s) }; end
  def self.run
    work=File.realpath(ENV.fetch("RUNNER_TEMP"))
    root=File.realpath(ENV.fetch("KALOS_WINDOWS_R14_SCARY_HOUSE_RESULT")); game=File.realpath(Dir.pwd)
    check(ENV.fetch("GITHUB_ACTIONS")=="true" && ENV.fetch("RUNNER_ENVIRONMENT")=="github-hosted" &&
      root==File.join(work,"Kalos-Windows-QA-result") && game==File.join(work,"Kalos-Windows-Stock") &&
      !defined?(BlueKalosCoumarineRail) && !defined?(BlueRegionTravel) && !defined?(BlueRegionalPolicy) &&
      !defined?(BlueRegions),"requires detached stock Windows")
    @trace=File.join(root,"stages.txt"); trace("STOCK_WINDOWS_BOOT_GAME_SETUP_COMPLETE")
    id_rows=File.readlines("Data/r14-scary-house-windows-ids.txt",chomp:true).map do |line|
      key,id,*extra=line.split(",")
      check(KEYS.include?(key) && id.match?(/\A[1-9][0-9]{0,2}\z/) && extra.empty?,"bad fixture alias")
      [key,Integer(id,10)]
    end
    ids=id_rows.to_h
    check(id_rows.length==2 && ids.keys.sort==KEYS.sort && ids.values.uniq.length==2,"expected exact route/Casarão endpoints")
    trail,room=ids.values_at(*KEYS)
    rows=File.readlines("Data/r14-scary-house-windows-steps.txt",chomp:true).map do |line|
      op,*row=line.split(",")
      check(COUNTS.key?(op) && row.length=={"W"=>4,"T"=>9,"D"=>9,"B"=>5,"R"=>5}.fetch(op),"malformed native itinerary")
      ints=row.map { |s| Integer(s,10) }
      check(ids.value?(ints[0]) && (!%w[T D].include?(op) || ids.value?(ints[5])),"out-of-scope map")
      [op,ints]
    end
    entry=[trail,11,6,3,8,room,8,12,8]
    host=[room,8,5,3301,8]
    exit_route=[room,8,12,1,2,trail,11,6,2]
    check(rows.reject { |op,_| op=="W" }==[["D",entry],["T",entry],["B",host],["R",host],["T",exit_route]] &&
      COUNTS.all? { |op,n| rows.count { |k,_| k==op }==n },"wrong authored Casarão itinerary")
    %w[RegionsData.rb Regions.rb KalosOpeningStory.rb KalosPostViola.rb KalosCamphrier.rb KalosRouteSeven.rb KalosConnecting.rb KalosAmbrette.rb KalosGlittering.rb KalosCyllage.rb KalosCyllageField.rb KalosGeosenge.rb KalosReflection.rb KalosRoute12Surf.rb KalosCoumarineCoast.rb KalosCoumarineRail.rb KalosCoumarineGym.rb KalosRoute13Fly.rb KalosPowerPlant.rb KalosPowerGenerator.rb KalosLumioseNorth.rb KalosPrismTower.rb KalosLaverreTrail.rb KalosR14ScaryHouse.rb].each { |f| load File.join(game,"Data",f) }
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
    north=BlueKalosLumioseNorth; tower=BlueKalosPrismTower; laverre=BlueKalosLaverreTrail; house=BlueKalosR14ScaryHouse
    check(north.state.equal?(state) && tower.flags.equal?(flags) && laverre.flags.equal?(flags) &&
      !north.ready? && !tower.ready? && !laverre.ready? && !laverre.route_open? && !house.ready? && !house.open? &&
      !defined?(BlueKalosLumioseCabBindings) && !defined?(BlueKalosMountainDex) &&
      !defined?(BlueKalosLaverreServices) && !defined?(BlueKalosLaverreGym) &&
      GameData::Trainer.try_get(:BLUE_KALOS_R14_RIVAL_F,"Serena",0).nil? &&
      GameData::Trainer.try_get(:BLUE_KALOS_R14_RANGER,"Nash",0).nil?,
      "unexpected optional/future story installed")
    flags[gen::GRID]=gen::TRANSMITTING # Prior native console receipt only.
    keys=(0...4).map { |i| tower.key(i) }
    win="prism_clemont_won"
    check((keys+[win,"prism_tm24_received",laverre::RIVAL_RECEIPT,laverre::TREVOR_COMPARISON]).none? { |k| flags.key?(k) } &&
      !BlueRegions.local_achievements(state,"KALOS").include?("VOLTAGE"),"fresh Clemont checkpoint required")
    keys.each { |key| flags[key]=true }
    check(BlueRegions.award(state,"KALOS","VOLTAGE"),"verified regional badge cannot be restored")
    flags[win]=true # Authentic native Clemont receipt. No battle, item or payment replay.
    check(!flags.key?("starter") && !flags.key?(house::STORY) && !house.ready? && !house.open?,
      "Casarão or next optional state unexpectedly seeded")
    flags["starter"]="CHESPIN" # Original starter from 46581648432, no replay or party transfer.
    rival=laverre.rival_profile(flags,$player)
    check(rival==[:BLUE_KALOS_R14_RIVAL_F,"Serena",0] && house.flags.equal?(flags),
      "exact later Serena receipt would not match this stock avatar")
    receipt=laverre::RIVAL_RECEIPT
    rival_value="Serena:0"
    tip=500
    cold=Marshal.dump(flags)
    warm=Marshal.dump(flags.merge(receipt=>rival_value))
    heard=Marshal.dump(flags.merge(receipt=>rival_value,house::STORY=>{"heard"=>true,"tip"=>tip}))
    snapshots=[cold,warm,heard]
    achievements=Marshal.dump(state["achievements"])
    family=Marshal.dump($player.party)
    bag=Marshal.dump($bag); badges=$player.badges.dup; money=$player.money; money_stat=$stats.battle_money_gained
    check(money.is_a?(Integer) && money>=tip && house::TIPS==[100,500,1000],"stock fixture cannot demonstrate exact optional tip")
    @dialogue=[]; @choices=[]; @confirm=[]
    check(house.method(:pbMessage).owner==Object && house.method(:pbConfirmMessage).owner==Object,
      "stock Casarão dialogue unavailable")
    house.define_singleton_method(:pbMessage) { |text,*args| KalosR14ScaryHouseWindowsProof.record(text,*args) }
    house.define_singleton_method(:pbConfirmMessage) { |text,*args| KalosR14ScaryHouseWindowsProof.confirm(text,*args) }
    marks={power::READY_FILE=>power::READY_VALUE,gen::READY_FILE=>gen::READY_VALUE,north::READY_FILE=>north::READY_VALUE,
           tower::READY_FILE=>tower::READY_VALUE,laverre::READY_FILE=>laverre::READY_VALUE,house::READY_FILE=>house::READY_MARK}
    check(marks.keys.none? { |p| File.exist?(p) || File.symlink?(p) },"local markers already exist")
    $map_factory.setup(trail); $game_player.moveto(17,27)
    scene,old=Scene_Map.new,$scene
    visits=[]; phase=0
    denied=_INTL("Shauna: Vamos dar uma olhada no casarão depois da sua revanche na entrada da trilha.")
    story=[
      _INTL("Shauna: Então era aqui que começava o boato. Vamos ouvir o que ele tem a dizer."),
      _INTL("Contador: Numa noite de chuva, contei passos no corredor. Quando acendi a luz, só havia marcas no teto."),
      _INTL("Contador: Desde então, antes de fechar esta porta, conto meus próprios passos. Às vezes são um a mais."),
      _INTL("Contador: Quer deixar uma gorjeta pela história?"),
      _INTL("Shauna: Já ouvi o bastante! Vamos voltar à trilha e seguir para Laverre.")
    ]
    repeat=_INTL("Contador: A história acabou. A saída fica atrás de você, para a trilha.")
    begin
      $scene=scene; scene.send(:createSpritesets)
      marks.each { |p,val| File.open(p,"wx") { |f| f.write(val) } }
      check(gen.combat_complete? && gen.power_online? && tower.voltage_open? && laverre.route_open? && house.ready? && !house.open?,
        "prior native Route 14 arrival does not match regional receipts")
      trace("KALOS_NATIVE_LAVERRE_EARLIER_GATE_RECEIPTS_RESTORED_NOT_REPLAYED")
      rows.each do |op,row|
        invariants={
          map: at==row[0,3], shared_state: state.equal?($PokemonGlobal.blue_regions) && north.state.equal?(state) &&
            tower.flags.equal?(flags) && laverre.flags.equal?(flags) && house.flags.equal?(flags),
          flags: Marshal.dump(flags)==snapshots[phase], readiness: power.ready? && gen.ready? && north.ready? && tower.ready? &&
            laverre.ready? && house.ready? && (house.open? == (phase>0)),
          prior: gen.power_online? && north.north_open? && tower.arena_open? && tower.voltage_open? && laverre.route_open?,
          badges: $player.badges==badges && Marshal.dump(state["achievements"])==achievements,
          optional_absent: !flags.key?(laverre::TREVOR_COMPARISON) && !defined?(BlueKalosBallFactory) &&
            %w[r14_nash_won r14_anina_won r14_tm06_received].none? { |k| flags.key?(k) } &&
            !defined?(BlueKalosMountainDex) && !defined?(BlueKalosLaverreServices) && !defined?(BlueKalosLaverreGym),
          unrelated: fly_disabled?(route) && !defined?(BlueKalosLumioseCabBindings) &&
            !route.ready? && !surf.ready? && !surf.route_open?,
          inventory: Marshal.dump($bag)==bag, party: Marshal.dump($player.party)==family,
          payout: $player.money==money-(phase==2 ? tip : 0) && $stats.battle_money_gained==money_stat,
          battle: $scene.equal?(scene) && $PokemonGlobal.partner.nil? && $game_temp.battle_rules.empty?
        }
        invalid=invariants.reject { |_,ok| ok }.keys
        check(invalid.empty?,"op=#{op} at=#{at.inspect} expected=#{row[0,3].inspect} failed=#{invalid.inspect}")
        case op
        when "W"; walk(scene,*row)
        when "D"
          checked_gate(row,room)
          check(phase==0 && !house.open? && @dialogue.empty?,"missing prior-rival denial")
          blocked_port(scene,row,denied)
          check(at==[trail,11,6] && @dialogue==[denied] && visits.empty? &&
            @choices.empty? && @confirm.empty? && Marshal.dump(flags)==cold && $player.money==money,
            "original portal did not refuse when rival receipt absent")
          trace("KALOS_NATIVE_R14_CASARAO_WITHOUT_RIVAL_RECEIPT_DENIED")
          # Restores only the certified 46811296554 prior native win, no replay or reward.
          flags[receipt]=rival_value
          phase=1
          check(house.open? && Marshal.dump(flags)==warm,"only the exact prior Serena receipt should open Casarão")
        when "B"
          check(phase==1 && visits==[room] && $game_map.events.keys.sort==[1,3301],
            "original host scope or contact unavailable")
          @mode=op
          native_action(scene,row,"KALOS_R14_SCARY_HOST","host")
          @mode=nil
          check(@dialogue==[denied]+story && @choices.length==1 && @confirm.length==1 &&
            flags[house::STORY]=={"heard"=>true,"tip"=>tip} && Marshal.dump(flags)==heard &&
           $player.money==money-tip && $stats.battle_money_gained==money_stat &&
            Marshal.dump($bag)==bag && !house.instance_variable_get(:@telling),
            "true story/optional confirmed payment didn't match exactly once")
          phase=2
          trace("KALOS_NATIVE_R14_CASARAO_REAL_STORY_CONFIRMED_TIP_500_ONCE")
        when "R"
          native_action(scene,row,"KALOS_R14_SCARY_HOST","host")
          check(phase==2 && @dialogue==[denied]+story+[repeat] && @choices.length==1 && @confirm.length==1 &&
            Marshal.dump(flags)==heard && $player.money==money-tip,"story repeat changed previous receipt or asked for money")
        when "T"
          if row==entry
            check(phase==1 && house.open?,"real gate not authorized by the earlier receipt")
            checked_gate(row,room)
          else
            check(row==exit_route && phase==2,"unexpected return or untouched story")
            verify_direct(row,"R14",trail,11,6,2)
          end
          transfer(scene,row); visits<<$game_map.map_id
        end
      end
      check(phase==2 && @dialogue==[denied]+story+[repeat] && Marshal.dump(flags)==heard,"native Casarão roundtrip incomplete")
    ensure
      marks.keys.each { |p| File.delete(p) if File.file?(p) && !File.symlink?(p) }
      house.singleton_class.send(:remove_method,:pbMessage,:pbConfirmMessage)
      scene.send(:disposeSpritesets); $scene=old
    end
    check(visits==[room,trail] && at==[trail,17,27] && !laverre.ready? && !laverre.route_open? && !house.ready? && !house.open? &&
          !north.ready? && !north.north_open? && !tower.ready? && !gen.ready? && !power.ready? && tower.voltage_open? &&
          fly_disabled?(route) && Marshal.dump($bag)==bag && Marshal.dump(flags)==heard &&
           $player.money==money-tip && $stats.battle_money_gained==money_stat && $player.badges==badges &&
          Marshal.dump(state["achievements"])==achievements,"failed native Casarão return or cleanup")
    File.write(File.join(root,"native-proof.txt"),MARKER)
  end

  def self.record(text,*args)
    @dialogue<<text
    return nil if args.empty?
    options=[100,500,1000].map { |amount| _INTL("Deixar {1}",amount) } << _INTL("Não deixar gorjeta")
    check(@mode=="B" && args==[options,-1] && text==_INTL("Contador: Quer deixar uma gorjeta pela história?") &&
      @choices.empty?,"wrong native optional tip menu or unexpected repeat")
    @choices<<args
    1 # The original choice for 500; pricing and transfer stay with the authored callback.
  end

  def self.confirm(text,*args)
    check(@mode=="B" && args.empty? && @choices.length==1 && @confirm.empty? &&
      text==_INTL("Entregar {1} em dinheiro do jogo?",500),"wrong native tip confirmation")
    @confirm<<text
    true
  end

  def self.checked_gate(row,room)
    e=event(row,1)
    check(e.name=="Kalos Portal R14_CASARAO" && e.list.map { |c| [c.code,c.indent,c.parameters] }==
      [[111,0,[12,"BlueKalosR14ScaryHouse.open?"]],[201,1,[0,room,8,12,8,0]],
       [0,1,[]],[411,0,[]],[355,1,["BlueKalosR14ScaryHouse.closed"]],[0,1,[]],[412,0,[]],[0,0,[]]],
      "wrong actual R14 Casarão native portal")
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
    check(e.starting,"native closed Casarão portal never activated")
    loop do
      frame(scene)
      check([[map,x,y],[map,x+dx,y+dy]].include?(at),"closed Casarão portal moved to another map")
      break unless e.starting || $game_player.moving? || $game_player.jumping? || $game_system.map_interpreter.running?
      check(System.uptime<due,"closed Casarão interpreter stalled")
    end
    check(@dialogue[count..]==[expected] && !$game_temp.player_transferring,"wrong original Casarão denial")
    walk(scene,map,x+dx,y+dy,10-d) if at==[map,x+dx,y+dy]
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
          [[355,["BlueKalosR14ScaryHouse.#{handler}"]],[0,[]]],"wrong authored Casarão host")
    $game_map.events.each_value(&:clear_starting); $game_player.turn_generic(row[4])
    check($game_player.check_event_trigger_there([0]) && e.starting,"native Casarão host did not start")
    due=System.uptime+12
    loop do
      frame(scene)
      check(at==row[0,3],"Casarão host moved the player")
      break if !e.starting && !$game_system.map_interpreter.running?
      check(System.uptime<due,"Casarão host stalled")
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
