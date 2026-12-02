# Original console decline then local transmission and no duplicate.
module KalosPowerGridWindowsProof
  MARKER="KALOS_WINDOWS_POWER_GRID_NATIVE_OK:DECLINE_CONFIRM_REAL_TRANSMISSION_ONCE_LOCAL_RETURN"
  COUNTS={"W"=>90,"T"=>2,"D"=>1,"F"=>1,"R"=>1}.freeze
  KEYS=%w[USINA_GERADOR USINA_COMANDO].freeze
  def self.check(ok,msg); raise "Kalos Power Grid QA: #{msg}" unless ok; end
  def self.at; [$game_map.map_id,$game_player.x,$game_player.y]; end
  def self.trace(s); File.open(@trace,"a") { |f| f.puts(s) }; end
  def self.run
    work=File.realpath(ENV.fetch("RUNNER_TEMP"))
    root=File.realpath(ENV.fetch("KALOS_WINDOWS_POWER_GRID_RESULT")); game=File.realpath(Dir.pwd)
    check(ENV.fetch("GITHUB_ACTIONS")=="true" && ENV.fetch("RUNNER_ENVIRONMENT")=="github-hosted" &&
      root==File.join(work,"Kalos-Windows-QA-result") && game==File.join(work,"Kalos-Windows-Stock") &&
      !defined?(BlueKalosCoumarineRail) && !defined?(BlueRegionTravel) && !defined?(BlueRegionalPolicy) &&
      !defined?(BlueRegions),"requires detached stock Windows")
    @trace=File.join(root,"stages.txt"); trace("STOCK_WINDOWS_BOOT_GAME_SETUP_COMPLETE")
    id_rows=File.readlines("Data/power-grid-windows-ids.txt",chomp:true).map do |line|
      key,id,*extra=line.split(",")
      check(KEYS.include?(key) && id.match?(/\A[1-9][0-9]{0,2}\z/) && extra.empty?,"bad fixture alias")
      [key,Integer(id,10)]
    end
    ids=id_rows.to_h
    check(id_rows.length==2 && ids.keys.sort==KEYS.sort && ids.values.uniq.length==2,"expected exact two native gallery maps")
    gallery,command=ids.values_at(*KEYS)
    rows=File.readlines("Data/power-grid-windows-steps.txt",chomp:true).map do |line|
      op,*row=line.split(",")
      check(COUNTS.key?(op) && row.length=={"W"=>4,"T"=>9,"D"=>5,"F"=>5,"R"=>5}.fetch(op),"malformed native itinerary")
      ints=row.map { |s| Integer(s,10) }
      check(ids.value?(ints[0]) && (op!="T" || ids.value?(ints[5])),"out-of-scope map")
      [op,ints]
    end
    console=[command,13,7,2703,8]
    check(rows.reject { |op,_| op=="W" }==[["T",[gallery,17,2,2,8,command,12,18,8]],
      ["D",console],["F",console],["R",console],["T",[command,12,18,1,2,gallery,17,2,2]]] &&
      COUNTS.all? { |op,n| rows.count { |k,_| k==op }==n },"wrong authored console itinerary")
    %w[RegionsData.rb Regions.rb KalosOpeningStory.rb KalosPostViola.rb KalosCamphrier.rb KalosRouteSeven.rb KalosConnecting.rb KalosAmbrette.rb KalosGlittering.rb KalosCyllage.rb KalosCyllageField.rb KalosGeosenge.rb KalosReflection.rb KalosRoute12Surf.rb KalosCoumarineCoast.rb KalosCoumarineRail.rb KalosCoumarineGym.rb KalosRoute13Fly.rb KalosPowerPlant.rb KalosPowerGenerator.rb].each { |f| load File.join(game,"Data",f) }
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
    trace("KALOS_NATIVE_GRID_PRIOR_COMBAT_RESTORED_NOT_REPLAYED")
    item=GameData::Item.get(:FULLRESTORE)
    check(item.id==:FULLRESTORE && $bag.quantity(item.id)==0 && $bag.respond_to?(:add_all),
      "stock Full Restore record or clean bag changed")
    snapshot=Marshal.dump(flags)
    restored=Marshal.dump(flags.merge(gen::GRID=>gen::TRANSMITTING,gen::MASKED_VISIT=>true,gen::MASKED_REWARD=>true))
    party=Marshal.dump($player.party)
    bag=Marshal.dump($bag); badges=$player.badges.dup; achievements=Marshal.dump(state["achievements"])
    preview=Marshal.load(bag)
    check(preview.add_all(item.id,2) && preview.quantity(item.id)==2,"test bag cannot receive unmodified callback effects")
    with_items=Marshal.dump(preview)
    @dialogue=[]; @prompts=[]
    check(gen.method(:pbMessage).owner==Object && gen.method(:pbConfirmMessage).owner==Object,
      "stock dialogue/confirm receiver unavailable")
    gen.define_singleton_method(:pbMessage) { |text,*| KalosPowerGridWindowsProof.record(text) }
    gen.define_singleton_method(:pbConfirmMessage) { |text,*| KalosPowerGridWindowsProof.answer(text) }
    marks={power::READY_FILE=>power::READY_VALUE,gen::READY_FILE=>gen::READY_VALUE}
    check(marks.keys.none? { |p| File.exist?(p) || File.symlink?(p) },"local markers already exist")
    $map_factory.setup(gallery); $game_player.moveto(16,22)
    scene,old=Scene_Map.new,$scene
    visits=[]
    begin
      $scene=scene; scene.send(:createSpritesets)
      marks.each { |p,val| File.open(p,"wx") { |f| f.write(val) } }
      check(gen.combat_complete? && !gen.power_online? && !flags.key?(gen::GRID),
        "all prior combats must allow only actual local transmission")
      rows.each do |op,row|
        @mode=op
        check(at==row[0,3] && state.equal?($PokemonGlobal.blue_regions) && Marshal.dump(flags)==snapshot &&
          power.ready? && gen.ready? && gen.command_open? && gen.combat_complete? &&
          gen.power_online? == flags.key?(gen::GRID) && !defined?(BlueKalosLumioseNorth) &&
          !File.exist?("Data/blue-kalos-lumiose-north-ready.txt") && fly_disabled?(route) &&
          !route.ready? && !surf.ready? && !surf.route_open? &&
          $player.badges==badges && Marshal.dump(state["achievements"])==achievements &&
          Marshal.dump($bag)==bag && Marshal.dump($player.party)==party && $PokemonGlobal.partner.nil? &&
          $game_temp.battle_rules.empty?,"unexpected local map, inventory or non-grid progression")
        case op
        when "W"; walk(scene,*row)
        when "T"
          gate(row,"command","USINA_COMANDO",command,12,18,8) if row[5]==command
          transfer(scene,row); visits<<$game_map.map_id
        when "D"
          check(!gen.power_online? && @prompts.empty? && @dialogue.empty?,"decline requires original cold grid")
          native_action(scene,row,"KALOS_POWER_GRID_CONTROL","restore_grid")
          check(@prompts==["D"] && @dialogue.empty? && !gen.power_online? &&
            !flags.key?(gen::MASKED_VISIT) && !flags.key?(gen::MASKED_REWARD) &&
            !flags.key?(gen::GRID) && Marshal.dump(flags)==snapshot && Marshal.dump($bag)==bag,
            "decline unexpectedly transmitted power or changed original side effects")
          trace("KALOS_NATIVE_GRID_DECLINED_REMAINS_OFF")
        when "F"
          native_action(scene,row,"KALOS_POWER_GRID_CONTROL","restore_grid")
          expected=[_INTL("A Usina retomou a transmissão de energia em Kalos."),
            _INTL("Mascarado: Viemos investigar a queda de energia, mas você chegou antes de nós."),
            _INTL("Mascarada: A Usina está segura de novo. Temos algo que pode ajudar na sua viagem."),
            _INTL("Os dois mascarados entregaram 2 {1}.",item.portion_name_plural)]
          check(@prompts==%w[D F] && @dialogue==expected && gen.power_online? &&
            flags[gen::GRID]==gen::TRANSMITTING && flags[gen::MASKED_VISIT]==true && flags[gen::MASKED_REWARD]==true &&
            Marshal.dump(flags)==restored && Marshal.dump($bag)==with_items && $bag.quantity(item.id)==2,
            "actual local transmission or coupled original side effects missing")
          snapshot=restored; bag=with_items
          trace("KALOS_NATIVE_GRID_LOCAL_TRANSMISSION_CONFIRMED_ONCE")
          trace("KALOS_NATIVE_GRID_COUPLED_ORIGINAL_CALLBACK_TWO_FULL_RESTORES_OBSERVED")
        when "R"
          native_action(scene,row,"KALOS_POWER_GRID_CONTROL","restore_grid")
          check(@prompts==%w[D F] && @dialogue.length==5 &&
            @dialogue.last==_INTL("A rede de energia de Kalos já está em funcionamento.") &&
            gen.power_online? && Marshal.dump(flags)==restored && Marshal.dump($bag)==with_items,
            "online repeat prompted or duplicated authored effect")
          trace("KALOS_NATIVE_GRID_ONLINE_REPEAT_NO_CHANGE")
        end
      end
      check(gen.power_online? && flags[gen::GRID]==gen::TRANSMITTING,"transmission did not survive local physical return")
    ensure
      @mode=nil
      marks.keys.each { |p| File.delete(p) if File.file?(p) && !File.symlink?(p) }
      gen.singleton_class.send(:remove_method,:pbMessage,:pbConfirmMessage)
      scene.send(:disposeSpritesets); $scene=old
    end
    check(visits==[command,gallery] && at==[gallery,16,22] && !gen.ready? && !power.ready? &&
          fly_disabled?(route) && Marshal.dump($bag)==with_items && Marshal.dump(flags)==restored &&
          $player.badges==badges && Marshal.dump(state["achievements"])==achievements,
          "failed native restoration and return or cleanup")
    File.write(File.join(root,"native-proof.txt"),MARKER)
  end

  def self.answer(text)
    expected=@mode=="D" ? [] : ["D"]
    check(%w[D F].include?(@mode) && @prompts==expected &&
      text==_INTL("Restabelecer a transmissão de energia?"),"unexpected original grid confirmation")
    @prompts << @mode
    @mode=="F"
  end

  def self.record(text)
    @dialogue << text
  end

  def self.fly_disabled?(route)
    !defined?(BlueRegionalPolicy) && !defined?(BlueKalosFlyBindings) &&
      !File.exist?(route::POLICY_FILE) && !File.symlink?(route::POLICY_FILE) &&
      !route.policy_enabled? && route.field_result==:unavailable
  end

  def self.gate(row,key,target,dest,tx,ty,facing)
    e=event(row,1)
    check(e.name=="Kalos Portal #{target}" && e.list.map { |c| [c.code,c.indent,c.parameters] }==
      [[111,0,[12,"BlueKalosPowerGenerator.#{key}_open?"]],[201,1,[0,dest,tx,ty,facing,0]],
       [0,1,[]],[411,0,[]],[355,1,["BlueKalosPowerGenerator.#{key}_blocked"]],[0,1,[]],[412,0,[]],[0,0,[]]],
      "wrong authored #{key} port")
    e
  end

  def self.native_action(scene,row,name,handler,seconds=12)
    e=event(row,0)
    check(e.name==name && e.list.map { |c| [c.code,c.parameters] }==
          [[355,["BlueKalosPowerGenerator.#{handler}"]],[0,[]]],"wrong authored Route 13 event")
    $game_map.events.each_value(&:clear_starting); $game_player.turn_generic(row[4])
    check($game_player.check_event_trigger_there([0]) && e.starting,"native Route 13 action did not start")
    due=System.uptime+seconds
    loop do
      frame(scene)
      check(at==row[0,3],"Route 13 interaction moved player")
      break if !e.starting && !$game_system.map_interpreter.running?
      check(System.uptime<due,"Route 13 action stalled")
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
