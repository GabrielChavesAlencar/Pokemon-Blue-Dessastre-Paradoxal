# Authored gallery trainers two and three, command still closed.
module KalosPowerGalleryEastWindowsProof
  MARKER="KALOS_WINDOWS_POWER_GALLERY_EAST_NATIVE_OK:TRAINERS_2_3_FOUR_KOS_COMMAND_CLOSED_RETURN"
  COUNTS={"W"=>86,"T"=>2,"F"=>1,"R"=>1,"G"=>1,"S"=>1}.freeze
  KEYS=%w[USINA_CORREDOR USINA_GERADOR].freeze
  def self.check(ok,msg); raise "Kalos Power Gallery East QA: #{msg}" unless ok; end
  def self.at; [$game_map.map_id,$game_player.x,$game_player.y]; end
  def self.trace(s); File.open(@trace,"a") { |f| f.puts(s) }; end
  EXPECTED_KEYS={ "F"=>:two,"G"=>:three }.freeze
  ATTACKS={SCRAGGY: :DAZZLINGGLEAM,GOLBAT: :PSYSTRIKE,MIGHTYENA: :DAZZLINGGLEAM}.freeze
  LOADED=[]; OUTCOMES=[]

  def self.mode; @mode; end
  def self.expected; @expected; end
  def self.completed; @completed; end
  def self.battle_action?; EXPECTED_KEYS.key?(@mode); end
  def self.identity; @identity; end
  def self.party_rows(foes)
    foes.map { |p| [p.species,p.level,p.form,p.gender] }
  end

  # Native PBDebug.logonerr catches StandardError inside battle turns and
  # opens a blocking exception dialog. QA must report that fault, not turn a
  # crash into a victory or keep an unattended modal up until runner timeout.
  class NativeBattleFault < Exception; end

  module FaultWitness
    def logonerr(&body)
      return super unless KalosPowerGalleryEastWindowsProof.battle_action?
      super do
        begin
          body.call
        rescue StandardError => error
          KalosPowerGalleryEastWindowsProof.trace("COUMARINE_ENGINE_ERROR #{error.class} #{error.message.to_s.dump}")
          raise NativeBattleFault, "native Power gallery battle error", cause: error
        end
      end
    end
  end

  module LoaderWitness
    def generate_foes(*args)
      stage=KalosPowerGalleryEastWindowsProof.mode
      return super unless stage
      KalosPowerGalleryEastWindowsProof.check(KalosPowerGalleryEastWindowsProof.battle_action? && LOADED.length==KalosPowerGalleryEastWindowsProof.completed,"unexpected or repeated Power gallery fight")
      teams,_items,party,_starts=result=super
      identity=teams.map { |tr| [tr.trainer_type,tr.name,tr.version] }
      raw=KalosPowerGalleryEastWindowsProof.party_rows(party.compact)
      LOADED<<[identity,raw]
      KalosPowerGalleryEastWindowsProof.trace("POWER_GALLERY_EAST_NATIVE_LOAD #{LOADED.last.inspect}")
      KalosPowerGalleryEastWindowsProof.check(identity==[KalosPowerGalleryEastWindowsProof.identity] && raw==KalosPowerGalleryEastWindowsProof.expected,
        "native loader did not select exact authored rival party")
      result
    end
  end

  module SceneWitness
    def create_battle_scene
      scene=super
      stage=KalosPowerGalleryEastWindowsProof.mode
      return scene unless stage
      KalosPowerGalleryEastWindowsProof.check(KalosPowerGalleryEastWindowsProof.battle_action? && scene.is_a?(Battle::Scene) &&
        %i[pbUpdateSubstituteSprite pbAnimateSubstitute pbForceEndSpeech].all? { |m| scene.respond_to?(m,true) },
        "actual stock battle scene missing")
      scene.extend(NativeInputs)
    end
  end

  module NativeInputs
    def pbStartBattle(battle)
      super
      @foes=battle.pbParty(1).compact
      @actions=0
      KalosPowerGalleryEastWindowsProof.trace("POWER_GALLERY_LIVE #{@foes.map { |p| [p.species,p.level,p.hp] }.inspect}")
      KalosPowerGalleryEastWindowsProof.check(battle.decision==0 && battle.singleBattle? &&
        KalosPowerGalleryEastWindowsProof.party_rows(@foes)==KalosPowerGalleryEastWindowsProof.expected && @foes.length==2 &&
        @foes.all? { |p| p.hp>0 && !p.mega? } && !battle.pbHasMegaRing?(0) && !battle.pbHasMegaRing?(1) &&
        $PokemonGlobal.partner.nil?,"wrong living native rival roster or early Mega battle")
    end
    def pbCommandMenu(idx,*)
      KalosPowerGalleryEastWindowsProof.check(@battle.pbOwnedByPlayer?(idx),"automated command affects opponent")
      KalosPowerGalleryEastWindowsProof.trace("COUMARINE_NATIVE_COMMAND idx=#{idx}")
      0
    end
    def pbSendOutBattlers(send_outs,*args)
      KalosPowerGalleryEastWindowsProof.trace("COUMARINE_SEND_OUT_START #{send_outs.map { |i,mon| [i,mon.species] }.inspect}")
      answer=super
      KalosPowerGalleryEastWindowsProof.trace("COUMARINE_SEND_OUT_DONE")
      answer
    end
    def pbDisplayMessage(text,*args,&block)
      KalosPowerGalleryEastWindowsProof.trace("COUMARINE_MESSAGE_START #{text.to_s.dump}")
      answer=super
      KalosPowerGalleryEastWindowsProof.trace("COUMARINE_MESSAGE_DONE")
      answer
    end
    def pbDisplayPausedMessage(text,&block); pbDisplayMessage(text,false,&block); end
    def pbDisplayConfirmMessage(*); false; end
    def pbShowCommands(*); raise "Unmodeled native Power gallery battle UI"; end
    def pbFightMenu(idx,*)
      live=@battle.allOtherSideBattlers(idx)
      KalosPowerGalleryEastWindowsProof.check(@battle.pbOwnedByPlayer?(idx) && live.length==1 &&
        live.first.hp>0,"native fight command must target the single active living rival battler")
      foe=live.first
      attack=ATTACKS.fetch(foe.species)
      types=foe.pbTypes(true)
      move_type=GameData::Move.get(attack).type
      modifier=Effectiveness.calculate(move_type,*types)
      KalosPowerGalleryEastWindowsProof.check(modifier>0,
        "QA input #{attack}/#{move_type} is type-immune against active #{foe.species}/#{types.inspect}")
      pick=@battle.battlers[idx].moves.index { |m| m && m.id==attack }
      @actions+=1
      KalosPowerGalleryEastWindowsProof.trace("COUMARINE_NATIVE_MOVE idx=#{idx} target=#{foe.species} types=#{types.inspect} hp=#{foe.hp} attack=#{attack} type=#{move_type} mult=#{modifier} slot=#{pick.inspect}")
      KalosPowerGalleryEastWindowsProof.check(pick && @actions<=16,"invalid or repeated native Power gallery command")
      chosen=yield(pick)
      KalosPowerGalleryEastWindowsProof.check(chosen,"native Tower scene rejected #{attack} for #{foe.species}")
      KalosPowerGalleryEastWindowsProof.trace("COUMARINE_NATIVE_MOVE_REGISTERED")
      chosen
    end
    def pbEndBattle(result)
      OUTCOMES<<[result,@battle.decision,@actions,@foes.map(&:hp),
                 !@battle.pbHasMegaRing?(0) && !@battle.pbHasMegaRing?(1) && @foes.none?(&:mega?)]
      KalosPowerGalleryEastWindowsProof.trace("POWER_GALLERY_EAST_NATIVE_END #{OUTCOMES.last.inspect}")
      super
    end
  end

  def self.run
    work=File.realpath(ENV.fetch("RUNNER_TEMP"))
    root=File.realpath(ENV.fetch("KALOS_WINDOWS_POWER_GALLERY_EAST_RESULT")); game=File.realpath(Dir.pwd)
    check(ENV.fetch("GITHUB_ACTIONS")=="true" && ENV.fetch("RUNNER_ENVIRONMENT")=="github-hosted" &&
      root==File.join(work,"Kalos-Windows-QA-result") && game==File.join(work,"Kalos-Windows-Stock") &&
      !defined?(BlueKalosCoumarineRail) && !defined?(BlueRegionTravel) && !defined?(BlueRegionalPolicy) &&
      !defined?(BlueRegions),"requires detached stock Windows")
    @trace=File.join(root,"stages.txt"); trace("STOCK_WINDOWS_BOOT_GAME_SETUP_COMPLETE")
    id_rows=File.readlines("Data/power-gallery-east-windows-ids.txt",chomp:true).map do |line|
      key,id,*extra=line.split(",")
      check(KEYS.include?(key) && id.match?(/\A[1-9][0-9]{0,2}\z/) && extra.empty?,"bad fixture alias")
      [key,Integer(id,10)]
    end
    ids=id_rows.to_h
    check(id_rows.length==2 && ids.keys.sort==KEYS.sort && ids.values.uniq.length==2,"expected exact two native gallery maps")
    hall,gallery=ids.values_at(*KEYS)
    rows=File.readlines("Data/power-gallery-east-windows-steps.txt",chomp:true).map do |line|
      op,*row=line.split(",")
      check(COUNTS.key?(op) && row.length=={"W"=>4,"T"=>9,"F"=>5,"R"=>5,"G"=>5,"S"=>5}.fetch(op),"malformed native itinerary")
      ints=row.map { |s| Integer(s,10) }
      check(ids.value?(ints[0]) && (op!="T" || ids.value?(ints[5])),"out-of-scope map")
      [op,ints]
    end
    two=[gallery,20,20,2702,8]; three=[gallery,25,16,2703,8]
    check(rows.reject { |op,_| op=="W" }==[["T",[hall,21,4,2,8,gallery,16,22,8]],
      ["F",two],["R",two],["G",three],["S",three],["T",[gallery,16,22,1,2,hall,21,4,2]]] &&
      COUNTS.all? { |op,n| rows.count { |k,_| k==op }==n },"wrong authored gallery east itinerary")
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
    gym=BlueKalosCoumarineGym; route=BlueKalosRoute13Fly
    power=BlueKalosPowerPlant; gen=BlueKalosPowerGenerator
    check(BlueRegions.award(state,"KALOS","RUMBLE") && BlueRegions.award(state,"KALOS","PLANT"),"previous badges rejected")
    flags.merge!("coumarine_rival_won"=>true,"coumarine_trellis_west"=>true,"coumarine_trellis_east"=>true,
      "coumarine_ramos_won"=>true,"r13_north_burn_heal"=>true,
      power::TRAINERS[:bridge][2]=>true,power::PASS=>true,power::TRAINERS[:entrance][2]=>true,
      power::TRAINERS[:corridor][2]=>true,gen::TRAINERS[:one][3]=>true)
    check(power.flags.equal?(flags) && gen.flags.equal?(flags) && route.route_open? &&
      !gen.ready? && !power.ready? && gen::WING.select { |key| gen.won?(flags,key) }==[:one],
      "prior gallery win receipt is wrong")
    trace("KALOS_NATIVE_GALLERY_ONE_PRIOR_WIN_RESTORED_NOT_REPLAYED")
    %w[trainer_types trainers].each do |kind|
      paths=Dir.glob("PBS/#{kind}{,_*}.txt").select { |p| File.file?(p) && !File.symlink?(p) }.sort
      check(paths.include?("PBS/#{kind}.txt") && paths.include?("PBS/#{kind}_kalos_power_generator.txt"),"authored lobby PBS missing")
      Compiler.send("compile_#{kind}",*paths)
    end
    battles={
      "F"=>[[:BLUE_KALOS_POWER_GEN_M,"Recruta",2],[[:SCRAGGY,32,0,0],[:GOLBAT,32,0,0]],"KALOS_POWER_GENERATOR_2","battle(:two)"],
      "G"=>[[:BLUE_KALOS_POWER_GEN_M,"Recruta",3],[[:GOLBAT,32,0,0],[:MIGHTYENA,32,0,0]],"KALOS_POWER_GENERATOR_3","battle(:three)"]
    }
    battles.each_value do |id,expected|
      compiled=GameData::Trainer.get(*id).pokemon.map { |mon| [mon[:species],mon[:level],mon[:form] || 0,mon[:gender]] }
      check(compiled==expected,"wrong authored gallery roster #{[id,compiled].inspect}")
    end
    check(GameData::Trainer.try_get(:BLUE_KALOS_POWER_GEN_M,"Recruta",1).nil? &&
      GameData::Trainer.try_get(:BLUE_KALOS_POWER_GEN_F,"Recruta",4).nil?,"out-of-scope gallery trainer loaded")
    lead=Pokemon.new(:MEWTWO,100)
    ATTACKS.values.uniq.each do |move|
      check(lead.compatible_with_move?(move),"stock lead not natively compatible with #{move}")
      lead.learn_move(move)
      check(lead.hasMove?(move),"stock lead failed to learn #{move}")
    end
    $player.party.replace([lead])
    check($player.able_pokemon_count==1 && $game_switches[97]!=true &&
      !BattleCreationHelperMethods.skip_battle?,"native gallery combat not eligible")
    progress=[:one]
    snapshots={1=>Marshal.dump(flags)}
    after_two=flags.merge(gen::TRAINERS[:two][3]=>true)
    snapshots[2]=Marshal.dump(after_two)
    snapshots[3]=Marshal.dump(after_two.merge(gen::TRAINERS[:three][3]=>true))
    bag=Marshal.dump($bag); badges=$player.badges.dup; achievements=Marshal.dump(state["achievements"])
    @completed=0; @dialogue=[]
    check(gen.method(:pbMessage).owner==Object,"stock dialogue receiver unavailable")
    gen.define_singleton_method(:pbMessage) { |text,*| KalosPowerGalleryEastWindowsProof.record(text) }
    PBDebug.singleton_class.prepend(FaultWitness)
    TrainerBattle.singleton_class.prepend(LoaderWitness)
    BattleCreationHelperMethods.singleton_class.prepend(SceneWitness)
    marks={power::READY_FILE=>power::READY_VALUE,gen::READY_FILE=>gen::READY_VALUE}
    check(marks.keys.none? { |p| File.exist?(p) || File.symlink?(p) },"local markers already exist")
    $map_factory.setup(hall); $game_player.moveto(6,17)
    scene,old=Scene_Map.new,$scene
    visits=[]
    begin
      $scene=scene; scene.send(:createSpritesets)
      marks.each { |p,val| File.open(p,"wx") { |f| f.write(val) } }
      check(power.hall_open? && gen.generator_open? && !gen.command_open?,"previous corridor proof did not keep command closed")
      rows.each do |op,row|
        @mode=op
        check(at==row[0,3] && state.equal?($PokemonGlobal.blue_regions) && Marshal.dump(flags)==snapshots.fetch(progress.length) &&
          power.ready? && gen.ready? && power.hall_open? && gen.generator_open? &&
          !gen.command_open? && !gen.combat_complete? && !gen.power_online? && !flags.key?(gen::GRID) &&
          fly_disabled?(route) && !route.ready? && !surf.ready? && !surf.route_open? &&
          $player.badges==badges && Marshal.dump(state["achievements"])==achievements &&
          Marshal.dump($bag)==bag && $player.party==[lead] && $PokemonGlobal.partner.nil? &&
          $game_temp.battle_rules.empty?,"unexpected location, battle or progression")
        case op
        when "W"; walk(scene,*row)
        when "T"
          gate(row,"generator","USINA_GERADOR",gallery,16,22,8) if row[5]==gallery
          transfer(scene,row); visits<<$game_map.map_id
          trace(row[5]==gallery ? "KALOS_NATIVE_GALLERY_EAST_REAL_ENTRY" : "KALOS_NATIVE_GALLERY_EAST_RETURN_CORRIDOR")
        when "F","G"
          key=EXPECTED_KEYS.fetch(op)
          @identity,@expected,eventname,callback=battles.fetch(op)
          check(OUTCOMES.length==@completed && LOADED.length==@completed && !gen.won?(flags,key),
            "authored gallery opponent pre-won or extra native battle")
          native_action(scene,row,eventname,callback,135)
          result=OUTCOMES.last
          check(LOADED.length==@completed+1 && OUTCOMES.length==@completed+1 &&
            result[0,2]==[1,1] && result[2]>=2 && result[3..]==[[0,0],true] && gen.won?(flags,key) &&
            !gen.command_open? && !gen.power_online? && @dialogue.empty?,
            "authored early gallery foe lacked exact genuine two-KO victory")
          @completed+=1; progress<<key
          check(gen::WING.select { |k| gen.won?(flags,k) }==progress &&
            Marshal.dump(flags)==snapshots[progress.length],"wrong exact gallery progression")
          trace(op=="F" ? "KALOS_NATIVE_GALLERY_TWO_TWO_KOS_2_OF_6" : "KALOS_NATIVE_GALLERY_THREE_TWO_KOS_3_OF_6")
        when "R","S"
          _,_,eventname,callback=battles.fetch(op=="R" ? "F" : "G")
          native_action(scene,row,eventname,callback)
          check(LOADED.length==@completed && OUTCOMES.length==@completed && @dialogue.empty? &&
            Marshal.dump(flags)==snapshots[progress.length],"repeat gallery action rematched or changed story")
        end
      end
    ensure
      @mode=nil
      marks.keys.each { |p| File.delete(p) if File.file?(p) && !File.symlink?(p) }
      gen.singleton_class.send(:remove_method,:pbMessage)
      scene.send(:disposeSpritesets); $scene=old
    end
    check(visits==[gallery,hall] && at==[hall,6,17] && @completed==2 && progress==[:one,:two,:three] &&
          !gen.ready? && !power.ready? && !gen.power_online? && fly_disabled?(route) &&
          Marshal.dump($bag)==bag && Marshal.dump(flags)==snapshots[3] && $player.badges==badges &&
          Marshal.dump(state["achievements"])==achievements,"failed two native victories or return")
    File.write(File.join(root,"native-proof.txt"),MARKER)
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
