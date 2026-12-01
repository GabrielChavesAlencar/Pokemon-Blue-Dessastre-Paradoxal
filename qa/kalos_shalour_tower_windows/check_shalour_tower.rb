# Original Shalour Tower rival story battle; neither Gym nor Mega is mounted.
module KalosShalourTowerWindowsProof
  MARKER="KALOS_WINDOWS_SHALOUR_TOWER_NATIVE_OK:COUNCIL_RIVAL_WIN_GYM_GATE_ONLY_NO_MEGA"
  COUNTS={"W"=>150,"T"=>4,"P"=>1,"G"=>1,"N"=>1,"F"=>1,"R"=>1,"K"=>1}.freeze
  ARITY={"W"=>4,"T"=>9,"P"=>5,"G"=>5,"N"=>5,"F"=>5,"R"=>5,"K"=>5}.freeze
  WINS=%w[glittering_flare_entrance glittering_flare_lower glittering_flare_pair].freeze
  PRIOR=%w[sycamore_won sycamore_partner r07_snorlax_result glittering_fossil].freeze
  PARTY=[
    [:MEOWSTIC,28,:KEENEYE,%i[FAKEOUT LIGHTSCREEN PSYBEAM DISARMINGVOICE]],
    [:ABSOL,28,:SUPERLUCK,%i[BITE SLASH QUICKATTACK]],
    [:BRAIXEN,30,:BLAZE,%i[PSYBEAM FIRESPIN]]
  ].freeze
  # Pinned Decades has NORMAL/PSYCHIC Meowstic (both authored forms), so
  # the previous Shadow Ball was type-immune and spent the entire action cap.
  ATTACKS={MEOWSTIC: :CRUNCH,ABSOL: :AURASPHERE,BRAIXEN: :EARTHPOWER}.freeze
  LOADED=[]
  OUTCOMES=[]

  def self.check(ok,msg); raise "Kalos Shalour Tower Windows QA: #{msg}" unless ok; end
  def self.at; [$game_map.map_id,$game_player.x,$game_player.y]; end
  def self.trace(s); File.open(@trace,"a") { |f| f.puts(s) }; end
  def self.mode; @mode; end
  def self.expected; @expected; end
  def self.identity; @identity; end
  def self.party_rows(foes)
    foes.map { |p| [p.species,p.level,p.form,p.gender,p.ability_id,p.moves.map(&:id)] }
  end

  # Native PBDebug.logonerr catches StandardError inside battle turns and
  # opens a blocking exception dialog. QA must report that fault, not turn a
  # crash into a victory or keep an unattended modal up until runner timeout.
  class NativeBattleFault < Exception; end

  module FaultWitness
    def logonerr(&body)
      return super unless KalosShalourTowerWindowsProof.mode=="F"
      super do
        begin
          body.call
        rescue StandardError => error
          KalosShalourTowerWindowsProof.trace("TOWER_ENGINE_ERROR #{error.class} #{error.message.to_s.dump}")
          raise NativeBattleFault, "native Council battle error", cause: error
        end
      end
    end
  end

  module LoaderWitness
    def generate_foes(*args)
      stage=KalosShalourTowerWindowsProof.mode
      return super unless stage
      KalosShalourTowerWindowsProof.check(stage=="F" && LOADED.empty?,"unexpected or repeated Tower rival fight")
      teams,_items,party,_starts=result=super
      identity=teams.map { |tr| [tr.trainer_type,tr.name,tr.version] }
      raw=KalosShalourTowerWindowsProof.party_rows(party.compact)
      LOADED<<[identity,raw]
      KalosShalourTowerWindowsProof.trace("TOWER_RIVAL_NATIVE_LOAD #{LOADED.last.inspect}")
      KalosShalourTowerWindowsProof.check(identity==[KalosShalourTowerWindowsProof.identity] && raw==KalosShalourTowerWindowsProof.expected,
        "native loader did not select exact authored rival party")
      result
    end
  end

  module SceneWitness
    def create_battle_scene
      scene=super
      stage=KalosShalourTowerWindowsProof.mode
      return scene unless stage
      KalosShalourTowerWindowsProof.check(stage=="F" && scene.is_a?(Battle::Scene) &&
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
      KalosShalourTowerWindowsProof.trace("TOWER_RIVAL_LIVE #{@foes.map { |p| [p.species,p.level,p.hp] }.inspect}")
      KalosShalourTowerWindowsProof.check(battle.decision==0 && battle.singleBattle? &&
        KalosShalourTowerWindowsProof.party_rows(@foes)==KalosShalourTowerWindowsProof.expected && @foes.length==3 &&
        @foes.all? { |p| p.hp>0 && !p.mega? } && !battle.pbHasMegaRing?(0) && !battle.pbHasMegaRing?(1) &&
        $PokemonGlobal.partner.nil?,"wrong living native rival roster or early Mega battle")
    end
    def pbCommandMenu(idx,*)
      KalosShalourTowerWindowsProof.check(@battle.pbOwnedByPlayer?(idx),"automated command affects opponent")
      KalosShalourTowerWindowsProof.trace("TOWER_NATIVE_COMMAND idx=#{idx}")
      0
    end
    def pbSendOutBattlers(send_outs,*args)
      KalosShalourTowerWindowsProof.trace("TOWER_SEND_OUT_START #{send_outs.map { |i,mon| [i,mon.species] }.inspect}")
      answer=super
      KalosShalourTowerWindowsProof.trace("TOWER_SEND_OUT_DONE")
      answer
    end
    def pbDisplayMessage(text,*args,&block)
      KalosShalourTowerWindowsProof.trace("TOWER_MESSAGE_START #{text.to_s.dump}")
      answer=super
      KalosShalourTowerWindowsProof.trace("TOWER_MESSAGE_DONE")
      answer
    end
    def pbDisplayPausedMessage(text,&block); pbDisplayMessage(text,false,&block); end
    def pbDisplayConfirmMessage(*); false; end
    def pbShowCommands(*); raise "Unmodeled native Tower rival battle UI"; end
    def pbFightMenu(idx,*)
      live=@battle.allOtherSideBattlers(idx)
      KalosShalourTowerWindowsProof.check(@battle.pbOwnedByPlayer?(idx) && live.length==1 &&
        live.first.hp>0,"native fight command must target the single active living rival battler")
      foe=live.first
      attack=ATTACKS.fetch(foe.species)
      types=foe.pbTypes(true)
      move_type=GameData::Move.get(attack).type
      modifier=Effectiveness.calculate(move_type,*types)
      KalosShalourTowerWindowsProof.check(modifier>0,
        "QA input #{attack}/#{move_type} is type-immune against active #{foe.species}/#{types.inspect}")
      pick=@battle.battlers[idx].moves.index { |m| m && m.id==attack }
      @actions+=1
      KalosShalourTowerWindowsProof.trace("TOWER_NATIVE_MOVE idx=#{idx} target=#{foe.species} types=#{types.inspect} hp=#{foe.hp} attack=#{attack} type=#{move_type} mult=#{modifier} slot=#{pick.inspect}")
      KalosShalourTowerWindowsProof.check(pick && @actions<=16,"invalid or repeated native Tower rival command")
      chosen=yield(pick)
      KalosShalourTowerWindowsProof.check(chosen,"native Tower scene rejected #{attack} for #{foe.species}")
      KalosShalourTowerWindowsProof.trace("TOWER_NATIVE_MOVE_REGISTERED")
      chosen
    end
    def pbEndBattle(result)
      OUTCOMES<<[result,@battle.decision,@actions,@foes.map(&:hp),
                 !@battle.pbHasMegaRing?(0) && !@battle.pbHasMegaRing?(1) && @foes.none?(&:mega?)]
      KalosShalourTowerWindowsProof.trace("TOWER_RIVAL_NATIVE_END #{OUTCOMES.last.inspect}")
      super
    end
  end

  def self.run
    work=File.realpath(ENV.fetch("RUNNER_TEMP"))
    root=File.realpath(ENV.fetch("KALOS_WINDOWS_SHALOUR_TOWER_RESULT"))
    game=File.realpath(Dir.pwd)
    check(ENV.fetch("GITHUB_ACTIONS")=="true" && ENV.fetch("RUNNER_ENVIRONMENT")=="github-hosted" &&
      root==File.join(work,"Kalos-Windows-QA-result") && game==File.join(work,"Kalos-Windows-Stock") &&
      !defined?(BlueKalosShalourTower) && !defined?(BlueRegions),"new standalone Windows QA only")
    @trace=File.join(root,"stages.txt")
    trace("STOCK_WINDOWS_BOOT_GAME_SETUP_COMPLETE")
    id_rows=File.readlines("Data/shalour-tower-windows-ids.txt",chomp:true).map do |line|
      key,id,*extra=line.split(",")
      check(key.match?(/\A[A-Z0-9_]+\z/) && id.match?(/\A[1-9][0-9]{0,2}\z/) && extra.empty?,"bad fixture alias")
      [key,Integer(id,10)]
    end
    ids=id_rows.to_h
    check(id_rows.length==3 && ids.keys.sort==%w[SHALOUR SHALOUR_CALCADA_TORRE TORRE_MESTRA_TERREO] &&
      ids.values.uniq.length==3,"not exactly three detached authored maps")
    town,plaza,hall=ids.values_at("SHALOUR","SHALOUR_CALCADA_TORRE","TORRE_MESTRA_TERREO")
    rows=File.readlines("Data/shalour-tower-windows-steps.txt",chomp:true).map do |line|
      op,*row=line.split(",")
      check(row.length==ARITY[op],"malformed native itinerary")
      [op,row.map { |s| Integer(s,10) }]
    end
    match=[hall,11,13,1602,8]
    check(rows.reject { |op,_| op=="W" }==[
      ["T",[town,22,1,4,8,plaza,12,19,8]],["P",[plaza,9,11,1601,4]],
      ["T",[plaza,12,7,2,8,hall,14,22,8]],["G",[hall,14,9,1601,8]],
      ["N",match],["F",match],["R",match],["K",[hall,18,11,1603,8]],
      ["T",[hall,14,22,1,2,plaza,12,7,2]],["T",[plaza,12,19,1,2,town,22,1,2]]] &&
      COUNTS.all? { |op,n| rows.count { |k,_| k==op }==n },"wrong actual Tower Council itinerary")
    %w[RegionsData.rb Regions.rb KalosOpeningStory.rb KalosPostViola.rb KalosCamphrier.rb
       KalosRouteSeven.rb KalosConnecting.rb KalosAmbrette.rb KalosGlittering.rb
       KalosCyllage.rb KalosCyllageField.rb KalosGeosenge.rb KalosReflection.rb
       KalosShalourGym.rb KalosShalourTower.rb].each { |file| load File.join(game,"Data",file) }
    source=BlueKalosShalourTower
    gym=BlueKalosShalourGym
    source.singleton_class.attr_accessor :qa_messages
    source.qa_messages=[]
    def source.pbMessage(text,*); qa_messages<<text; nil; end
    Game.start_new
    check(!Input.press?(Input::CTRL),"cannot bypass native passability or combat")
    $game_system.encounter_disabled=true
    check($PokemonGlobal.blue_regions.nil?,"region already initialized")
    state=$PokemonGlobal.blue_regions=BlueRegions.new_state("KALOS")
    flags=BlueKalosOpening.flags
    check(flags.empty? && !source.ready? && !source.gym_open? && !gym.arena_open?,"invalid fresh native prestate")
    check(BlueRegions.award(state,"KALOS","BUG") && BlueKalosPostViola.r04_open?,"prior Viola checkpoint rejected")
    flags.merge!("starter"=>"CHESPIN","sycamore_won"=>true,"sycamore_partner"=>"BULBASAUR","r07_snorlax_result"=>"defeated")
    check(BlueKalosCamphrier.r05_open? && BlueKalosRouteSeven.bridge_open?,"prior R05/R07 checkpoint rejected")
    WINS.each { |key| flags[key]=true }
    flags["glittering_fossil"]="JAWFOSSIL"
    check(BlueKalosCyllage.coast_open? && !BlueKalosCyllageField.route_open?,"wrong prior coast state")
    check(BlueRegions.award(state,"KALOS","CLIFF") && BlueKalosCyllageField.route_open? &&
      !BlueKalosGeosenge.geo_open?,"prior Grant checkpoint unexpectedly opened R10 north")
    flare=BlueKalosGeosenge::FLARE_KEYS
    flare.each { |key| flags[key]=true }
    flags["geosenge_korrina_won"]=true
    flags[BlueKalosReflection::R11_DUO_WON]=true # Already proven before Shalour, not this test's battle.
    win=source::RIVAL_WIN
    check(source.flags.equal?(flags) && gym.flags.equal?(flags) &&
      !source.gym_open? && !gym.gym_open? && !gym.arena_open? && !flags.key?(win),
      "arrival from proven Reflection route improperly unlocked Gym")
    trace("PRIOR_NATIVE_CHESPIN_AND_SHALOUR_ARRIVAL_ONLY")
    %w[trainer_types trainers].each do |kind|
      paths=Dir.glob("PBS/#{kind}{,_*}.txt").select { |p| File.file?(p) && !File.symlink?(p) }.sort
      check(paths.include?("PBS/#{kind}.txt") && paths.include?("PBS/#{kind}_kalos_tower.txt"),"authored native Tower sources missing")
      Compiler.send("compile_#{kind}",*paths)
    end
    # Prove the profile stock Game.start_new actually selects, using both original
    # authored definitions rather than changing the player's gender in QA.
    female=$player.female?
    @identity=female ? [:BLUE_KALOS_TOWER_RIVAL_M,"Calem",0] : [:BLUE_KALOS_TOWER_RIVAL_F,"Serena",0]
    @expected=PARTY.each_with_index.map do |(species,level,ability,moves),i|
      [species,level,(i==0 && !female ? 1 : 0),(i<2 && !female ? 1 : 0),ability,moves]
    end
    mons=GameData::Trainer.get(*@identity).pokemon
    compiled=mons.map { |mon| [mon[:species],mon[:level],mon[:form] || 0,mon[:gender],mon[:ability],mon[:moves]] }
    check(compiled==@expected && source::RIVAL_PARTY["CHESPIN"]==0,
      "wrong compiled title/gender/form/identity/roster #{[@identity,compiled].inspect}")
    $player.party.clear
    lead=Pokemon.new(:MEWTWO,100)
    ATTACKS.values.each { |move| lead.learn_move(move) }
    $player.party<<lead
    crunch=GameData::Move.get(:CRUNCH)
    check(crunch.type==:DARK && crunch.category==0 &&
      ATTACKS.values.all? { |move| lead.compatible_with_move?(move) && lead.hasMove?(move) } &&
      $PokemonGlobal.partner.nil? &&
      $game_temp.battle_rules.empty? && !BattleCreationHelperMethods.skip_battle?,"invalid native battle preflight")
    native_badges=$player.badges.dup
    achievements=Marshal.dump(state["achievements"])
    bag=Marshal.dump($bag)
    check(PBDebug.respond_to?(:logonerr),"missing native battle error handler")
    PBDebug.singleton_class.prepend(FaultWitness)
    TrainerBattle.singleton_class.prepend(LoaderWitness)
    BattleCreationHelperMethods.singleton_class.prepend(SceneWitness)
    marker=source::READY_FILE
    check(!File.exist?(marker) && !File.symlink?(marker),"detached readiness preseeded")
    $map_factory.setup(town)
    $game_player.moveto(1,18)
    scene,old=Scene_Map.new,$scene
    visits=signs=0
    arrivals=%w[TOWER_PROMENADE_FROM_SHALOUR COUNCIL_ROOM_FROM_PROMENADE
                PROMENADE_NATIVE_RETURN SHALOUR_NORTH_NATIVE_RETURN]
    begin
      $scene=scene
      scene.send(:createSpritesets)
      rows.each do |op,row|
        check(at==row[0,3] && $player.badges==native_badges &&
          $PokemonGlobal.partner.nil? && $game_temp.battle_rules.empty?,"route state or unrelated progression changed")
        @mode=op
        case op
        when "W"
          walk(scene,*row)
        when "T"
          transfer(scene,row)
          trace(arrivals.fetch(visits))
          visits+=1
        when "P","G","K"
          e=event(row,0)
          want,text=case op
          when "P"
            ["KALOS_TOWER_PROMENADE_SIGN",_INTL("Torre Mestra, ao norte. A praça de Shalour fica ao sul.")]
          when "G"
            check(!source.gym_open? && !gym.gym_open?,"Council already opened Gym")
            ["KALOS_TOWER_GURKINN",_INTL("Gurkinn: A Mega Evolução nasce do vínculo entre treinador e Pokémon. Antes de prosseguir, desafie seu rival nesta sala.")]
          when "K"
            check(source.gym_open? && gym.gym_open? && !gym.arena_open?,"wrong gym gate after rival")
            ["KALOS_TOWER_KORRINA",_INTL("Korrina: Você mostrou o que sua equipe é capaz de fazer. Pode me desafiar no ginásio!")]
          end
          before=source.qa_messages.length
          check(e.name==want,"wrong original authored Tower NPC")
          native_action(scene,row)
          check(source.qa_messages[before..]==[text],"wrong native authored Tower dialogue")
          signs+=1
        when "N"
          native_action(scene,row)
          check(LOADED.empty? && OUTCOMES.empty? && !flags.key?(win) &&
            !source.gym_open? && !gym.gym_open?,"unready Tower rival allowed combat or opened gym")
          File.open(marker,"wx") { |f| f.write(source::READY_VALUE) }
          check(source.ready? && !source.gym_open? && !gym.gym_open?,"detached eligibility opened gym")
          trace("TOWER_GYM_POLICY_CLOSED_BEFORE_RIVAL")
        when "F"
          e=event(row,0)
          check(e.id==1602 && e.name=="KALOS_TOWER_RIVAL" && !source.gym_open? &&
            !gym.gym_open? && !gym.arena_open?,"wrong original Council rival")
          runner=Thread.current
          watchdog=Thread.new do
            3.times do
              sleep 35
              trace("TOWER_STALLED_NATIVE_STACK #{(runner.backtrace || []).first(14).join(" | ").dump}")
            end
          end
          begin
            native_action(scene,row,120)
          ensure
            watchdog.kill
            watchdog.join
          end
          outcome=OUTCOMES.last
          check(LOADED.length==1 && OUTCOMES.length==1 && outcome[0,2]==[1,1] &&
            outcome[2]>=3 && outcome[3..]==[[0,0,0],true] && flags[win]==true &&
            source.gym_open? && gym.gym_open? && !gym.arena_open? && !gym.ready? &&
            Marshal.dump(state["achievements"])==achievements && Marshal.dump($bag)==bag,
            "native rivalry did not open only the entry policy, or granted badge/gear")
          trace("TOWER_REAL_RIVAL_WIN_GYM_ENTRY_POLICY_ONLY_NO_RUMBLE_NO_MEGA")
        when "R"
          before=source.qa_messages.length
          native_action(scene,row)
          check(LOADED.length==1 && OUTCOMES.length==1 &&
            source.qa_messages[before..]==[_INTL("Seu rival: Boa sorte contra Korrina!")] &&
            gym.gym_open? && !gym.arena_open?,"Council repeat rematched or opened arena")
          trace("TOWER_RIVAL_REPEAT_NO_NATIVE_REMATCH")
        end
      end
    ensure
      @mode=nil
      File.delete(marker) if File.file?(marker) && !File.symlink?(marker)
      scene.send(:disposeSpritesets)
      $scene=old
    end
    check(visits==4 && signs==3 && at==[town,1,18] && !source.ready? &&
      gym.gym_open? && !gym.arena_open? && Marshal.dump(state["achievements"])==achievements &&
      Marshal.dump($bag)==bag && $player.party==[lead] &&
      flags.keys.sort==(PRIOR+WINS+flare+["starter","geosenge_korrina_won",BlueKalosReflection::R11_DUO_WON,win]).sort,
      "wrong native return or unrelated regional progression")
    File.write(File.join(root,"native-proof.txt"),MARKER)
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
  def self.native_action(scene,row,seconds=8)
    e=event(row,0)
    $game_player.turn_generic(row[4])
    check($game_player.check_event_trigger_there([0]) && e.starting,"native NPC action did not start")
    due=System.uptime+seconds
    loop do
      frame(scene)
      break if !e.starting && !$game_system.map_interpreter.running?
      check(System.uptime<due,"NPC action did not return")
    end
    check(at==row[0,3],"NPC action moved player")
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
