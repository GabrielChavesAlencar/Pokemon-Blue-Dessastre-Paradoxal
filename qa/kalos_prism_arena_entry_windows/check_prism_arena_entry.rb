# Original Prism arena entrance and return without Clemont interaction.
module KalosPrismArenaEntryWindowsProof
  MARKER="KALOS_WINDOWS_PRISM_ARENA_ENTRY_NATIVE_OK:THREE_DENIED_FOUR_RECEIPTS_PHYSICAL_ARENA_RETURN_NO_BATTLE"
  COUNTS={"W"=>78,"T"=>2,"D"=>1,"A"=>1}.freeze
  KEYS=%w[TORRE_PRISMA_QUIZ TORRE_PRISMA_ARENA].freeze
  def self.check(ok,msg); raise "Kalos Prism Arena Entry QA: #{msg}" unless ok; end
  def self.at; [$game_map.map_id,$game_player.x,$game_player.y]; end
  def self.trace(s); File.open(@trace,"a") { |f| f.puts(s) }; end
  def self.run
    work=File.realpath(ENV.fetch("RUNNER_TEMP"))
    root=File.realpath(ENV.fetch("KALOS_WINDOWS_PRISM_ARENA_ENTRY_RESULT")); game=File.realpath(Dir.pwd)
    check(ENV.fetch("GITHUB_ACTIONS")=="true" && ENV.fetch("RUNNER_ENVIRONMENT")=="github-hosted" &&
      root==File.join(work,"Kalos-Windows-QA-result") && game==File.join(work,"Kalos-Windows-Stock") &&
      !defined?(BlueKalosCoumarineRail) && !defined?(BlueRegionTravel) && !defined?(BlueRegionalPolicy) &&
      !defined?(BlueRegions),"requires detached stock Windows")
    @trace=File.join(root,"stages.txt"); trace("STOCK_WINDOWS_BOOT_GAME_SETUP_COMPLETE")
    id_rows=File.readlines("Data/prism-arena-entry-windows-ids.txt",chomp:true).map do |line|
      key,id,*extra=line.split(",")
      check(KEYS.include?(key) && id.match?(/\A[1-9][0-9]{0,2}\z/) && extra.empty?,"bad fixture alias")
      [key,Integer(id,10)]
    end
    ids=id_rows.to_h
    check(id_rows.length==2 && ids.keys.sort==KEYS.sort && ids.values.uniq.length==2,"expected exact quiz/arena endpoints")
    quiz,arena=ids.values_at(*KEYS)
    rows=File.readlines("Data/prism-arena-entry-windows-steps.txt",chomp:true).map do |line|
      op,*row=line.split(",")
      check(COUNTS.key?(op) && row.length=={"W"=>4,"T"=>9,"D"=>9,"A"=>5}.fetch(op),"malformed native itinerary")
      ints=row.map { |s| Integer(s,10) }
      check(ids.value?(ints[0]) && (!%w[T D].include?(op) || ids.value?(ints[5])),"out-of-scope map")
      [op,ints]
    end
    entry=[quiz,15,3,2,8,arena,10,15,8]
    leader=[arena,10,5,2901,8]
    exit_route=[arena,10,15,1,2,quiz,15,3,2]
    check(rows.reject { |op,_| op=="W" }==[["D",entry],["T",entry],["A",leader],["T",exit_route]] &&
      COUNTS.all? { |op,n| rows.count { |k,_| k==op }==n },"wrong authored Prism arena itinerary")
    %w[RegionsData.rb Regions.rb KalosOpeningStory.rb KalosPostViola.rb KalosCamphrier.rb KalosRouteSeven.rb KalosConnecting.rb KalosAmbrette.rb KalosGlittering.rb KalosCyllage.rb KalosCyllageField.rb KalosGeosenge.rb KalosReflection.rb KalosRoute12Surf.rb KalosCoumarineCoast.rb KalosCoumarineRail.rb KalosCoumarineGym.rb KalosRoute13Fly.rb KalosPowerPlant.rb KalosPowerGenerator.rb KalosLumioseNorth.rb KalosPrismTower.rb].each { |f| load File.join(game,"Data",f) }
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
    north=BlueKalosLumioseNorth; tower=BlueKalosPrismTower
    check(north.state.equal?(state) && tower.flags.equal?(flags) && !north.ready? && !north.north_open? &&
      !tower.ready? && !tower.entry_open? && !tower.arena_open? &&
      !defined?(BlueKalosLumioseCabBindings) && !north.line(:north) && !north.line(:south) &&
      GameData::Trainer.try_get(:BLUE_KALOS_PRISM_LEADER,"Clemont",0).nil?,
      "native city readiness or leader roster leaked before test composition")
    flags[gen::GRID]=gen::TRANSMITTING # Independently verified in native console run 46789692225.
    three=[tower.key(0),tower.key(1),tower.key(2)]
    fourth=tower.key(3)
    check((three+[fourth]).none? { |key| flags.key?(key) },"quiz receipt record not fresh")
    three.each { |key| flags[key]=true } # Independently verified in native runs 46798841802, 46800861497, 46802030651.
    snapshot=Marshal.dump(flags)
    eligible=Marshal.dump(flags.merge(fourth=>true))
    party=Marshal.dump($player.party)
    bag=Marshal.dump($bag); badges=$player.badges.dup; achievements=Marshal.dump(state["achievements"]); money=$player.money
    money_stat=$stats.battle_money_gained
    @dialogue=[]
    check(tower.method(:pbMessage).owner==Object,"stock dialogue receiver unavailable")
    tower.define_singleton_method(:pbMessage) { |text,*| KalosPrismArenaEntryWindowsProof.record(text) }
    marks={power::READY_FILE=>power::READY_VALUE,gen::READY_FILE=>gen::READY_VALUE,
           north::READY_FILE=>north::READY_VALUE,tower::READY_FILE=>tower::READY_VALUE}
    check(marks.keys.none? { |p| File.exist?(p) || File.symlink?(p) },"local markers already exist")
    $map_factory.setup(quiz); $game_player.moveto(14,23)
    scene,old=Scene_Map.new,$scene
    visits=[]; reached=false
    denied=_INTL("Resolva as quatro perguntas de Bonnie e vença os desafios corretos para subir.")
    begin
      $scene=scene; scene.send(:createSpritesets)
      marks.each { |p,val| File.open(p,"wx") { |f| f.write(val) } }
      check(gen.combat_complete? && gen.power_online? && tower.entry_open? && !tower.arena_open? &&
        three.all? { |k| flags[k]==true } && !flags.key?(fourth),
        "three correct receipts and powered tower must not open arena")
      rows.each do |op,row|
        admitted=snapshot==eligible
        invariants={
          map: at==row[0,3], identity: state.equal?($PokemonGlobal.blue_regions) && north.state.equal?(state) && tower.flags.equal?(flags),
          flags: Marshal.dump(flags)==snapshot, ready: power.ready? && gen.ready? && north.ready? && tower.ready?,
          power: gen.combat_complete? && gen.power_online? && north.north_open? && tower.entry_open?,
          arena: tower.arena_open? == admitted && flags.key?(fourth)==admitted,
          future: !tower.voltage_open? && fly_disabled?(route) && !defined?(BlueKalosLumioseCabBindings) &&
            !route.ready? && !surf.ready? && !surf.route_open?,
          badge: $player.badges==badges && Marshal.dump(state["achievements"])==achievements,
          cash: $player.money==money && $stats.battle_money_gained==money_stat,
          inventory: Marshal.dump($bag)==bag, party: Marshal.dump($player.party)==party,
          battle: $scene.equal?(scene) && $PokemonGlobal.partner.nil? && $game_temp.battle_rules.empty?
        }
        invalid=invariants.reject { |_,ok| ok }.keys
        check(invalid.empty?,"op=#{op} at=#{at.inspect} expected=#{row[0,3].inspect} failed=#{invalid.inspect}")
        case op
        when "W"; walk(scene,*row)
        when "D"
          gate(row,"TORRE_PRISMA_ARENA",arena,10,15,8)
          blocked_port(scene,row,denied)
          check(@dialogue==[denied] && at==[quiz,15,3] && !tower.arena_open? && Marshal.dump(flags)==snapshot,
            "original arena gate failed to deny three of four")
          trace("KALOS_NATIVE_PRISM_ARENA_THREE_QUIZZES_DENIED")
          # Restore only the actual fourth receipt already witnessed in native run 46804026749.
          flags[fourth]=true
          snapshot=eligible
          check(tower.arena_open? && Marshal.dump(flags)==eligible,"native fourth receipt did not open arena")
          trace("KALOS_NATIVE_PRISM_FOURTH_RECEIPT_RESTORED_NOT_REPLAYED")
        when "A"
          e=event(row,0)
          check(e.name=="KALOS_LEADER_CLEMONT" && e.list.map { |c| [c.code,c.parameters] }==
            [[355,["BlueKalosPrismTower.clemont"]],[0,[]]] && !e.starting &&
            !$game_system.map_interpreter.running? && @dialogue==[denied] && at==[arena,10,5],
            "original leader approach wrong or interacted unexpectedly")
          reached=true
          trace("KALOS_NATIVE_PRISM_ARENA_REAL_WALK_TO_LEADER_NOT_INTERACTED")
        when "T"
          if row[5]==arena
            gate(row,"TORRE_PRISMA_ARENA",arena,10,15,8)
          else
            e=event(row,1)
            check(reached && e.name=="Kalos Portal TORRE_PRISMA_QUIZ" &&
              e.list.map { |c| [c.code,c.indent,c.parameters] }==[[201,0,[0,quiz,15,3,2,0]],[0,0,[]]],
              "authored quiz return missing")
          end
          transfer(scene,row); visits<<$game_map.map_id
        end
      end
      check(reached && tower.arena_open? && !tower.voltage_open? && Marshal.dump(flags)==eligible &&
        GameData::Trainer.try_get(:BLUE_KALOS_PRISM_LEADER,"Clemont",0).nil?,
        "arena proof did not stay geographically scoped")
    ensure
      marks.keys.each { |p| File.delete(p) if File.file?(p) && !File.symlink?(p) }
      tower.singleton_class.send(:remove_method,:pbMessage)
      scene.send(:disposeSpritesets); $scene=old
    end
    check(visits==[arena,quiz] && at==[quiz,14,23] && !north.ready? && !north.north_open? &&
          !tower.ready? && !tower.entry_open? && !tower.arena_open? && !gen.ready? && !power.ready? &&
          !tower.voltage_open? && fly_disabled?(route) && Marshal.dump($bag)==bag && Marshal.dump(flags)==eligible &&
          $player.money==money && $stats.battle_money_gained==money_stat && $player.badges==badges &&
          Marshal.dump(state["achievements"])==achievements,
          "failed native arena visit, return or cleanup")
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
      [[111,0,[12,"BlueKalosPrismTower.arena_open?"]],[201,1,[0,dest,tx,ty,facing,0]],
       [0,1,[]],[411,0,[]],[355,1,["BlueKalosPrismTower.arena_blocked"]],[0,1,[]],[412,0,[]],[0,0,[]]],
      "wrong authored gated arena port")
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
