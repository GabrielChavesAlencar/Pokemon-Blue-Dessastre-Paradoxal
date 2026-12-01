# Real authored Grant event, actual engine battle, once-only local badge/reward.
module KalosGrantWindowsProof
  MARKER="KALOS_WINDOWS_GRANT_NATIVE_OK:AMAURA_TYRUNT_CLIFF_ONCE_NATIVE_ROCKTOMB"
  COUNTS={"W"=>50,"T"=>2,"N"=>1,"F"=>1,"R"=>1}.freeze
  ARITY={"W"=>4,"T"=>9,"N"=>5,"F"=>5,"R"=>5}.freeze
  MAPS=%w[GINASIO_CYLLAGE CYLLAGE].freeze
  WINS=%w[glittering_flare_entrance glittering_flare_lower glittering_flare_pair].freeze
  PRIOR=%w[sycamore_won sycamore_partner r07_snorlax_result glittering_fossil].freeze
  SOURCE=[:BLUE_KALOS_GRANT,"Grant",0].freeze
  AUTHORED=[[:AMAURA,25,[:AURORABEAM,:ROCKTOMB,:THUNDERWAVE,:TAKEDOWN]],
            [:TYRUNT,25,[:ROCKTOMB,:BITE,:STOMP]]].freeze
  FAMILIES=[[:AMAURA,:AURORUS],[:TYRUNT,:TYRANTRUM]].freeze
  LOADED=[]
  OUTCOMES=[]

  def self.check(ok,msg); raise "Kalos Grant Windows QA: #{msg}" unless ok; end
  def self.at; [$game_map.map_id,$game_player.x,$game_player.y]; end
  def self.trace(s); File.open(@trace,"a") { |f| f.puts(s) }; end
  def self.mode; @mode; end

  module LoaderWitness
    def generate_foes(*args)
      stage=KalosGrantWindowsProof.mode
      return super unless stage
      KalosGrantWindowsProof.check(stage=="F","Grant attempted combat when blocked or already defeated")
      teams,_items,party,_starts=result=super
      identity=teams.map { |tr| [tr.trainer_type,tr.name,tr.version] }
      raw=party.compact.map { |p| [p.species,p.level,p.moves.map(&:id)] }
      LOADED<<[identity,raw]
      KalosGrantWindowsProof.trace("GRANT_NATIVE_TRAINER_LOAD #{LOADED.last.inspect}")
      KalosGrantWindowsProof.check(identity==[SOURCE] && raw.length==2 &&
        raw.each_with_index.all? { |mon,i| FAMILIES.fetch(i).include?(mon[0]) },
        "native trainer loader did not choose Grant's two families")
      result
    end
  end

  module SceneWitness
    def create_battle_scene
      scene=super
      stage=KalosGrantWindowsProof.mode
      return scene unless stage
      KalosGrantWindowsProof.check(stage=="F" && scene.is_a?(Battle::Scene) &&
        %i[pbUpdateSubstituteSprite pbAnimateSubstitute pbForceEndSpeech].all? { |m| scene.respond_to?(m,true) },
        "actual stock Decades battle scene missing")
      scene.extend(NativeInputs)
    end
  end

  module NativeInputs
    def pbStartBattle(battle)
      super
      @grant_foes=battle.pbParty(1).compact
      @grant_actions=0
      KalosGrantWindowsProof.trace("GRANT_LIVE_ENGINE #{@grant_foes.map { |p| [p.species,p.level,p.hp] }.inspect}")
      KalosGrantWindowsProof.check(battle.decision==0 && battle.singleBattle? && @grant_foes.length==2 &&
        @grant_foes.each_with_index.all? { |p,i| p.hp>0 && FAMILIES.fetch(i).include?(p.species) } &&
        $PokemonGlobal.partner.nil?,"wrong living native Grant team")
    end
    def pbCommandMenu(idx,*)
      KalosGrantWindowsProof.check(@battle.pbOwnedByPlayer?(idx),"automated command affects opponent")
      0
    end
    def pbDisplayPausedMessage(text,&block); pbDisplayMessage(text,false,&block); end
    def pbDisplayConfirmMessage(*); false; end
    def pbShowCommands(*); raise "Unmodeled native Grant battle UI"; end
    def pbFightMenu(idx,*)
      foe=@grant_foes.find { |p| p.hp>0 }
      pick=@battle.battlers[idx].moves.index { |m| m && m.id==:AURASPHERE }
      KalosGrantWindowsProof.check(foe && pick && (@grant_actions+=1)<=16 && yield(pick),"native fight command rejected")
    end
    def pbEndBattle(result)
      OUTCOMES<<[result,@battle.decision,@grant_actions,@grant_foes.map(&:hp)]
      KalosGrantWindowsProof.trace("GRANT_NATIVE_END #{OUTCOMES.last.inspect}")
      super
    end
  end

  def self.run
    work=File.realpath(ENV.fetch("RUNNER_TEMP"))
    root=File.realpath(ENV.fetch("KALOS_WINDOWS_GRANT_RESULT"))
    game=File.realpath(Dir.pwd)
    check(ENV.fetch("GITHUB_ACTIONS")=="true" && ENV.fetch("RUNNER_ENVIRONMENT")=="github-hosted" &&
      root==File.join(work,"Kalos-Windows-QA-result") && game==File.join(work,"Kalos-Windows-Stock") &&
      !defined?(BlueKalosGlittering) && !defined?(BlueRegions),"new standalone Windows QA only")
    @trace=File.join(root,"stages.txt")
    trace("STOCK_WINDOWS_BOOT_GAME_SETUP_COMPLETE")
    id_rows=File.readlines("Data/grant-windows-ids.txt",chomp:true).map do |line|
      key,id,*extra=line.split(",")
      check(key.match?(/\A[A-Z0-9_]+\z/) && id.match?(/\A[1-9][0-9]{0,2}\z/) && extra.empty?,"bad fixture alias")
      [key,Integer(id,10)]
    end
    ids=id_rows.to_h
    check(id_rows.length==2 && ids.keys.sort==%w[CYLLAGE GINASIO_CYLLAGE] && ids.values.uniq.length==2,
      "wrong minimal Windows gym footprint")
    rows=File.readlines("Data/grant-windows-steps.txt",chomp:true).map do |line|
      op,*row=line.split(",")
      check(row.length==ARITY[op],"malformed native itinerary")
      [op,row.map { |s| Integer(s,10) }]
    end
    acts=rows.reject { |op,_| %w[W T].include?(op) }
    check(COUNTS.all? { |op,count| rows.count { |r,_| r==op }==count } &&
      rows.select { |op,_| op=="T" }.map { |_,r| r[5] }==MAPS.map { |m| ids.fetch(m) } &&
      acts.map(&:first)==%w[N F R] && acts.all? { |_,r| r==[ids["GINASIO_CYLLAGE"],11,3,905,6] },
      "wrong actual Gym entrance, Grant event or return")
    %w[RegionsData.rb Regions.rb KalosOpeningStory.rb KalosPostViola.rb KalosCamphrier.rb
       KalosRouteSeven.rb KalosConnecting.rb KalosAmbrette.rb KalosGlittering.rb KalosCyllage.rb].each do |file|
      load File.join(game,"Data",file)
    end
    Game.start_new
    check(!Input.press?(Input::CTRL),"cannot bypass native battle or passability")
    $game_system.encounter_disabled=true
    check($PokemonGlobal.respond_to?(:blue_regions) && $PokemonGlobal.blue_regions.nil?,"stock new game was not fresh")
    state=$PokemonGlobal.blue_regions=BlueRegions.new_state("KALOS")
    flags=BlueKalosOpening.flags
    check(flags.empty? && !BlueKalosCyllage.coast_open? && !BlueKalosCyllage.battle_ready? &&
      !BlueKalosGlittering.ready?,"prior scope leaked an award or readiness")
    check(BlueRegions.award(state,"KALOS","BUG") && BlueKalosPostViola.r04_open?,"previous hosted BUG record rejected")
    flags.merge!("sycamore_won"=>true,"sycamore_partner"=>"BULBASAUR","r07_snorlax_result"=>"defeated")
    check(BlueKalosCamphrier.r05_open? && BlueKalosRouteSeven.bridge_open? &&
      BlueKalosCyllage.flags.equal?(flags),"previous authored route state did not reach Cyllage")
    WINS.each { |key| flags[key]=true }
    check(!BlueKalosCyllage.coast_open?,"Flare did not require the previous fossil result")
    flags["glittering_fossil"]="JAWFOSSIL"
    check(BlueKalosCyllage.coast_open? && !flags.key?("cyllage_grant_won") &&
      BlueRegions.local_achievements(state,"KALOS")==["BUG"] && !$bag.has?(:JAWFOSSIL),"wrong previous proven coastal state")
    trace("ONLY_PREVIOUSLY_PROVEN_COAST_CHECKPOINT_SEEDED")
    $player.party.clear
    lead=Pokemon.new(:LUCARIO,100)
    lead.learn_move(:AURASPHERE)
    $player.party<<lead
    check($PokemonGlobal.partner.nil? && $game_temp.battle_rules.empty? &&
      !BattleCreationHelperMethods.skip_battle?,"invalid native combat preflight")
    verify_stock_rock_tomb!
    %w[trainer_types trainers].each do |kind|
      paths=Dir.glob("PBS/#{kind}{,_*}.txt").select { |p| File.file?(p) && !File.symlink?(p) }.sort
      check(paths.include?("PBS/#{kind}.txt") && paths.include?("PBS/#{kind}_kalos_cyllage.txt"),"native Grant sources missing")
      Compiler.send("compile_#{kind}",*paths)
    end
    compiled=GameData::Trainer.get(*SOURCE).pokemon.map { |p| [p[:species],p[:level],p[:moves]] }
    check(compiled==AUTHORED,"wrong exact source-native team: #{compiled.inspect}")
    TrainerBattle.singleton_class.prepend(LoaderWitness)
    BattleCreationHelperMethods.singleton_class.prepend(SceneWitness)
    install_dialog_witness
    native_badges=$player.badges.dup
    marker=BlueKalosCyllage::READY_FILE
    check(!File.exist?(marker) && !File.symlink?(marker),"Grant readiness preseeded")
    $map_factory.setup(ids["CYLLAGE"])
    $game_player.moveto(24,7)
    scene,old=Scene_Map.new,$scene
    visited=0
    begin
      $scene=scene
      scene.send(:createSpritesets)
      rows.each do |op,row|
        check(at==row[0,3] && $player.badges==native_badges,"physical continuity or unrelated native badges changed")
        @mode=op
        case op
        when "W"
          @mode=nil
          walk(scene,*row)
        when "T"
          @mode=nil
          transfer(scene,row)
          trace("ENTER "+MAPS.fetch(visited))
          visited+=1
        when "N"
          native_action(scene,row)
          check(LOADED.empty? && OUTCOMES.empty? && !$bag.has?(:TM39) &&
            BlueRegions.local_achievements(state,"KALOS")==["BUG"] && !flags.key?("cyllage_grant_won"),
            "unready native Grant event bypassed his fight")
          trace("GRANT_NATIVE_EVENT_NO_BATTLE_BEFORE_DETACHED_SETUP")
        when "F"
          # Only this disposable copy, after exact authored native PBS load.
          File.open(marker,"wx") { |f| f.write(BlueKalosCyllage::READY_VALUE) }
          check(BlueKalosCyllage.battle_ready?,"correct authored roster not eligible for detached native test")
          native_battle_action(scene,row)
          verify_awards(state,flags)
          trace("REGIONAL_CLIFF_ONCE_NATIVE_ROCK_TOMB")
        when "R"
          before=BlueKalosCyllage.qa_messages.length
          native_action(scene,row)
          verify_awards(state,flags)
          check(BlueKalosCyllage.qa_messages.length==before+1,"repeat win did not use already-defeated dialogue")
          trace("NATIVE_REPEAT_GRANT_NO_REMATCH_NO_DUPLICATE")
        end
      end
    ensure
      @mode=nil
      File.delete(marker) if File.file?(marker) && !File.symlink?(marker)
      scene.send(:disposeSpritesets)
      $scene=old
    end
    check(visited==2 && at==[ids["CYLLAGE"],24,7] && !$bag.has?(:JAWFOSSIL) &&
      $player.badges==native_badges && $player.party==[lead] && $PokemonGlobal.partner.nil? &&
      $game_temp.battle_rules.empty? && !BlueKalosCyllage.battle_ready? &&
      flags.keys.sort==(PRIOR+WINS+%w[cyllage_grant_won cyllage_tm39_received]).sort,
      "wrong return, unrelated native progression or failed cleanup")
    File.write(File.join(root,"native-proof.txt"),MARKER)
  end

  def self.verify_stock_rock_tomb!
    item=GameData::Item.try_get(:TM39)
    check(item,"pinned stock reward ID TM39 is missing")
    move=GameData::Move.try_get(item.move) if item.move
    icon=GameData::Item.icon_filename(item.id)
    resolved=pbResolveBitmap(icon)
    qty=$bag.quantity(:TM39)
    trace("GRANT_STOCK_REWARD id=#{item.id.inspect} move=#{item.move.inspect} type=#{move&.type.inspect} "+
      "field_use=#{item.field_use.inspect} machine=#{item.is_machine?.inspect} tm=#{item.is_TM?.inspect} "+
      "tr=#{item.is_TR?.inspect} consumable=#{item.consumable.inspect} bag=#{qty} icon=#{icon.inspect} resolved=#{resolved.inspect}")
    check(qty==0,"reward must not be preloaded")
    check(item.id==:TM39 && item.move==:ROCKTOMB && move && move.id==:ROCKTOMB && move.type==:ROCK,
      "stock TM39 is not the authored Rock Tomb association")
    # The pinned Decades item is ID :TM39 with the native consumable TR
    # field behavior (5), not the reusable TM class (3). Do not change it.
    check(item.field_use==5 && item.is_machine? && item.is_TR? && !item.is_TM? && item.consumable==true,
      "stock TM39 machine classification drifted from the original compiled item")
    check(icon=="Graphics/Items/machine_tr_ROCK" && resolved,"missing original native Rock TR sprite")
  end

  def self.install_dialog_witness
    grant=BlueKalosCyllage
    original=grant.method(:pbReceiveItem)
    check(original.owner==Object,"original stock reward method unavailable")
    grant.singleton_class.attr_accessor :qa_messages,:qa_rewards
    grant.qa_messages=[]
    grant.qa_rewards=[]
    def grant.pbMessage(text,*); qa_messages<<text; nil; end
    grant.define_singleton_method(:pbReceiveItem) do |item,quantity=1|
      check=KalosGrantWindowsProof.method(:check)
      check.call(KalosGrantWindowsProof.mode=="F" && item==:TM39 && quantity==1 &&
        qa_rewards.empty? && $bag.quantity(:TM39)==0 && OUTCOMES.any?,
        "unexpected or repeated item delivery")
      result=original.call(item,quantity)
      qa_rewards<<[item,quantity,$bag.quantity(:TM39),result]
      result
    end
  end

  def self.verify_awards(state,flags)
    check(LOADED.length==1 && LOADED[0].first==[SOURCE] && OUTCOMES.length==1 && OUTCOMES[0][0,2]==[1,1] &&
      OUTCOMES[0][2]>=2 && OUTCOMES[0][3]==[0,0],"Grant victory is not a real two-foe native KO result")
    check(BlueRegions.local_achievements(state,"KALOS")==["BUG","CLIFF"] &&
      state["achievements"]["KALOS"].count("CLIFF")==1 && flags["cyllage_grant_won"]==true,
      "no exact regional one-time CLIFF award after victory")
    check(BlueKalosCyllage.qa_rewards==[[:TM39,1,1,true]] && $bag.quantity(:TM39)==1 &&
      flags["cyllage_tm39_received"]==true && $game_temp.battle_rules.empty?,"native Rock Tomb delivery, receipt or rules wrong")
  end

  def self.native_battle_action(scene,row)
    e=event(row,0)
    check(e.id==905 && e.name=="KALOS_LEADER_GRANT","not original Grant identity")
    $game_player.turn_generic(row[4])
    check($game_player.check_event_trigger_there([0]) && e.starting,"battle event did not start")
    due=System.uptime+150
    loop do
      frame(scene)
      break if !e.starting && !$game_system.map_interpreter.running?
      check(System.uptime<due,"Grant battle event did not settle")
    end
    check(at==row[0,3],"Grant battle unexpectedly transferred player")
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
  def self.native_action(scene,row)
    e=event(row,0)
    $game_player.turn_generic(row[4])
    check($game_player.check_event_trigger_there([0]) && e.starting,"native NPC action did not start")
    due=System.uptime+8
    loop do
      frame(scene)
      break if !e.starting && !$game_system.map_interpreter.running?
      check(System.uptime<due,"NPC action did not return")
    end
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
