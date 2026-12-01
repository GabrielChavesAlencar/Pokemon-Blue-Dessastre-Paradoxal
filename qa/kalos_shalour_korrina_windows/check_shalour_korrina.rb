# Original Shalour gym leader only; stock wrong TM cannot be dispensed.
module KalosShalourKorrinaWindowsProof
  MARKER="KALOS_WINDOWS_SHALOUR_KORRINA_NATIVE_OK:THREE_NATIVE_KOS_RUMBLE_ONCE_STOCK_TM98_REFUSED"
  COUNTS={"W"=>78,"T"=>2,"D"=>1,"N"=>1,"F"=>1,"R"=>1}.freeze
  ARITY={"W"=>4,"T"=>9,"D"=>9,"N"=>5,"F"=>5,"R"=>5}.freeze
  WINS=%w[glittering_flare_entrance glittering_flare_lower glittering_flare_pair].freeze
  PRIOR=%w[sycamore_won sycamore_partner r07_snorlax_result glittering_fossil].freeze
  ID=[:BLUE_KALOS_SHALOUR_LEADER,"Korrina",0].freeze
  ROSTER=[
    [:MIENFOO,29,1,:INNERFOCUS,%i[POWERUPPUNCH FAKEOUT DOUBLESLAP]],
    [:MACHOKE,28,0,:GUTS,%i[POWERUPPUNCH ROCKTOMB LEER]],
    [:HAWLUCHA,32,1,:UNBURDEN,%i[FLYINGPRESS HONECLAWS POWERUPPUNCH]],
  ].freeze
  ATTACKS=ROSTER.to_h { |mon,*| [mon,:PSYSTRIKE] }.freeze
  LOADED=[]
  OUTCOMES=[]

  def self.check(ok,msg); raise "Kalos Shalour Korrina Windows QA: #{msg}" unless ok; end
  def self.at; [$game_map.map_id,$game_player.x,$game_player.y]; end
  def self.trace(s); File.open(@trace,"a") { |f| f.puts(s) }; end
  def self.mode; @mode; end
  def self.expected; ROSTER; end
  def self.identity; ID; end
  def self.party_rows(foes)
    foes.map { |p| [p.species,p.level,p.gender,p.ability_id,p.moves.map(&:id)] }
  end

  # Native PBDebug.logonerr catches StandardError inside battle turns and
  # opens a blocking exception dialog. QA must report that fault, not turn a
  # crash into a victory or keep an unattended modal up until runner timeout.
  class NativeBattleFault < Exception; end

  module FaultWitness
    def logonerr(&body)
      return super unless KalosShalourKorrinaWindowsProof.mode=="F"
      super do
        begin
          body.call
        rescue StandardError => error
          KalosShalourKorrinaWindowsProof.trace("KORRINA_ENGINE_ERROR #{error.class} #{error.message.to_s.dump}")
          raise NativeBattleFault, "native Korrina battle error", cause: error
        end
      end
    end
  end

  module LoaderWitness
    def generate_foes(*args)
      stage=KalosShalourKorrinaWindowsProof.mode
      return super unless stage
      KalosShalourKorrinaWindowsProof.check(stage=="F" && LOADED.empty?,"unexpected or repeated Korrina battle")
      teams,_items,party,_starts=result=super
      identity=teams.map { |tr| [tr.trainer_type,tr.name,tr.version] }
      raw=KalosShalourKorrinaWindowsProof.party_rows(party.compact)
      LOADED<<[identity,raw]
      KalosShalourKorrinaWindowsProof.trace("KORRINA_RIVAL_NATIVE_LOAD #{LOADED.last.inspect}")
      KalosShalourKorrinaWindowsProof.check(identity==[KalosShalourKorrinaWindowsProof.identity] && raw==KalosShalourKorrinaWindowsProof.expected,
        "native loader did not select exact authored Korrina roster")
      result
    end
  end

  module SceneWitness
    def create_battle_scene
      scene=super
      stage=KalosShalourKorrinaWindowsProof.mode
      return scene unless stage
      KalosShalourKorrinaWindowsProof.check(stage=="F" && scene.is_a?(Battle::Scene) &&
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
      KalosShalourKorrinaWindowsProof.trace("KORRINA_RIVAL_LIVE #{@foes.map { |p| [p.species,p.level,p.hp] }.inspect}")
      KalosShalourKorrinaWindowsProof.check(battle.decision==0 && battle.singleBattle? &&
        KalosShalourKorrinaWindowsProof.party_rows(@foes)==KalosShalourKorrinaWindowsProof.expected && @foes.length==KalosShalourKorrinaWindowsProof.expected.length &&
        @foes.all? { |p| p.hp>0 && !p.mega? } && !battle.pbHasMegaRing?(0) && !battle.pbHasMegaRing?(1) &&
        $PokemonGlobal.partner.nil?,"wrong living native Korrina roster or early Mega battle")
    end
    def pbCommandMenu(idx,*)
      KalosShalourKorrinaWindowsProof.check(@battle.pbOwnedByPlayer?(idx),"automated command affects opponent")
      KalosShalourKorrinaWindowsProof.trace("KORRINA_NATIVE_COMMAND idx=#{idx}")
      0
    end
    def pbSendOutBattlers(send_outs,*args)
      KalosShalourKorrinaWindowsProof.trace("KORRINA_SEND_OUT_START #{send_outs.map { |i,mon| [i,mon.species] }.inspect}")
      answer=super
      KalosShalourKorrinaWindowsProof.trace("KORRINA_SEND_OUT_DONE")
      answer
    end
    def pbDisplayMessage(text,*args,&block)
      KalosShalourKorrinaWindowsProof.trace("KORRINA_MESSAGE_START #{text.to_s.dump}")
      answer=super
      KalosShalourKorrinaWindowsProof.trace("KORRINA_MESSAGE_DONE")
      answer
    end
    def pbDisplayPausedMessage(text,&block); pbDisplayMessage(text,false,&block); end
    def pbDisplayConfirmMessage(*); false; end
    def pbShowCommands(*); raise "Unmodeled native skater battle UI"; end
    def pbFightMenu(idx,*)
      live=@battle.allOtherSideBattlers(idx)
      KalosShalourKorrinaWindowsProof.check(@battle.pbOwnedByPlayer?(idx) && live.length==1 &&
        live.first.hp>0,"native fight command must target the single active living skater battler")
      foe=live.first
      attack=ATTACKS.fetch(foe.species)
      types=foe.pbTypes(true)
      move_type=GameData::Move.get(attack).type
      modifier=Effectiveness.calculate(move_type,*types)
      KalosShalourKorrinaWindowsProof.check(modifier>0,
        "QA input #{attack}/#{move_type} is type-immune against active #{foe.species}/#{types.inspect}")
      pick=@battle.battlers[idx].moves.index { |m| m && m.id==attack }
      @actions+=1
      KalosShalourKorrinaWindowsProof.trace("KORRINA_NATIVE_MOVE idx=#{idx} target=#{foe.species} types=#{types.inspect} hp=#{foe.hp} attack=#{attack} type=#{move_type} mult=#{modifier} slot=#{pick.inspect}")
      KalosShalourKorrinaWindowsProof.check(pick && @actions<=16,"invalid or repeated native Korrina command")
      chosen=yield(pick)
      KalosShalourKorrinaWindowsProof.check(chosen,"native Tower scene rejected #{attack} for #{foe.species}")
      KalosShalourKorrinaWindowsProof.trace("KORRINA_NATIVE_MOVE_REGISTERED")
      chosen
    end
    def pbEndBattle(result)
      OUTCOMES<<[result,@battle.decision,@actions,@foes.map(&:hp),
                 !@battle.pbHasMegaRing?(0) && !@battle.pbHasMegaRing?(1) && @foes.none?(&:mega?)]
      KalosShalourKorrinaWindowsProof.trace("KORRINA_RIVAL_NATIVE_END #{OUTCOMES.last.inspect}")
      super
    end
  end

  def self.run
    work=File.realpath(ENV.fetch("RUNNER_TEMP"))
    root=File.realpath(ENV.fetch("KALOS_WINDOWS_SHALOUR_KORRINA_RESULT"))
    game=File.realpath(Dir.pwd)
    check(ENV.fetch("GITHUB_ACTIONS")=="true" && ENV.fetch("RUNNER_ENVIRONMENT")=="github-hosted" &&
      root==File.join(work,"Kalos-Windows-QA-result") && game==File.join(work,"Kalos-Windows-Stock") &&
      !defined?(BlueKalosShalourGym) && !defined?(BlueRegions),"new standalone Windows QA only")
    @trace=File.join(root,"stages.txt")
    trace("STOCK_WINDOWS_BOOT_GAME_SETUP_COMPLETE")
    id_rows=File.readlines("Data/shalour-korrina-windows-ids.txt",chomp:true).map do |line|
      key,id,*extra=line.split(",")
      check(key.match?(/\A[A-Z0-9_]+\z/) && id.match?(/\A[1-9][0-9]{0,2}\z/) && extra.empty?,"bad fixture alias")
      [key,Integer(id,10)]
    end
    ids=id_rows.to_h
    check(id_rows.length==2 && ids.keys.sort==%w[ARENA_SHALOUR GINASIO_SHALOUR] &&
      ids.values.uniq.length==2,"not exactly two detached authored gym maps")
    rink,arena=ids.values_at("GINASIO_SHALOUR","ARENA_SHALOUR")
    rows=File.readlines("Data/shalour-korrina-windows-steps.txt",chomp:true).map do |line|
      op,*row=line.split(",")
      check(row.length==ARITY[op],"malformed native itinerary")
      [op,row.map { |s| Integer(s,10) }]
    end
    gate=[rink,14,3,2,8,arena,9,13,8]
    challenge=[arena,9,5,1501,8]
    check(rows.reject { |op,_| op=="W" }==[
      ["D",gate],["T",gate],["N",challenge],["F",challenge],["R",challenge],
      ["T",[arena,9,13,1,2,rink,14,3,2]]] &&
      COUNTS.all? { |op,n| rows.count { |k,_| k==op }==n },"wrong physical Korrina itinerary")
    %w[RegionsData.rb Regions.rb KalosOpeningStory.rb KalosPostViola.rb KalosCamphrier.rb
       KalosRouteSeven.rb KalosConnecting.rb KalosAmbrette.rb KalosGlittering.rb
       KalosCyllage.rb KalosCyllageField.rb KalosGeosenge.rb KalosReflection.rb
       KalosShalourGym.rb KalosShalourTower.rb].each { |file| load File.join(game,"Data",file) }
    source=BlueKalosShalourGym
    tower=BlueKalosShalourTower
    source.singleton_class.attr_accessor :qa_messages
    source.qa_messages=[]
    def source.pbMessage(text,*); qa_messages<<text; nil; end
    Game.start_new
    check(!Input.press?(Input::CTRL),"cannot bypass native passability")
    $game_system.encounter_disabled=true
    check($PokemonGlobal.blue_regions.nil?,"region already initialized")
    state=$PokemonGlobal.blue_regions=BlueRegions.new_state("KALOS")
    flags=BlueKalosOpening.flags
    check(flags.empty? && !source.ready? && !source.gym_open?,"invalid fresh native prestate")
    check(BlueRegions.award(state,"KALOS","BUG") && BlueKalosPostViola.r04_open?,"prior Viola checkpoint rejected")
    flags.merge!("sycamore_won"=>true,"sycamore_partner"=>"BULBASAUR","r07_snorlax_result"=>"defeated")
    check(BlueKalosCamphrier.r05_open? && BlueKalosRouteSeven.bridge_open?,"prior R05/R07 checkpoint rejected")
    WINS.each { |key| flags[key]=true }
    flags["glittering_fossil"]="JAWFOSSIL"
    check(BlueKalosCyllage.coast_open? && !BlueKalosCyllageField.route_open?,"wrong prior coast state")
    check(BlueRegions.award(state,"KALOS","CLIFF") && BlueKalosCyllageField.route_open?,"prior Grant checkpoint rejected")
    flare=BlueKalosGeosenge::FLARE_KEYS
    flare.each { |key| flags[key]=true }
    flags["geosenge_korrina_won"]=true
    flags[BlueKalosReflection::R11_DUO_WON]=true # Real native receipt from 46699144832.
    win=tower::RIVAL_WIN
    check(!flags.key?(win) && !source.gym_open? && !source.arena_open? && !source.ready?,
      "prior route already included arena or gym win")
    flags[win]=true # The previous native Tower outcome only.
    skaters=source::TRAINERS.values.map { |r| r[2] }
    check(source.flags.equal?(flags) && source.gym_open? && !source.arena_open? &&
      source.wins(flags)==0 && skaters.none? { |key| flags.key?(key) },
      "previously verified gym entry affected actual skater outcomes")
    skaters.first(3).each { |key| flags[key]=true } # Reproduce the prior native 3/4 checkpoint from 46717507160.
    check(source.wins(flags)==3 && !source.arena_open? && !flags.key?("shalour_korrina_won"),
      "three previous native skater wins improperly opened the arena")
    trace("ONLY_PREVIOUSLY_PROVEN_TOWER_AND_FIRST_THREE_SKATERS")
    item=GameData::Item.get(:TM98)
    stock_move=item.move
    punch_machines=[]
    GameData::Item.each { |i| punch_machines<<i.id if i.move==:POWERUPPUNCH }
    check(stock_move==:ROCKSMASH && item.field_use==5 && item.consumable && item.is_TR? &&
      punch_machines.empty? && $bag.quantity(:TM98)==0,
      "stock TM98 recipe drift; refusing to claim an unverified reward")
    trace("KORRINA_STOCK_TM98_IS_ROCK_SMASH_NO_POWER_UP_PUNCH_ITEM")
    receive=source.method(:pbReceiveItem)
    check(receive.owner==Object,"native item method missing")
    refused=[]
    source.define_singleton_method(:pbReceiveItem) do |id,*args|
      refused<<[id,args]
      KalosShalourKorrinaWindowsProof.check(false,"stock Korrina attempted to dispense mismatched item #{id.inspect}")
    end
    %w[trainer_types trainers].each do |kind|
      paths=Dir.glob("PBS/#{kind}{,_*}.txt").select { |p| File.file?(p) && !File.symlink?(p) }.sort
      check(paths.include?("PBS/#{kind}.txt") && paths.include?("PBS/#{kind}_kalos_shalour.txt"),
        "actual native leader sources missing")
      Compiler.send("compile_#{kind}",*paths)
    end
    compiled=GameData::Trainer.get(*ID).pokemon.map { |m| m.values_at(:species,:level,:gender,:ability,:moves) }
    check(compiled==ROSTER,"wrong compiled authored Korrina gym team #{compiled.inspect}")
    check(!GameData::Trainer.exists?(:BLUE_KALOS_TOWER_SUCCESSOR,"Korrina",0),
      "separate Tower Mega successor must not be composed in this QA")
    $player.party.clear
    lead=Pokemon.new(:MEWTWO,100)
    ATTACKS.values.uniq.each { |move| lead.learn_move(move) }
    $player.party<<lead
    check(ATTACKS.values.uniq.all? { |move| lead.compatible_with_move?(move) && lead.hasMove?(move) } &&
      $PokemonGlobal.partner.nil? && $game_temp.battle_rules.empty? && !BattleCreationHelperMethods.skip_battle?,
      "invalid native battle preflight")
    check(PBDebug.respond_to?(:logonerr),"missing native battle error handler")
    PBDebug.singleton_class.prepend(FaultWitness)
    TrainerBattle.singleton_class.prepend(LoaderWitness)
    BattleCreationHelperMethods.singleton_class.prepend(SceneWitness)
    badge_bits=$player.badges.dup
    initial_bag=Marshal.dump($bag)
    marker=source::READY_FILE
    check(!File.exist?(marker) && !File.symlink?(marker),"detached readiness preseeded")
    $map_factory.setup(rink)
    $game_player.moveto(14,22)
    scene,old=Scene_Map.new,$scene
    transfers=0
    expected_missing=_INTL("A MT de Power-Up Punch ainda não está disponível nesta edição.")
    begin
      $scene=scene
      scene.send(:createSpritesets)
      rows.each do |op,row|
        check(at==row[0,3] && $player.badges==badge_bits && source.gym_open? &&
          $PokemonGlobal.partner.nil? && $game_temp.battle_rules.empty? &&
          !flags.key?("shalour_tm98_received") && $bag.quantity(:TM98)==0 &&
          GameData::Item.get(:TM98).move==stock_move && !tower.ready?,"unrelated route/inventory/Mega state changed")
        @mode=op
        case op
        when "W"
          walk(scene,*row)
        when "D"
          check(source.wins(flags)==3 && !source.arena_open? && OUTCOMES.empty?,"wrong 3/4 prestate")
          deny(scene,row,source,_INTL("A plataforma está fechada. Treinadores vencidos na pista: {1}/{2}.",3,4))
          trace("KORRINA_ARENA_NATIVE_REFUSAL_3_OF_4")
          flags[skaters.last]=true # The already-proven fourth win in 46717507160, not a fake Gym leader win.
          check(source.wins(flags)==4 && source.arena_open? && !flags.key?("shalour_korrina_won"),
            "prior native Kate receipt altered the untested leader event")
          @prior_keys=flags.keys
        when "T"
          check(source.wins(flags)==4 && source.arena_open?,"arena transfer without all previous skaters")
          transfer(scene,row)
          transfers+=1
          trace(transfers==1 ? "KORRINA_ARENA_NATIVE_ARRIVAL_9_13" : "KORRINA_ARENA_NATIVE_RETURN_14_3")
        when "N"
          check(!source.ready? && event(row,0).name=="KALOS_SHALOUR_KORRINA","wrong authored unready leader event")
          native_action(scene,row)
          check(OUTCOMES.empty? && LOADED.empty? && !flags.key?("shalour_korrina_won") &&
            BlueRegions.local_achievements(state,"KALOS")==["BUG","CLIFF"],
            "unready native leader granted RUMBLE without a real fight")
          File.open(marker,"wx") { |f| f.write(source::READY_VALUE) }
          check(source.ready? && !flags.key?("shalour_korrina_won"),"local battle eligibility granted a win")
        when "F"
          before=source.qa_messages.length
          check(event(row,0).name=="KALOS_SHALOUR_KORRINA" && !flags.key?("shalour_korrina_won"),
            "wrong original leader event")
          native_action(scene,row,120)
          recent=OUTCOMES.last
          check(LOADED.length==1 && OUTCOMES.length==1 && recent[0,2]==[1,1] && recent[2]>=3 &&
            recent[3..]==[[0,0,0],true] && flags["shalour_korrina_won"]==true &&
            BlueRegions.local_achievements(state,"KALOS")==["BUG","CLIFF","RUMBLE"] &&
            state["achievements"]["KALOS"].count("RUMBLE")==1,"Rumble did not follow real leader KOs exactly once")
          check(source.qa_messages[before..]==[
            _INTL("Korrina: Vamos ver o ritmo da sua equipe!"),
            _INTL("Korrina: Você conquistou a Insígnia Rumble!"),expected_missing] &&
            refused.empty? && $bag.quantity(:TM98)==0 && !flags.key?("shalour_tm98_received"),
            "stock incorrect TM98 not explicitly refused after battle")
          trace("KORRINA_RUMBLE_NATIVE_3_KOS_ONLY_ONCE")
          trace("KORRINA_STOCK_WRONG_TM98_REFUSED_NO_BAG_OR_RECEIPT")
        when "R"
          before=source.qa_messages.length
          native_action(scene,row)
          check(OUTCOMES.length==1 && LOADED.length==1 && source.qa_messages[before..]==[expected_missing] &&
            state["achievements"]["KALOS"].count("RUMBLE")==1 && refused.empty?,
            "repeat did not stay on the original missing-TM reward path")
          trace("KORRINA_STOCK_REPEAT_NO_REMATCH_NO_WRONG_TM")
        end
      end
    ensure
      @mode=nil
      File.delete(marker) if File.file?(marker) && !File.symlink?(marker)
      scene.send(:disposeSpritesets)
      $scene=old
    end
    check(transfers==2 && at==[rink,14,22] && source.gym_open? && source.arena_open? &&
      source.wins(flags)==4 && !source.ready? && $player.party==[lead] &&
      flags.keys.sort==(@prior_keys+["shalour_korrina_won"]).sort &&
      Marshal.dump($bag)==initial_bag && state["achievements"]["KALOS"].count("RUMBLE")==1 &&
      GameData::Item.get(:TM98).move==stock_move,"wrong native return or unintended item/state grant")
    File.write(File.join(root,"native-proof.txt"),MARKER)
  end

  def self.deny(scene,row,npc,expected)
    map,x,y,_id,d,*_=row
    e=event(row,1)
    messages=npc.qa_messages.length
    $game_map.events.each_value(&:clear_starting)
    $game_player.move_generic(d,true)
    due=System.uptime+4
    until e.starting || System.uptime>=due
      break unless $game_player.moving? || $game_player.jumping?
      Graphics.update
      $game_player.update
    end
    check(e.starting,"failed to step onto the authored authored guarded door")
    due=System.uptime+8
    loop do
      frame(scene)
      check(at[0]==map,"native refusal unexpectedly transferred player")
      break if npc.qa_messages.length==messages+1 && !e.starting &&
        !$game_system.map_interpreter.running? && !$game_player.moving?
      check(System.uptime<due,"north gate refusal did not finish")
    end
    check(npc.qa_messages[messages..]==[expected],"wrong native refusal message #{npc.qa_messages[messages..].inspect}")
    unless at==[map,x,y]
      dx,dy=DIR.fetch(d)
      check(at==[map,x+dx,y+dy],"gate refusal moved past trigger")
      walk(scene,map,x+dx,y+dy,{2=>8,4=>6,6=>4,8=>2}.fetch(d))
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
