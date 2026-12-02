# Native Kalos Route 7 Berry Fields: physical entry, supplies and first plant.
module KalosR07BerriesWindowsProof
  MARKER="KALOS_WINDOWS_R07_BERRIES_NATIVE_OK:ORIGINAL_FIELD_ROUNDTRIP_TEN_STARTER_BERRIES_ONCE_NATIVE_ORAN_PLANT"
  KEYS=%w[R07_OESTE CAMPOS_BERRIES].freeze
  COUNTS={"W"=>110,"T"=>2,"G"=>1,"R"=>1,"C"=>1,"P"=>1}.freeze

  def self.check(ok,msg); raise "Kalos berry fields QA: #{msg}" unless ok; end
  def self.at; [$game_map.map_id,$game_player.x,$game_player.y]; end
  def self.trace(msg); File.open(@trace,"a") { |f| f.puts(msg) }; end

  def self.dialogue(text, params)
    @messages<<[text,params]
    return nil if params.empty?
    check(["C","P"].include?(@op) && params.length==2 && params.last==-1 && params.first==@options,
      "unexpected native plot menu")
    @op=="C" ? 2 : 0
  end

  def self.bag_matches?(baseline,oran,pecha)
    return false unless $bag.quantity(:ORANBERRY)==oran && $bag.quantity(:PECHABERRY)==pecha
    clone=Marshal.load(Marshal.dump($bag))
    %i[ORANBERRY PECHABERRY].zip([oran,pecha]).all? { |id,n| n==0 || clone.remove(id,n) } &&
      Marshal.dump(clone)==baseline
  end

  def self.run
    work=File.realpath(ENV.fetch("RUNNER_TEMP"))
    root=File.realpath(ENV.fetch("KALOS_WINDOWS_R07_BERRIES_RESULT")); game=File.realpath(Dir.pwd)
    check(ENV.fetch("GITHUB_ACTIONS")=="true" && ENV.fetch("RUNNER_ENVIRONMENT")=="github-hosted" &&
      root==File.join(work,"Kalos-Windows-QA-result") && game==File.join(work,"Kalos-Windows-Stock") &&
      !defined?(BlueRegions) && !defined?(BlueRegionalPolicy) && !defined?(BlueKalosRiverServices),
      "requires detached stock Windows")
    @trace=File.join(root,"stages.txt"); trace("STOCK_WINDOWS_BOOT_GAME_SETUP_COMPLETE")
    source=File.readlines("Data/r07-berries-windows-ids.txt",chomp:true).map do |line|
      key,id,*extra=line.split(",")
      check(KEYS.include?(key) && id.match?(/\A[1-9][0-9]{0,2}\z/) && extra.empty?,"bad fixture alias")
      [key,Integer(id,10)]
    end
    ids=source.to_h
    check(source.length==2 && ids.keys==KEYS && ids.values.uniq.length==2,"wrong original map scope")
    west,field=ids.values_at(*KEYS)
    rows=File.readlines("Data/r07-berries-windows-steps.txt",chomp:true).map do |line|
      op,*row=line.split(",")
      check(COUNTS.key?(op) && row.length=={"W"=>4,"T"=>9,"G"=>5,"R"=>5,"C"=>5,"P"=>5}.fetch(op),"bad itinerary")
      ints=row.map { |x| Integer(x,10) }
      check(ids.value?(ints.first) && (op!="T" || ids.value?(ints[5])),"out-of-scope map")
      [op,ints]
    end
    entry=[west,12,21,5,2,field,11,21,8]; exit_port=[field,11,21,1,2,west,12,21,8]
    host=[field,10,19,1200,8]; plot=[field,4,6,1201,8]
    check(rows.reject { |op,_| op=="W" }==[["T",entry],["G",host],["R",host],
      ["C",plot],["P",plot],["T",exit_port]] && COUNTS.all? { |op,n| rows.count { |k,_| k==op }==n },
      "wrong original berry field itinerary")
    %w[RegionsData.rb Regions.rb KalosOpeningStory.rb KalosPostViola.rb KalosCamphrier.rb KalosRouteSeven.rb KalosRiverServices.rb].each { |f| load File.join(game,"Data",f) }
    Game.start_new
    check($PokemonGlobal.blue_regions.nil? && !File.exist?("Data/blue-kanto-install.json") &&
      !defined?(BlueKalosBallFactory) && !defined?(BlueKalosMountainDex) && !defined?(BlueKalosLaverreTrail),
      "wrong starting profile")
    $game_system.encounter_disabled=true
    state=$PokemonGlobal.blue_regions=BlueRegions.new_state("KALOS")
    flags=BlueKalosOpening.flags
    river=BlueKalosRiverServices
    bridge=BlueKalosRouteSeven
    check(flags && flags.empty? && river.flags.nil? && !bridge.bridge_open? && !bridge.ready?,
      "stock cold bridge/field preflight wrong")
    check(BlueRegions.award(state,"KALOS","BUG") && BlueKalosPostViola.r04_open?,"prior Viola receipt rejected")
    flags.merge!("sycamore_won"=>true,"sycamore_partner"=>"BULBASAUR")
    check(BlueKalosCamphrier.r05_open? && !bridge.bridge_open? && river.flags.nil?,"wrong tested Sycamore prerequisite")
    flags["r07_snorlax_result"]="defeated" # Proven prior disposable 46634125142, not replayed.
    check(bridge.bridge_open? && river.flags.equal?(flags) && !bridge.ready?,"prior bridge receipt rejected")
    trace("KALOS_NATIVE_R07_BERRIES_PRIOR_BRIDGE_RECEIPT_RESTORED_NOT_REPLAYED")
    $player.party.replace([Pokemon.new(:CHESPIN,15)])
    party=Marshal.dump($player.party); ach=Marshal.dump(state["achievements"]); badges=$player.badges.dup
    money=$player.money; money_stat=$stats.battle_money_gained; bag=Marshal.dump($bag)
    check(river::BERRIES==%i[ORANBERRY PECHABERRY] && river::SLOT_COUNT==36 &&
      $bag.method(:add_all).owner==PokemonBag && bag_matches?(bag,0,0) &&
      river::BERRIES.all? { |id| item=GameData::Item.try_get(id); item && item.is_berry? && $bag.can_add?(id,5) },
      "native Berry stock registry/bag unavailable")
    item_names=river::BERRIES.map { |id| GameData::Item.get(id).name }
    @options=item_names+[_INTL("Voltar")]
    check(river.method(:pbMessage).owner==Object && river.method(:pbGetTimeNow).owner==Object,
      "authored field UI or native clock binding changed")
    river.define_singleton_method(:pbMessage) { |text,*params| KalosR07BerriesWindowsProof.dialogue(text,params) }
    @messages=[]
    key1="r07_seed_gift_ORANBERRY"; key2="r07_seed_gift_PECHABERRY"
    # Persisted story is a typed hash, not a byte format. Ruby number.to_s keys
    # can be ASCII-compatible with literal UTF-8 yet marshal to different bytes.
    baseline=Marshal.load(Marshal.dump(flags))
    quantities=[0,0]; visits=[]; planted=false
    $map_factory.setup(west); $game_player.moveto(35,11)
    scene,old=Scene_Map.new,$scene
    begin
      $scene=scene; scene.send(:createSpritesets)
      rows.each do |op,row|
        @op=op
        guards={
          map: at==row[0,3],
          same_record: river.flags.equal?(flags),
          story_contents: flags.eql?(baseline),
          bridge: bridge.bridge_open? && !bridge.ready?,
          scene: $scene.equal?(scene),
          badges: Marshal.dump(state["achievements"])==ach && $player.badges==badges,
          party: Marshal.dump($player.party)==party,
          seeds: bag_matches?(bag,*quantities),
          economy: $player.money==money && $stats.battle_money_gained==money_stat,
          battle: $PokemonGlobal.partner.nil? && $game_temp.battle_rules.empty?,
          no_daycare: !flags.key?(river::CARE)
        }
        failed=guards.reject { |_,ok| ok }.keys
        check(failed.empty?,"op=#{op} failed=#{failed.inspect} expected=#{row[0,3].inspect} actual=#{at.inspect}")
        case op
        when "W"; walk(scene,*row)
        when "T"
          target=(row==entry ? KEYS.last : KEYS.first)
          verify_direct(row,target,*row[5,4])
          transfer(scene,row); visits<<$game_map.map_id
        when "G","R"
          check($game_map.events.keys.sort==[1,*1200.upto(1236)] && visits==[field],
            "wrong original physical berry field or number of plots")
          @messages.clear
          native_action(scene,row,"KALOS_R07_BERRY_CARETAKER","caretaker")
          if op=="G"
            baseline=baseline.merge(key1=>true,key2=>true)
            quantities=[5,5]
            check(@messages.length==3 && @messages[1,2].map(&:first)==item_names.map { |n| _INTL("Você recebeu cinco {1}.",n) },
              "stock seed gift does not match both original receipts")
          else
            check(@messages.length==1 && @messages.none? { |msg,_| item_names.any? { |n| msg==_INTL("Você recebeu cinco {1}.",n) } },
              "repeat duplicated native seed gift")
          end
          check(flags.eql?(baseline) && bag_matches?(bag,*quantities),
            "actual original seed gift quantity or receipt wrong")
        when "C","P"
          @messages.clear
          lower=river.send(:pbGetTimeNow).to_i
          native_action(scene,row,"KALOS_R07_PLOT_01","plot(1)")
          upper=river.send(:pbGetTimeNow).to_i
          soil=flags.fetch(river::PLOTS)["1"]
          check(@messages.first==[_INTL("O que plantar?"),[@options,-1]],"wrong original two-seed choice")
          if op=="C"
            baseline=baseline.merge(river::PLOTS=>{})
            check(!soil && @messages.length==1 && flags[river::PLOTS].empty?,"cancellation planted a seed")
          else
            check(soil.is_a?(Hash) && soil.keys.sort==%w[last_watered planted_at seed waterings] &&
              soil["seed"]=="ORANBERRY" && soil["planted_at"].is_a?(Integer) && soil["planted_at"].between?(lower,upper) &&
              soil["waterings"]==0 && soil["last_watered"].nil? && @messages.last.first==_INTL("A semente foi plantada."),
              "original plot did not record native one-unit Oran plant")
            witness={"seed"=>"ORANBERRY","planted_at"=>soil.fetch("planted_at"),"waterings"=>0,"last_watered"=>nil}
            baseline=baseline.merge(river::PLOTS=>{"1"=>witness})
            quantities=[4,5]; planted=true
          end
          check(flags.eql?(baseline) && bag_matches?(bag,*quantities),"native plot changed an unrelated flag/item")
        end
      end
    ensure
      river.singleton_class.send(:remove_method,:pbMessage)
      scene.send(:disposeSpritesets); $scene=old
    end
    check(planted && visits==[field,west] && at==[west,35,11] && bag_matches?(bag,4,5) &&
      flags.eql?(baseline) && !bridge.ready? && !flags.key?(river::CARE),"native return or planting witness incomplete")
    File.write(File.join(root,"native-proof.txt"),MARKER)
  end

  def self.verify_direct(row,target,dest,tx,ty,facing)
    e=event(row,1)
    check(e.name=="Kalos Portal #{target}" && e.list.map { |c| [c.code,c.indent,c.parameters] }==
          [[201,0,[0,dest,tx,ty,facing,0]],[0,0,[]]],"authored pure walking port changed or requires an optional event")
  end

  def self.native_action(scene,row,name,handler)
    e=event(row,0)
    check(e.name==name && e.list.map { |c| [c.code,c.parameters] }==
          [[355,["BlueKalosRiverServices.#{handler}"]],[0,[]]],"wrong authored berry field event")
    $game_map.events.each_value(&:clear_starting); $game_player.turn_generic(row[4])
    check($game_player.check_event_trigger_there([0]) && e.starting,"native berry field event did not start")
    due=System.uptime+12
    loop do
      frame(scene)
      check(at==row[0,3],"berry field event moved the player")
      break if !e.starting && !$game_system.map_interpreter.running?
      check(System.uptime<due,"berry field event stalled")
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
