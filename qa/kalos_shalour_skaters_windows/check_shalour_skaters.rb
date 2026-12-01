# Four original Shalour rink battles; no Korrina battle, badge, or Mega.
module KalosShalourSkatersWindowsProof
  MARKER="KALOS_WINDOWS_SHALOUR_SKATERS_NATIVE_OK:FOUR_NATIVE_SKATERS_GATE_DENIES_THREE_AND_OPENS_AFTER_FOUR"
  COUNTS={"W"=>116,"F"=>4,"T"=>2,"N"=>1,"D"=>1,"R"=>1,"A"=>1}.freeze
  ARITY={"W"=>4,"F"=>5,"T"=>9,"N"=>5,"D"=>9,"R"=>5,"A"=>3}.freeze
  WINS=%w[glittering_flare_entrance glittering_flare_lower glittering_flare_pair].freeze
  PRIOR=%w[sycamore_won sycamore_partner r07_snorlax_result glittering_fossil].freeze
  TRAINERS=[[:BLUE_KALOS_SHALOUR_SKATER_M,"Shun",0],[:BLUE_KALOS_SHALOUR_SKATER_M,"Dash",0],
            [:BLUE_KALOS_SHALOUR_SKATER_F,"Rolanda",0],[:BLUE_KALOS_SHALOUR_SKATER_F,"Kate",0]].freeze
  ROSTERS=[[[:PANCHAM,27,0],[:THROH,27,0],[:MACHOKE,27,0]],[[:HERACROSS,30,0]],
           [[:SAWK,27,0],[:HARIYAMA,29,0]],[[:MEDITITE,28,1],[:MIENFOO,28,1]]].freeze
  ATTACKS=ROSTERS.flatten(1).to_h do |species,_,_|
    [species,%i[HERACROSS MEDITITE].include?(species) ? :AIRSLASH : :PSYSTRIKE]
  end.freeze
  LOADED=[]
  OUTCOMES=[]

  def self.check(ok,msg); raise "Kalos Shalour Skaters Windows QA: #{msg}" unless ok; end
  def self.at; [$game_map.map_id,$game_player.x,$game_player.y]; end
  def self.trace(s); File.open(@trace,"a") { |f| f.puts(s) }; end
  def self.mode; @mode; end
  def self.expected; ROSTERS.fetch(@stage); end
  def self.identity; TRAINERS.fetch(@stage); end
  def self.stage; @stage; end
  def self.party_rows(foes)
    foes.map { |p| [p.species,p.level,p.gender] }
  end

  # Native PBDebug.logonerr catches StandardError inside battle turns and
  # opens a blocking exception dialog. QA must report that fault, not turn a
  # crash into a victory or keep an unattended modal up until runner timeout.
  class NativeBattleFault < Exception; end

  module FaultWitness
    def logonerr(&body)
      return super unless KalosShalourSkatersWindowsProof.mode=="F"
      super do
        begin
          body.call
        rescue StandardError => error
          KalosShalourSkatersWindowsProof.trace("SKATERS_ENGINE_ERROR #{error.class} #{error.message.to_s.dump}")
          raise NativeBattleFault, "native rink battle error", cause: error
        end
      end
    end
  end

  module LoaderWitness
    def generate_foes(*args)
      stage=KalosShalourSkatersWindowsProof.mode
      return super unless stage
      KalosShalourSkatersWindowsProof.check(stage=="F" && LOADED.length==KalosShalourSkatersWindowsProof.stage,"unexpected or repeated skater fight")
      teams,_items,party,_starts=result=super
      identity=teams.map { |tr| [tr.trainer_type,tr.name,tr.version] }
      raw=KalosShalourSkatersWindowsProof.party_rows(party.compact)
      LOADED<<[identity,raw]
      KalosShalourSkatersWindowsProof.trace("SKATERS_RIVAL_NATIVE_LOAD #{LOADED.last.inspect}")
      KalosShalourSkatersWindowsProof.check(identity==[KalosShalourSkatersWindowsProof.identity] && raw==KalosShalourSkatersWindowsProof.expected,
        "native loader did not select exact authored skater party")
      result
    end
  end

  module SceneWitness
    def create_battle_scene
      scene=super
      stage=KalosShalourSkatersWindowsProof.mode
      return scene unless stage
      KalosShalourSkatersWindowsProof.check(stage=="F" && scene.is_a?(Battle::Scene) &&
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
      KalosShalourSkatersWindowsProof.trace("SKATERS_RIVAL_LIVE #{@foes.map { |p| [p.species,p.level,p.hp] }.inspect}")
      KalosShalourSkatersWindowsProof.check(battle.decision==0 && battle.singleBattle? &&
        KalosShalourSkatersWindowsProof.party_rows(@foes)==KalosShalourSkatersWindowsProof.expected && @foes.length==KalosShalourSkatersWindowsProof.expected.length &&
        @foes.all? { |p| p.hp>0 && !p.mega? } && !battle.pbHasMegaRing?(0) && !battle.pbHasMegaRing?(1) &&
        $PokemonGlobal.partner.nil?,"wrong living native skater roster or early Mega battle")
    end
    def pbCommandMenu(idx,*)
      KalosShalourSkatersWindowsProof.check(@battle.pbOwnedByPlayer?(idx),"automated command affects opponent")
      KalosShalourSkatersWindowsProof.trace("SKATERS_NATIVE_COMMAND idx=#{idx}")
      0
    end
    def pbSendOutBattlers(send_outs,*args)
      KalosShalourSkatersWindowsProof.trace("SKATERS_SEND_OUT_START #{send_outs.map { |i,mon| [i,mon.species] }.inspect}")
      answer=super
      KalosShalourSkatersWindowsProof.trace("SKATERS_SEND_OUT_DONE")
      answer
    end
    def pbDisplayMessage(text,*args,&block)
      KalosShalourSkatersWindowsProof.trace("SKATERS_MESSAGE_START #{text.to_s.dump}")
      answer=super
      KalosShalourSkatersWindowsProof.trace("SKATERS_MESSAGE_DONE")
      answer
    end
    def pbDisplayPausedMessage(text,&block); pbDisplayMessage(text,false,&block); end
    def pbDisplayConfirmMessage(*); false; end
    def pbShowCommands(*); raise "Unmodeled native skater battle UI"; end
    def pbFightMenu(idx,*)
      live=@battle.allOtherSideBattlers(idx)
      KalosShalourSkatersWindowsProof.check(@battle.pbOwnedByPlayer?(idx) && live.length==1 &&
        live.first.hp>0,"native fight command must target the single active living skater battler")
      foe=live.first
      attack=ATTACKS.fetch(foe.species)
      types=foe.pbTypes(true)
      move_type=GameData::Move.get(attack).type
      modifier=Effectiveness.calculate(move_type,*types)
      KalosShalourSkatersWindowsProof.check(modifier>0,
        "QA input #{attack}/#{move_type} is type-immune against active #{foe.species}/#{types.inspect}")
      pick=@battle.battlers[idx].moves.index { |m| m && m.id==attack }
      @actions+=1
      KalosShalourSkatersWindowsProof.trace("SKATERS_NATIVE_MOVE idx=#{idx} target=#{foe.species} types=#{types.inspect} hp=#{foe.hp} attack=#{attack} type=#{move_type} mult=#{modifier} slot=#{pick.inspect}")
      KalosShalourSkatersWindowsProof.check(pick && @actions<=16,"invalid or repeated native skater command")
      chosen=yield(pick)
      KalosShalourSkatersWindowsProof.check(chosen,"native Tower scene rejected #{attack} for #{foe.species}")
      KalosShalourSkatersWindowsProof.trace("SKATERS_NATIVE_MOVE_REGISTERED")
      chosen
    end
    def pbEndBattle(result)
      OUTCOMES<<[result,@battle.decision,@actions,@foes.map(&:hp),
                 !@battle.pbHasMegaRing?(0) && !@battle.pbHasMegaRing?(1) && @foes.none?(&:mega?)]
      KalosShalourSkatersWindowsProof.trace("SKATERS_RIVAL_NATIVE_END #{OUTCOMES.last.inspect}")
      super
    end
  end

  def self.run
    work=File.realpath(ENV.fetch("RUNNER_TEMP"))
    root=File.realpath(ENV.fetch("KALOS_WINDOWS_SHALOUR_SKATERS_RESULT"))
    game=File.realpath(Dir.pwd)
    check(ENV.fetch("GITHUB_ACTIONS")=="true" && ENV.fetch("RUNNER_ENVIRONMENT")=="github-hosted" &&
      root==File.join(work,"Kalos-Windows-QA-result") && game==File.join(work,"Kalos-Windows-Stock") &&
      !defined?(BlueKalosShalourGym) && !defined?(BlueRegions),"new standalone Windows QA only")
    @trace=File.join(root,"stages.txt")
    trace("STOCK_WINDOWS_BOOT_GAME_SETUP_COMPLETE")
    id_rows=File.readlines("Data/shalour-skaters-windows-ids.txt",chomp:true).map do |line|
      key,id,*extra=line.split(",")
      check(key.match?(/\A[A-Z0-9_]+\z/) && id.match?(/\A[1-9][0-9]{0,2}\z/) && extra.empty?,"bad fixture alias")
      [key,Integer(id,10)]
    end
    ids=id_rows.to_h
    check(id_rows.length==2 && ids.keys.sort==%w[ARENA_SHALOUR GINASIO_SHALOUR] &&
      ids.values.uniq.length==2,"not exactly two detached authored gym maps")
    rink,arena=ids.values_at("GINASIO_SHALOUR","ARENA_SHALOUR")
    rows=File.readlines("Data/shalour-skaters-windows-steps.txt",chomp:true).map do |line|
      op,*row=line.split(",")
      check(row.length==ARITY[op],"malformed native itinerary")
      [op,row.map { |s| Integer(s,10) }]
    end
    gate=[rink,14,3,2,8,arena,9,13,8]
    fights=[[rink,7,16,1502,4],[rink,21,16,1503,6],[rink,8,7,1504,8],[rink,20,7,1505,6]]
    check(rows.reject { |op,_| op=="W" }==[
      ["N",fights[0]],["F",fights[0]],["F",fights[1]],["F",fights[2]],["D",gate],
      ["F",fights[3]],["R",fights[3]],["T",gate],["A",[arena,9,10]],
      ["T",[arena,9,13,1,2,rink,14,3,2]]] &&
      COUNTS.all? { |op,n| rows.count { |k,_| k==op }==n },"wrong physical four-skater itinerary")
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
    flags[win]=true # Only the previously proven 46711291760 Tower outcome.
    wins=source::TRAINERS.values.map { |r| r[2] }
    check(source.flags.equal?(flags) && source.gym_open? && !source.arena_open? &&
      source.wins(flags)==0 && wins.none? { |key| flags.key?(key) },
      "previously verified gym entry changed skater outcomes")
    trace("ONLY_PREVIOUSLY_PROVEN_TOWER_AND_RINK_ARRIVAL")
    %w[trainer_types trainers].each do |kind|
      paths=Dir.glob("PBS/#{kind}{,_*}.txt").select { |p| File.file?(p) && !File.symlink?(p) }.sort
      check(paths.include?("PBS/#{kind}.txt") && paths.include?("PBS/#{kind}_kalos_shalour.txt"),
        "native skater sources missing")
      Compiler.send("compile_#{kind}",*paths)
    end
    TRAINERS.each_with_index do |id,i|
      facts=GameData::Trainer.get(*id).pokemon.map { |m| m.values_at(:species,:level,:gender) }
      check(facts==ROSTERS.fetch(i),"wrong compiled authored skater team #{[id,facts].inspect}")
    end
    check(!GameData::Trainer.exists?(:BLUE_KALOS_SHALOUR_LEADER,"Korrina",0),
      "the separate Korrina gym fight must not be composed in this QA")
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
    achievements=Marshal.dump(state["achievements"])
    base_flags=flags.keys
    initial_bag=Marshal.dump($bag)
    marker=source::READY_FILE
    check(!File.exist?(marker) && !File.symlink?(marker),"detached readiness preseeded")
    $map_factory.setup(rink)
    $game_player.moveto(14,22)
    scene,old=Scene_Map.new,$scene
    fights_done=transfers=arena_walk=0
    begin
      $scene=scene
      scene.send(:createSpritesets)
      rows.each do |op,row|
        check(at==row[0,3] && $player.badges==badge_bits && source.wins(flags)==fights_done &&
          source.arena_open? == (fights_done==4) && !tower.ready? &&
          $PokemonGlobal.partner.nil? && $game_temp.battle_rules.empty?,"unrelated route or arena state changed")
        @mode=op
        case op
        when "W"
          walk(scene,*row)
        when "N"
          check(!source.ready? && event(row,0).name=="KALOS_SHALOUR_SHUN","wrong authored unready Shun event")
          native_action(scene,row)
          check(OUTCOMES.empty? && LOADED.empty? && wins.none? { |key| flags.key?(key) },
            "unready native Shun granted a victory")
          File.open(marker,"wx") { |f| f.write(source::READY_VALUE) }
          check(source.ready? && !source.arena_open?,"QA eligibility bypassed native arena threshold")
          trace("SKATERS_UNREADY_NO_NATIVE_FIGHT")
        when "F"
          @stage=fights_done
          before=source.qa_messages.length
          check(event(row,0).name=="KALOS_SHALOUR_#{TRAINERS.fetch(@stage)[1].upcase}" &&
            !flags.key?(wins.fetch(@stage)),"wrong authored next skater event")
          native_action(scene,row,120)
          fights_done+=1
          recent=OUTCOMES.last
          num=ROSTERS.fetch(@stage).length
          check(LOADED.length==fights_done && OUTCOMES.length==fights_done &&
            recent[0,2]==[1,1] && recent[2]>=num && recent[3..]==[[0]*num,true] &&
            wins.select { |key| flags.key?(key) }==wins.first(fights_done) &&
            wins.first(fights_done).all? { |key| flags[key]==true } &&
            source.wins(flags)==fights_done && source.arena_open? == (fights_done==4),
            "native victory did not add exactly one correct skater result")
          expected=fights_done==4 ? [_INTL("A passagem para Korrina acaba de abrir!")] : []
          check(source.qa_messages[before..]==expected,"wrong authored arena unlock dialogue")
          trace("NATIVE_SKATER_WIN #{TRAINERS.fetch(@stage)[1]} #{fights_done}/4")
        when "D"
          check(fights_done==3 && !source.arena_open?,"physical denial must be after three native KOs groups")
          deny(scene,row,source,_INTL("A plataforma está fechada. Treinadores vencidos na pista: {1}/{2}.",3,4))
          trace("ARENA_NORTH_NATIVE_REFUSAL_3_OF_4")
        when "R"
          before=source.qa_messages.length
          native_action(scene,row)
          check(fights_done==4 && LOADED.length==4 && OUTCOMES.length==4 &&
            source.qa_messages.length==before,"repeat Kate yielded dialogue or another fight")
        when "T"
          check(source.arena_open? && fights_done==4,"native arena transfer before all four wins")
          transfer(scene,row)
          trace(transfers.zero? ? "ARENA_PHYSICAL_ENTRY_9_13_AFTER_FOUR" : "ARENA_NATIVE_RETURN_TO_RINK_14_3")
          transfers+=1
        when "A"
          check(transfers==1 && at==[arena,9,10],"not the real authored arena floor")
          arena_walk+=1
          trace("ARENA_APPROACH_ONLY_KORRINA_NOT_CHALLENGED")
        end
      end
    ensure
      @mode=nil
      File.delete(marker) if File.file?(marker) && !File.symlink?(marker)
      scene.send(:disposeSpritesets)
      $scene=old
    end
    check(transfers==2 && arena_walk==1 && at==[rink,14,22] &&
      source.gym_open? && source.arena_open? && source.wins(flags)==4 && !source.ready? &&
      OUTCOMES.sum { |entry| entry[3].length }==8 && $player.party==[lead] &&
      Marshal.dump(state["achievements"])==achievements && Marshal.dump($bag)==initial_bag &&
      flags.keys.sort==(base_flags+wins).sort,
      "wrong native return, not all eight actual KOs, or unrelated progression")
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
