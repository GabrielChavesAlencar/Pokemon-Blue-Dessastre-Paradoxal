# Native Kalos Day Care on exact stock Windows, isolated from stock global care.
module KalosR07DaycareWindowsProof
  MARKER="KALOS_WINDOWS_R07_DAYCARE_NATIVE_OK:ORIGINAL_DOORS_REAL_DEPOSIT_TWO_STEP_EXP_DECLINE_PAID_SAME_POKEMON_RETURN"
  KEYS=%w[R07_OESTE CRECHE_R07].freeze
  COUNTS={"W"=>30,"T"=>2,"S"=>1,"D"=>1,"L"=>1,"R"=>1}.freeze

  def self.check(ok,msg); raise "Kalos Day Care QA: #{msg}" unless ok; end
  def self.at; [$game_map.map_id,$game_player.x,$game_player.y]; end
  def self.trace(msg); File.open(@trace,"a") { |f| f.puts(msg) }; end

  def self.message(text,params)
    @observed<<[text,params]
    return nil if params.empty?
    first=_INTL("Como a Creche de Kalos pode ajudar?")
    check(params.length==2 && params.last==-1,"unexpected original message")
    if text==first
      check(params.first==@menu,"unexpected original Day Care options")
      return %w[S D].include?(@op) ? 0 : 1
    end
    if @op=="D"
      check(text==_INTL("Qual Pokémon ficará na creche?") &&
        params.first==[@lead.name,@worker.name,_INTL("Voltar")],"unexpected original candidate party")
      return 1
    end
    check(%w[L R].include?(@op) && text==_INTL("Qual Pokémon você quer retirar?") &&
      params.first==[@care.slots.find(&:filled?).choice_text,_INTL("Voltar")],"unexpected original selected native slot")
    0
  end

  def self.confirm(text)
    @confirmations<<text
    check(%w[L R].include?(@op) && @confirmations.length==1 &&
      text==_INTL("Retirar {1} por $ {2}?",@worker.name,100),"unexpected purchase confirmation")
    @op=="R"
  end

  def self.run
    work=File.realpath(ENV.fetch("RUNNER_TEMP"))
    root=File.realpath(ENV.fetch("KALOS_WINDOWS_R07_DAYCARE_RESULT")); game=File.realpath(Dir.pwd)
    check(ENV.fetch("GITHUB_ACTIONS")=="true" && ENV.fetch("RUNNER_ENVIRONMENT")=="github-hosted" &&
      root==File.join(work,"Kalos-Windows-QA-result") && game==File.join(work,"Kalos-Windows-Stock") &&
      !defined?(BlueRegions) && !defined?(BlueRegionalPolicy) && !defined?(BlueKalosRiverServices),
      "requires detached stock Windows")
    @trace=File.join(root,"stages.txt"); trace("STOCK_WINDOWS_BOOT_GAME_SETUP_COMPLETE")
    ids_rows=File.readlines("Data/r07-daycare-windows-ids.txt",chomp:true).map do |line|
      key,id,*extra=line.split(",")
      check(KEYS.include?(key) && id.match?(/\A[1-9][0-9]{0,2}\z/) && extra.empty?,"bad fixture alias")
      [key,Integer(id,10)]
    end
    ids=ids_rows.to_h
    check(ids_rows.length==2 && ids.keys==KEYS && ids.values.uniq.length==2,"wrong original Day Care map scope")
    west,care_id=ids.values_at(*KEYS)
    rows=File.readlines("Data/r07-daycare-windows-steps.txt",chomp:true).map do |line|
      op,*row=line.split(",")
      check(COUNTS.key?(op) && row.length=={"W"=>4,"T"=>9,"S"=>5,"D"=>5,"L"=>5,"R"=>5}.fetch(op),"bad itinerary")
      ints=row.map { |v| Integer(v,10) }
      check(ids.value?(ints.first) && (op!="T" || ids.value?(ints[5])),"out-of-scope map")
      [op,ints]
    end
    enter=[west,29,9,4,8,care_id,8,11,8]; leave=[care_id,8,11,1,2,west,29,9,2]
    counter=[care_id,8,5,1200,8]
    check(rows.reject { |op,_| op=="W" }==[["T",enter],["S",counter],["D",counter],["L",counter],["R",counter],["T",leave]] &&
      COUNTS.all? { |op,n| rows.count { |k,_| k==op }==n },"wrong exact Day Care itinerary")
    %w[RegionsData.rb Regions.rb KalosOpeningStory.rb KalosPostViola.rb KalosCamphrier.rb KalosRouteSeven.rb KalosRiverServices.rb].each { |f| load File.join(game,"Data",f) }
    Game.start_new
    check($PokemonGlobal.blue_regions.nil? && !File.exist?("Data/blue-kanto-install.json") &&
      !defined?(BlueKalosBallFactory) && !defined?(BlueKalosMountainDex) && !defined?(BlueKalosLaverreTrail),
      "wrong starting profile")
    $game_system.encounter_disabled=true
    state=$PokemonGlobal.blue_regions=BlueRegions.new_state("KALOS")
    flags=BlueKalosOpening.flags; river=BlueKalosRiverServices; bridge=BlueKalosRouteSeven
    check(flags && flags.empty? && river.flags.nil? && river.care.nil? && !bridge.bridge_open? && !bridge.ready?,
      "stock cold bridge/field preflight wrong")
    check(BlueRegions.award(state,"KALOS","BUG") && BlueKalosPostViola.r04_open?,"prior Viola receipt rejected")
    flags.merge!("sycamore_won"=>true,"sycamore_partner"=>"BULBASAUR")
    check(BlueKalosCamphrier.r05_open? && !bridge.bridge_open? && river.flags.nil?,"wrong tested Sycamore prerequisite")
    flags["r07_snorlax_result"]="defeated" # Proven prior disposable 46634125142, not replayed.
    check(bridge.bridge_open? && river.flags.equal?(flags) && !bridge.ready? && river.native_day_care? && river.care.nil?,
      "prior bridge receipt or real stock Day Care APIs unavailable")
    trace("KALOS_NATIVE_R07_DAYCARE_PRIOR_BRIDGE_RECEIPT_RESTORED_NOT_REPLAYED")
    global=$PokemonGlobal.day_care
    check(global.is_a?(DayCare) && global.count==0 && global.slots.size==2 && !global.egg_generated,
      "native unrelated nursery is not fresh")
    global_slots=global.slots.map(&:object_id)
    @lead=Pokemon.new(:CHESPIN,15); @worker=Pokemon.new(:FLETCHLING,12)
    $player.party.replace([@lead]); worker_exp=@worker.exp
    check(!@lead.fainted? && !@worker.fainted? && @worker.exp+2<@worker.growth_rate.minimum_exp_for_level(13),
      "stock controlled training choice invalid")
    @menu=[_INTL("Depositar"),_INTL("Retirar"),_INTL("Compatibilidade"),_INTL("Receber ovo"),
           _INTL("Consultar vagas e custos"),_INTL("Voltar")]
    check(river.method(:pbMessage).owner==Object && river.method(:pbConfirmMessage).owner==Object,
      "original menu methods binding changed")
    river.define_singleton_method(:pbMessage) { |text,*p| KalosR07DaycareWindowsProof.message(text,p) }
    river.define_singleton_method(:pbConfirmMessage) { |text| KalosR07DaycareWindowsProof.confirm(text) }
    bag=Marshal.dump($bag); ach=Marshal.dump(state["achievements"]); badges=$player.badges.dup; lead=Marshal.dump(@lead)
    known=Marshal.load(Marshal.dump(flags)); money=$player.money; income=$stats.battle_money_gained
    seen=[]; phase=0; walked=0
    $map_factory.setup(west); $game_player.moveto(35,11)
    scene,old=Scene_Map.new,$scene
    begin
      $scene=scene; scene.send(:createSpritesets)
      rows.each do |op,row|
        @op=op
        checks={
          map: at==row[0,3] && $scene.equal?(scene), bridge: bridge.bridge_open? && !bridge.ready?,
          story: river.flags.equal?(flags) && flags.reject { |k,_| k==river::CARE }.eql?(known),
          local: river.care.equal?(@care), foreign: global.equal?($PokemonGlobal.day_care) && global.count==0 &&
            !global.egg_generated && global.slots.map(&:object_id)==global_slots,
          other: $PokemonGlobal.partner.nil? && $game_temp.battle_rules.empty? && Marshal.dump($bag)==bag &&
            Marshal.dump(state["achievements"])==ach && $player.badges==badges && Marshal.dump(@lead)==lead,
          money: $player.money==money-(phase==4 ? 100 : 0) && $stats.battle_money_gained==income,
          party: $player.party.map(&:object_id)==([1,4].include?(phase) ? [@lead.object_id,@worker.object_id] : [@lead.object_id])
        }
        failed=checks.reject { |_,x| x }.keys
        check(failed.empty?,"phase=#{phase} op=#{op} bad=#{failed.inspect} actual=#{at.inspect} expected=#{row[0,3].inspect}")
        case op
        when "W"
          walk(scene,*row)
          if phase==2
            walked+=1
            trace("KALOS_NATIVE_R07_DAYCARE_WALK steps=#{walked} exp=#{@worker.exp-worker_exp} local=#{@care.step_counter}")
            check(@care.step_counter==walked && @worker.exp==worker_exp+walked && @worker.level==12,
              "ordinary native step did not train only the registered Pokemon")
          end
        when "T"
          target=(row==enter ? KEYS.last : KEYS.first)
          verify_direct(row,target,*row[5,4]); transfer(scene,row); seen<<$game_map.map_id
        when "S","D","L","R"
          check(seen==[care_id] && $game_map.events.keys.sort==[1,1200],
            "wrong original Day Care counter map or event set")
          @observed=[]; @confirmations=[]
          native_action(scene,row,"KALOS_R07_DAYCARE_COUNTER","counter")
          case op
          when "S"
            @care=river.care
            check(phase==0 && @care.is_a?(DayCare) && !@care.equal?(global) &&
              @care.slots.size==2 && @care.count==0 && @care.gain_exp && !@care.share_egg_moves &&
              @observed.map(&:first)==[_INTL("Como a Creche de Kalos pode ajudar?"),
                _INTL("Deixe pelo menos um Pokémon capaz de batalhar na equipe.")] &&
              @confirmations.empty? && $player.party==[@lead],"original last-Pokemon safety or new separate stock nursery failed")
            $player.party.push(@worker)
            phase=1
          when "D"
            slot=@care.slots.first
            check(phase==1 && @observed.length==2 && @confirmations.empty? && @care.count==1 &&
              slot.pokemon.equal?(@worker) && @care.step_counter==0 && !@care.egg_generated &&
              $player.party==[@lead] && @worker.exp==worker_exp && slot.cost==100 && $player.money==money,
              "original native deposit did not store the selected same Fletchling")
            phase=2
          when "L"
            check(phase==2 && walked==2 && @observed.length==2 && @confirmations.length==1 &&
              @care.count==1 && @care.slots.first.pokemon.equal?(@worker) && $player.money==money &&
              $player.party==[@lead] && @worker.exp==worker_exp+2,"declining stock cost altered payment, party or training")
            phase=3
          when "R"
            check(phase==3 && @observed.length==2 && @confirmations.length==1 && @care.count==0 &&
              @care.step_counter==0 && !@care.egg_generated && $player.money==money-100 &&
              $player.party.last.equal?(@worker) && @worker.exp==worker_exp+2,
              "original charged withdrawal failed to return the same trained Fletchling")
            phase=4
          end
          trace("KALOS_NATIVE_R07_DAYCARE_COUNTER op=#{op} state=#{phase} count=#{@care.count}")
        end
      end
    ensure
      %i[pbMessage pbConfirmMessage].each { |m| river.singleton_class.send(:remove_method,m) }
      scene.send(:disposeSpritesets); $scene=old
    end
    check(phase==4 && walked==2 && seen==[care_id,west] && at==[west,35,11] &&
      $player.party.map(&:object_id)==[@lead.object_id,@worker.object_id] && $player.money==money-100 && @care.count==0 &&
      global.equal?($PokemonGlobal.day_care) && global.count==0 && !flags.key?(river::PLOTS),
      "native return or nursery isolation settlement incomplete")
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
          [[355,["BlueKalosRiverServices.#{handler}"]],[0,[]]],"wrong authored Day Care counter")
    $game_map.events.each_value(&:clear_starting); $game_player.turn_generic(row[4])
    check($game_player.check_event_trigger_there([0]) && e.starting,"native Day Care counter did not start")
    due=System.uptime+12
    loop do
      frame(scene)
      check(at==row[0,3],"Day Care counter moved the player")
      break if !e.starting && !$game_system.map_interpreter.running?
      check(System.uptime<due,"Day Care counter stalled")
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
