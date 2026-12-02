# Detached runner candidate. Never inherently writes a PBS file, item database or save.
module KalosLaverreDazzlingItemQA
  ID=:BLUE_KALOS_TM99_DAZZLINGGLEAM
  FIELDS={
    id: ID, real_name: "MT99 (Kalos)", real_name_plural: "MT99 (Kalos)",
    pocket: 9, price: 0, sell_price: 0, field_use: 5, battle_use: 0,
    consumable: true, move: :DAZZLINGGLEAM,
    real_description: "Máquina de QA de Laverre para Dazzling Gleam."
  }.freeze

  def self.install
    raise "Detached Dazzling Gleam QA key collision" if GameData::Item.exists?(ID)
    raise "Missing original Dazzling Gleam move" unless GameData::Move.exists?(:DAZZLINGGLEAM)
    GameData::Item.register(FIELDS.dup)
    result=GameData::Item.get(ID)
    unless result.id==ID && result.move==:DAZZLINGGLEAM && result.field_use==5 &&
           result.consumable && result.is_TR?
      rollback(result)
      raise "Detached Dazzling Gleam QA machine schema mismatch"
    end
    result
  end

  def self.rollback(instance)
    raise "Detached Dazzling Gleam QA ownership drift" unless GameData::Item::DATA[ID].equal?(instance)
    GameData::Item::DATA.delete(ID)
    raise "Detached Dazzling Gleam QA rollback failed" if GameData::Item.exists?(ID)
  end
end

# Detached namespaced Valerie reward; stock Waterfall remains untouched.
module KalosLaverreDazzlingWindowsProof
  MARKER="KALOS_WINDOWS_LAVERRE_DAZZLING_NATIVE_OK:BADGE_ONLY_DENIED_KALOS_TR_ONCE_STOCK_TM99_INTACT_ROLLBACK"
  COUNTS={"W"=>76,"T"=>4,"D"=>1,"F"=>1,"R"=>1}.freeze
  KEYS=%w[LAVERRE_ALA_LESTE LAVERRE_VALERIE].freeze
  def self.check(ok,msg); raise "Kalos Laverre Dazzling QA: #{msg}" unless ok; end
  def self.at; [$game_map.map_id,$game_player.x,$game_player.y]; end
  def self.trace(s); File.open(@trace,"a") { |f| f.puts(s) }; end
  def self.run
    work=File.realpath(ENV.fetch("RUNNER_TEMP"))
    root=File.realpath(ENV.fetch("KALOS_WINDOWS_LAVERRE_DAZZLING_RESULT")); game=File.realpath(Dir.pwd)
    check(ENV.fetch("GITHUB_ACTIONS")=="true" && ENV.fetch("RUNNER_ENVIRONMENT")=="github-hosted" &&
      root==File.join(work,"Kalos-Windows-QA-result") && game==File.join(work,"Kalos-Windows-Stock") &&
      !defined?(BlueKalosCoumarineRail) && !defined?(BlueRegionTravel) && !defined?(BlueRegionalPolicy) &&
      !defined?(BlueRegions),"requires detached stock Windows")
    @trace=File.join(root,"stages.txt"); trace("STOCK_WINDOWS_BOOT_GAME_SETUP_COMPLETE")
    id_rows=File.readlines("Data/laverre-dazzling-windows-ids.txt",chomp:true).map do |line|
      key,id,*extra=line.split(",")
      check(KEYS.include?(key) && id.match?(/\A[1-9][0-9]{0,2}\z/) && extra.empty?,"bad fixture alias")
      [key,Integer(id,10)]
    end
    ids=id_rows.to_h
    check(id_rows.length==2 && ids.keys.sort==KEYS.sort && ids.values.uniq.length==2,"expected exact east wing/arena endpoints")
    east,arena=ids.values_at(*KEYS)
    rows=File.readlines("Data/laverre-dazzling-windows-steps.txt",chomp:true).map do |line|
      op,*row=line.split(",")
      check(COUNTS.key?(op) && row.length=={"W"=>4,"T"=>9,"D"=>5,"F"=>5,"R"=>5}.fetch(op),"malformed native itinerary")
      ints=row.map { |s| Integer(s,10) }
      check(ids.value?(ints[0]) && (op!="T" || ids.value?(ints[5])),"out-of-scope map")
      [op,ints]
    end
    entry=[east,10,3,3,8,arena,10,14,8]
    leader=[arena,10,5,3301,8]
    exit_route=[arena,10,14,1,2,east,10,3,2]
    check(rows.reject { |op,_| op=="W" }==
      [["T",entry],["D",leader],["F",leader],["T",exit_route],["T",entry],["R",leader],["T",exit_route]] &&
      COUNTS.all? { |op,n| rows.count { |k,_| k==op }==n },"wrong authored reward itinerary")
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
      services.flags.equal?(flags) && gym.flags.equal?(flags) && !gym.ready? && !services.ready? &&
      !defined?(BlueKalosBallFactory) && GameData::Trainer.try_get(:BLUE_KALOS_VALERIE_LEADER,"Valerie",0).nil?,
      "battle roster or future services unexpectedly mounted")
    flags[gen::GRID]=gen::TRANSMITTING
    quizzes=(0...4).map { |i| tower.key(i) }
    old_win="prism_clemont_won"; win="laverre_valerie_won"; receipt="laverre_tm99_received"
    gym_wins=gym::TRAINERS.values.map(&:last)
    seals=gym::SEALS.values.map(&:first)
    check((quizzes+[old_win,win,receipt]+gym_wins+seals).none? { |k| flags.key?(k) } &&
      BlueRegions.local_achievements(state,"KALOS").none? { |k| %w[VOLTAGE FAIRY].include?(k) },"fresh story required")
    quizzes.each { |key| flags[key]=true }
    check(BlueRegions.award(state,"KALOS","VOLTAGE") && BlueRegions.award(state,"KALOS","FAIRY"),
      "verified local milestone pair not accepted")
    flags[old_win]=true
    (gym_wins+seals).each { |k| flags[k]=true }
    # Partial checkpoint intentionally excludes the previous true leader win for the cold native check.
    flags_phase=[flags,flags.merge(win=>true),flags.merge(win=>true,receipt=>true)].map { |h| Marshal.dump(h) }
    item=KalosLaverreDazzlingItemQA::ID
    wrong=GameData::Item.get(:TM99)
    check(wrong.move==:WATERFALL && wrong.is_TR? && wrong.field_use==5 && wrong.pocket==9 &&
      [:TM21,:TM079].all? { |id| GameData::Item.get(id).move==:DAZZLINGGLEAM } &&
      !GameData::Item.exists?(item) && $bag.quantity(:TM99)==0,
      "candidate must start with unmodified, exact conflicting and comparator stock item rows")
    original=Marshal.dump(GameData::Item::DATA)
    protected=[:TM99,:TM21,:TM079].to_h { |id| [id,Marshal.dump(GameData::Item.get(id))] }
    bag=Marshal.dump($bag); badges=$player.badges.dup; party=Marshal.dump($player.party)
    achievements=Marshal.dump(state["achievements"]); money=$player.money; money_stat=$stats.battle_money_gained
    phase=0; @dialogue=[]; @receipts=[]; @grants=[]; @receiving=false
    receiver=gym.method(:pbReceiveItem)
    check(receiver.owner==Object && gym.method(:pbMessage).owner==Object,"stock permissions or item receiver unavailable")
    gym.define_singleton_method(:pbMessage) { |msg,*| KalosLaverreDazzlingWindowsProof.record(msg) }
    gym.define_singleton_method(:pbReceiveItem) do |offered,quantity=1|
      KalosLaverreDazzlingWindowsProof.reward(receiver,offered,quantity)
    end
    marks={power::READY_FILE=>power::READY_VALUE,gen::READY_FILE=>gen::READY_VALUE,north::READY_FILE=>north::READY_VALUE,
           tower::READY_FILE=>tower::READY_VALUE,laverre::READY_FILE=>laverre::READY_VALUE,gym::READY_FILE=>gym::READY_VALUE}
    check(marks.keys.none? { |p| File.exist?(p) || File.symlink?(p) },"local markers already exist")
    $map_factory.setup(east); $game_player.moveto(14,15)
    scene,old=Scene_Map.new,$scene
    visits=[]; claimed_bag=nil; machine=nil
    begin
      $scene=scene; scene.send(:createSpritesets)
      marks.each { |p,val| File.open(p,"wx") { |f| f.write(val) } }
      machine=KalosLaverreDazzlingItemQA.install
      check(GameData::Item.get(item).equal?(machine) && machine.pocket==9 && machine.move==:DAZZLINGGLEAM &&
        $bag.quantity(item)==0 && gym.arena_open? && !gym.fairy_open?,"isolated item/arena prerequisites unexpected")
      preview=Marshal.load(bag)
      check(preview.add(item,1) && preview.quantity(item)==1,"test bag could not preview single distinct machine")
      claimed_bag=Marshal.dump(preview)
      trace("KALOS_NATIVE_LAVERRE_STOCK_TM99_WATERFALL_AND_KALOS_DAZZLING_DISTINCT")
      rows.each do |op,row|
        @mode=op
        invariants={
          map: at==row[0,3], identity: state.equal?($PokemonGlobal.blue_regions) && gym.flags.equal?(flags) &&
            north.state.equal?(state) && services.flags.equal?(flags),
          flags: Marshal.dump(flags)==flags_phase[phase], ready: gym.ready? && gym.gym_open? && gym.arena_open? &&
            gen.power_online? && tower.voltage_open? && !services.ready?,
          badge: gym.fairy_open? == (phase>=1) && $player.badges==badges &&
            Marshal.dump(state["achievements"])==achievements,
          stock_items: protected.all? { |id,before| Marshal.dump(GameData::Item.get(id))==before },
          bag: Marshal.dump($bag)==(phase==2 ? claimed_bag : bag), party: Marshal.dump($player.party)==party,
          money: $player.money==money && $stats.battle_money_gained==money_stat,
          no_combat: $scene.equal?(scene) && $PokemonGlobal.partner.nil? && $game_temp.battle_rules.empty?,
          scope: fly_disabled?(route) && !defined?(BlueKalosBallFactory) && !surf.route_open?
        }
        invalid=invariants.reject { |_,ok| ok }.keys
        check(invalid.empty?,"op=#{op} at=#{at.inspect} failed=#{invalid.inspect}")
        case op
        when "W"; walk(scene,*row)
        when "D"
          check(visits==[arena] && phase==0 && !gym.fairy_open?,"partial badge-only checkpoint invalid")
          native_action(scene,row,"KALOS_FAIRY_VALERIE","valerie")
          check(@grants.empty? && @dialogue.empty? && @receipts.empty? && Marshal.dump(flags)==flags_phase[0] &&
            Marshal.dump($bag)==bag && !gym.fairy_open?,"regional badge without original win incorrectly claimed reward")
          trace("KALOS_NATIVE_LAVERRE_DAZZLING_BADGE_ONLY_DENIED")
          flags[win]=true # Genuine previous leader receipt from 46826180717, without repeating any fight.
          phase=1
          check(gym.fairy_open? && !flags.key?(receipt),"actual previous Valerie result not recognized")
        when "F"
          native_action(scene,row,"KALOS_FAIRY_VALERIE","valerie")
          check(@grants==[[item,1,1,true]] && @dialogue.empty? && @receipts.length==2 &&
            @receipts[0].start_with?("\\me[Machine get]") &&
            @receipts[0].include?(GameData::Move.get(:DAZZLINGGLEAM).name) &&
            @receipts[1].include?("<icon=bagPocket#{machine.pocket}>") &&
            Marshal.dump($bag)==claimed_bag && Marshal.dump(flags)==flags_phase[2] &&
            protected.all? { |id,before| Marshal.dump(GameData::Item.get(id))==before },
            "single scoped original receipt, move association or unmodified stock items missing")
          phase=2
          trace("KALOS_NATIVE_LAVERRE_DAZZLING_NATIVE_TR_ONE_NOT_WATERFALL")
        when "R"
          check(visits==[arena,east,arena],"repeat not after physical re-entry")
          native_action(scene,row,"KALOS_FAIRY_VALERIE","valerie")
          check(@grants==[[item,1,1,true]] && @dialogue.empty? && @receipts.length==2 &&
            Marshal.dump($bag)==claimed_bag && Marshal.dump(flags)==flags_phase[2],
            "physical re-entry duplicated the award or prompted a battle")
        when "T"
          if row[5]==arena
            gate(row,"LAVERRE_VALERIE",arena,10,14,8)
          else
            e=event(row,1)
            check(e.name=="Kalos Portal LAVERRE_ALA_LESTE" && e.list.map { |c| [c.code,c.indent,c.parameters] }==
              [[201,0,[0,east,10,3,2,0]],[0,0,[]]],"authored east return missing")
          end
          transfer(scene,row); visits<<$game_map.map_id
        end
      end
      check(phase==2 && $bag.quantity(item)==1 && $bag.quantity(:TM99)==0,"exact isolated reward proof incomplete")
    ensure
      @mode=nil
      marks.keys.each { |p| File.delete(p) if File.file?(p) && !File.symlink?(p) }
      gym.singleton_class.send(:remove_method,:pbMessage,:pbReceiveItem)
      if machine
        present=$bag.quantity(item)
        check(present<=1 && (present==0 || $bag.remove(item,1)),"detached award bag cleanup failed")
        KalosLaverreDazzlingItemQA.rollback(machine)
      end
      scene.send(:disposeSpritesets); $scene=old
    end
    check(visits==[arena,east,arena,east] && at==[east,14,15] && !gym.ready? && !gym.arena_open? &&
          gym.fairy_open? && !GameData::Item.exists?(item) && Marshal.dump(GameData::Item::DATA)==original &&
          Marshal.dump($bag)==bag && Marshal.dump(flags)==flags_phase[2] && $player.money==money &&
          $stats.battle_money_gained==money_stat && $player.badges==badges &&
          Marshal.dump(state["achievements"])==achievements,
          "failed native reward/return or isolated registered item rollback")
    File.write(File.join(root,"native-proof.txt"),MARKER)
  end

  def self.reward(receiver,id,quantity)
    check(@mode=="F" && id==KalosLaverreDazzlingItemQA::ID && quantity==1 &&
      @grants.empty? && @receipts.empty? && @receiving==false && $bag.quantity(id)==0 &&
      BlueKalosLaverreGym.fairy_open?,"early/wrong/duplicate item delivery")
    @receiving=true
    begin
      granted=receiver.call(id,quantity)
    ensure
      @receiving=false
    end
    @grants<<[id,quantity,$bag.quantity(id),granted]
    granted
  end

  def self.record(msg)
    (@receiving ? @receipts : @dialogue)<<msg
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

  def self.native_action(scene,row,name,handler,seconds=12)
    e=event(row,0)
    check(e.name==name && e.list.map { |c| [c.code,c.parameters] }==
          [[355,["BlueKalosLaverreGym.#{handler}"]],[0,[]]],"wrong author leader event")
    $game_map.events.each_value(&:clear_starting); $game_player.turn_generic(row[4])
    check($game_player.check_event_trigger_there([0]) && e.starting,"native Valerie event did not start")
    due=System.uptime+seconds
    loop do
      frame(scene)
      check(at==row[0,3],"Valerie changed player position")
      break if !e.starting && !$game_system.map_interpreter.running?
      check(System.uptime<due,"native Valerie interaction stalled")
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
