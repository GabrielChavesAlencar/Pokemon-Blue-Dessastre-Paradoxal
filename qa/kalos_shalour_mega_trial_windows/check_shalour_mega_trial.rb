# Story loan only, genuine player-selected native form and terrace battle.
module KalosShalourMegaTrialWindowsProof
  MARKER="KALOS_WINDOWS_SHALOUR_MEGA_TRIAL_NATIVE_OK:NATIVE_MEGA_PLAYER_WIN_RING_ONCE_PARTY_RESTORED"
  COUNTS={"W"=>18,"N"=>1,"X"=>1,"F"=>1,"R"=>1}.freeze
  ARITY={"W"=>4,"N"=>5,"X"=>5,"F"=>5,"R"=>5}.freeze
  WINS=%w[glittering_flare_entrance glittering_flare_lower glittering_flare_pair].freeze
  PRIOR=%w[sycamore_won sycamore_partner r07_snorlax_result glittering_fossil].freeze

  def self.check(ok,msg); raise "Kalos Shalour Tower Mega Trial Windows QA: #{msg}" unless ok; end
  def self.at; [$game_map.map_id,$game_player.x,$game_player.y]; end
  def self.trace(s); File.open(@trace,"a") { |f| f.puts(s) }; end
  def self.mode; @mode; end

  SUCCESSOR=[:BLUE_KALOS_TOWER_SUCCESSOR,"Korrina",0].freeze
  LOADED=[]
  OUTCOMES=[]
  MEGAS=[]
  CONFIRMS=[]
  DELIVERIES=[]

  def self.original_party; @original_party; end
  def self.active_loan; @active_loan; end

  module FaultWitness
    class NativeTrialError < Exception; end
    def logonerr(&body)
      return super unless KalosShalourMegaTrialWindowsProof.mode=="F"
      super do
        begin
          body.call
        rescue StandardError=>e
          KalosShalourMegaTrialWindowsProof.trace("MEGA_TRIAL_ENGINE_ERROR #{e.class} #{e.message.to_s.dump}")
          raise NativeTrialError,"native Mega trial failed",cause:e
        end
      end
    end
  end

  module LoaderWitness
    def generate_foes(*args)
      return super unless KalosShalourMegaTrialWindowsProof.mode
      KalosShalourMegaTrialWindowsProof.check(KalosShalourMegaTrialWindowsProof.mode=="F",
        "native successor battle outside accepted trial")
      teams,_,party,_=result=super
      facts=party.compact.map { |mon| [mon.species,mon.level,mon.item_id,mon.ability_id,mon.moves.map(&:id)] }
      ids=teams.map { |trainer| [trainer.trainer_type,trainer.name,trainer.version] }
      KalosShalourMegaTrialWindowsProof.check(ids==[SUCCESSOR] &&
        facts==[[:LUCARIO,32,:LUCARIONITE,:STEADFAST,%i[SWORDSDANCE POWERUPPUNCH METALSOUND BONERUSH]]],
        "native original Korrina successor did not remain exact #{[ids,facts].inspect}")
      LOADED<<facts
      result
    end
  end

  module SceneWitness
    def create_battle_scene
      scene=super
      return scene unless KalosShalourMegaTrialWindowsProof.mode
      KalosShalourMegaTrialWindowsProof.check(KalosShalourMegaTrialWindowsProof.mode=="F" &&
        scene.is_a?(Battle::Scene),"real active native solo battle required")
      scene.extend(NativeInputs)
    end
  end

  module MegaWitness
    def pbMegaEvolve(index,*args)
      proof=KalosShalourMegaTrialWindowsProof
      battler=@battlers[index]
      before=$stats.mega_evolution_count
      proof.check(pbOwnedByPlayer?(index) && pbRegisteredMegaEvolution?(index) &&
        battler.pokemon.equal?(proof.active_loan) && battler.pokemon.form==0 && !battler.mega?,
        "stock engine invoked an unexpected or unrequested Mega")
      answer=super
      proof.check(battler.mega? && battler.pokemon.form==1 && battler.pokemon.item_id==:MEGAITE &&
        $stats.mega_evolution_count==before+1,"native Mega did not actually change form and stats")
      MEGAS<<[battler.pokemon.object_id,before,$stats.mega_evolution_count]
      proof.trace("MEGA_TRIAL_PLAYER_NATIVE_FORM1_STATS_PLUS_ONE")
      answer
    end
  end

  module NativeInputs
    def pbStartBattle(battle)
      super
      proof=KalosShalourMegaTrialWindowsProof
      @foe=battle.pbParty(1).compact.first
      @actions=0
      @selected_mega=false
      loan=proof.active_loan
      proof.check(battle.decision==0 && battle.singleBattle? &&
        battle.pbParty(0).compact==[loan] && $player.party==[loan] && !$player.party.equal?(proof.original_party) &&
        loan.species==:LUCARIO && loan.level==32 && loan.form==0 && loan.item_id==:MEGAITE &&
        loan.moves.map(&:id)==BlueKalosTowerMega::MOVES && loan.hp>0 &&
        battle.pbParty(1).compact==[@foe] && @foe.species==:LUCARIO && @foe.level==32 && @foe.hp>0 &&
        @foe.item_id==:LUCARIONITE && !@foe.hasMegaForm? && battle.pbHasMegaRing?(0) &&
        $PokemonGlobal.partner.nil?,"wrong native one-on-one or story-loan state")
      battle.extend(MegaWitness)
      proof.trace("MEGA_TRIAL_NATIVE_LUCARIO_32_VS_AUTHORED_LUCARIO_32")
    end
    def pbCommandMenu(index,*)
      KalosShalourMegaTrialWindowsProof.check(@battle.pbOwnedByPlayer?(index),"QA attempted opponent input")
      0
    end
    def pbDisplayPausedMessage(msg,&block); pbDisplayMessage(msg,false,&block); end
    def pbDisplayConfirmMessage(*); false; end
    def pbShowCommands(*); raise "unexpected stock battle UI during Mega trial"; end
    def pbFightMenu(index,special=nil)
      proof=KalosShalourMegaTrialWindowsProof
      proof.check(@battle.pbOwnedByPlayer?(index),"QA attempted opponent fight choice")
      if !@selected_mega
        proof.check(special==:mega && @battle.pbCanMegaEvolve?(index) &&
          !@battle.pbRegisteredMegaEvolution?(index),"stock fight menu has no genuine player Mega choice")
        answer=yield(:mega)
        proof.check(answer==false && @battle.pbRegisteredMegaEvolution?(index),
          "native fight callback did not register Mega")
        @selected_mega=true
        proof.trace("MEGA_TRIAL_NATIVE_MENU_TOKEN_ACCEPTED")
      end
      foes=@battle.allOtherSideBattlers(index)
      proof.check(foes.length==1 && foes.first.pokemon.equal?(@foe) && @foe.hp>0,"wrong live native target")
      pick=@battle.battlers[index].moves.index { |m| m && m.id==:BONERUSH && m.pp>0 }
      ground=GameData::Move.get(:BONERUSH).type
      proof.check(pick && Effectiveness.calculate(ground,*foes.first.pbTypes(true))>0 &&
        (@actions+=1)<=14,"native authored move not usable")
      proof.check(yield(pick),"native move was rejected")
      true
    end
    def pbEndBattle(result)
      proof=KalosShalourMegaTrialWindowsProof
      OUTCOMES<<[result,@battle.decision,@actions,@foe.hp,proof.active_loan.object_id,@selected_mega]
      proof.trace("MEGA_TRIAL_REAL_NATIVE_OUTCOME #{OUTCOMES.last.inspect}")
      super
    end
  end

  def self.bag_state
    stock={}
    GameData::Item.each do |entry|
      qty=$bag.quantity(entry.id)
      stock[entry.id]=qty if qty>0
    end
    stock
  end

  def self.run
    work=File.realpath(ENV.fetch("RUNNER_TEMP"))
    root=File.realpath(ENV.fetch("KALOS_WINDOWS_SHALOUR_MEGA_TRIAL_RESULT"))
    game=File.realpath(Dir.pwd)
    check(ENV.fetch("GITHUB_ACTIONS")=="true" && ENV.fetch("RUNNER_ENVIRONMENT")=="github-hosted" &&
      root==File.join(work,"Kalos-Windows-QA-result") && game==File.join(work,"Kalos-Windows-Stock") &&
      !defined?(BlueKalosTowerMega) && !defined?(BlueRegions),"new standalone Windows QA only")
    @trace=File.join(root,"stages.txt")
    trace("STOCK_WINDOWS_BOOT_GAME_SETUP_COMPLETE")
    id_rows=File.readlines("Data/shalour-mega-trial-windows-ids.txt",chomp:true).map do |line|
      key,id,*extra=line.split(",")
      check(key.match?(/\A[A-Z0-9_]+\z/) && id.match?(/\A[1-9][0-9]{0,2}\z/) && extra.empty?,"bad fixture alias")
      [key,Integer(id,10)]
    end
    ids=id_rows.to_h
    check(id_rows.length==1 && ids.keys==%w[TORRE_MESTRA_TERRACO],
      "not exactly one authored terrace map")
    terrace=ids.fetch("TORRE_MESTRA_TERRACO")
    rows=File.readlines("Data/shalour-mega-trial-windows-steps.txt",chomp:true).map do |line|
      op,*row=line.split(",")
      check(row.length==ARITY[op],"malformed native itinerary")
      [op,row.map { |s| Integer(s,10) }]
    end
    e=[terrace,12,6,1801,8]
    check(rows.reject { |op,_| op=="W" }==[["N",e],["X",e],["F",e],["R",e]] &&
      COUNTS.all? { |op,n| rows.count { |k,_| k==op }==n },"wrong original terrace approach")
    %w[RegionsData.rb Regions.rb KalosOpeningStory.rb KalosPostViola.rb KalosCamphrier.rb
       KalosRouteSeven.rb KalosConnecting.rb KalosAmbrette.rb KalosGlittering.rb
       KalosCyllage.rb KalosCyllageField.rb KalosGeosenge.rb KalosReflection.rb
       KalosShalourGym.rb KalosShalourTower.rb KalosTowerMega.rb].each { |file| load File.join(game,"Data",file) }
    source=BlueKalosTowerMega
    tower=BlueKalosShalourTower
    gym=BlueKalosShalourGym
    source.singleton_class.attr_accessor :qa_messages
    source.qa_messages=[]
    def source.pbMessage(text,*); qa_messages<<text; nil; end
    Game.start_new
    check(!Input.press?(Input::CTRL),"cannot bypass native passability")
    $game_system.encounter_disabled=true
    check($PokemonGlobal.blue_regions.nil?,"region already initialized")
    state=$PokemonGlobal.blue_regions=BlueRegions.new_state("KALOS")
    flags=BlueKalosOpening.flags
    check(flags.empty? && !source.ready? && !source.stairs_open?,"invalid fresh native prestate")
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
    rival=tower::RIVAL_WIN
    winner="shalour_korrina_won"
    check(source.flags.equal?(flags) && !flags.key?(rival) && !flags.key?(winner) &&
      !source.ready? && !source.stairs_open? && !source.tutorial_complete?,
      "prior cave route altered Tower upper state")
    flags[rival]=true # Prior native Council result (46711291760).
    gym::TRAINERS.values.each { |row| flags[row[2]]=true } # Prior native rink results (46717507160).
    flags[winner]=true # Prior native Korrina Gym result (46720684993).
    check(BlueRegions.award(state,"KALOS","RUMBLE") && gym.arena_open? &&
      source.stairs_open? && !source.ready? && !source.tutorial_complete? &&
      BlueRegions.local_achievements(state,"KALOS")==["BUG","CLIFF","RUMBLE"],
      "previous real prereqs didn't restore only true terrace access")
    trace("MEGA_STOCK_ONLY_PRIOR_PROVEN_RUMBLE_RIVAL_AND_GYM")
    %w[trainer_types trainers].each do |kind|
      paths=Dir.glob("PBS/#{kind}{,_*}.txt").select { |p| File.file?(p) && !File.symlink?(p) }.sort
      check(paths.include?("PBS/#{kind}.txt") && paths.include?("PBS/#{kind}_kalos_tower_mega.txt"),
        "exact native successor roster file missing")
      Compiler.send("compile_#{kind}",*paths)
    end
    successor=GameData::Trainer.get(:BLUE_KALOS_TOWER_SUCCESSOR,"Korrina",0)
    exact=successor.pokemon.map { |m| m.values_at(:species,:level,:gender,:ability,:item,:moves) }
    check(successor.items==[:MEGARING] &&
      exact==[[:LUCARIO,32,0,:STEADFAST,:LUCARIONITE,%i[SWORDSDANCE POWERUPPUNCH METALSOUND BONERUSH]]] &&
      !GameData::Trainer.exists?(:BLUE_KALOS_SHALOUR_LEADER,"Korrina",0),
      "wrong successor roster or mixed Gym leader source #{exact.inspect}")
    check(GameData::Species.get_species_form(:LUCARIO,1).mega_stone==:MEGAITE &&
      GameData::Species.get_species_form(:LUCARIO,2).mega_stone==:MEGAITEZ &&
      GameData::Item.get(:MEGARING).has_flag?("MegaRing") &&
      GameData::Item.get(:MEGAITE).has_flag?("MegaStone") && GameData::Item.get(:LUCARIONITE).has_flag?("MegaStone"),
      "actual pinned stock ring/stones/form contract drift")
    check(source.loan($player).nil?,"original LUCARIONITE stock baseline no longer incompatible")
    check(!$bag.has?(:MEGARING) && !$bag.has?(:LUCARIONITE) && !$bag.has?(:MEGAITE) &&
      !$bag.has?(:TM47) && $stats.respond_to?(:mega_evolution_count),"invalid starting trial inventory or stock stats")
    badge_bits=$player.badges.dup
    mega_initial=$stats.mega_evolution_count
    achievements=Marshal.dump(state["achievements"])
    flag_before=flags.keys
    bag_before=bag_state
    ring_expected=bag_before.merge(MEGARING:1)
    @original_party=$player.party
    @original_party<<Pokemon.new(:PIKACHU,10)
    @original_party.first.item=:ORANBERRY # Distinct existing held item guards against equipment leakage.
    party_before=Marshal.dump(@original_party)
    original=source.method(:korrina)
    loan_method=source.method(:loan)
    offer=source.method(:offer_lucario)
    native_receive=source.method(:pbReceiveItem)
    trial=source.method(:trial)
    check(native_receive.owner==Object && $player.party.equal?(@original_party),"native receipt or owner drift")
    source.define_singleton_method(:pbReceiveItem) do |id,amount=1|
      proof=KalosShalourMegaTrialWindowsProof
      proof.check(proof.mode=="X" && id==:MEGARING && amount==1 && DELIVERIES.empty? &&
        $bag.quantity(:MEGARING)==0 && !flags.key?("tower_ring_received") &&
        !flags.key?(source::TRIAL_WIN) && LOADED.empty? && source.stairs_open?,
        "unexpected ring/reward before guarded trial dialogue")
      answer=native_receive.call(id,amount)
      DELIVERIES<<[id,amount,$bag.quantity(id),answer]
      answer
    end
    source.define_singleton_method(:pbConfirmMessage) do |msg,*|
      stage=KalosShalourMegaTrialWindowsProof.mode
      if msg==_INTL("Começar o duelo de Mega Evolução?")
        KalosShalourMegaTrialWindowsProof.check(%w[X F].include?(stage),"unexpected trial confirmation")
        CONFIRMS<<[stage,:duel]
        stage=="F"
      elsif msg==_INTL("Korrina: Quer levar este Lucario com você?")
        KalosShalourMegaTrialWindowsProof.check(%w[F R].include?(stage) && source.tutorial_complete?,
          "gift offered before actual trial result")
        CONFIRMS<<[stage,:gift_declined]
        false
      else
        raise "unexpected native terrace question: #{msg.inspect}"
      end
    end
    proofs=[]
    source.define_singleton_method(:trial) do |trainer,loan|
      proof=KalosShalourMegaTrialWindowsProof
      before=$stats.mega_evolution_count
      proof.check(proof.mode=="F" && trainer.equal?($player) &&
        trainer.party.equal?(proof.original_party) && Marshal.dump(trainer.party)==party_before &&
        loan.species==:LUCARIO && loan.level==32 && loan.item_id==:MEGAITE &&
        loan.form==0 && loan.moves.map(&:id)==source::MOVES && !loan.shiny?,
        "wrong original team/held stone or detached loan scope")
      proof.instance_variable_set(:@active_loan,loan)
      begin
        answer=trial.call(trainer,loan)
        proofs<<[loan.object_id,before,$stats.mega_evolution_count,answer]
        answer
      ensure
        proof.check(trainer.party.equal?(proof.original_party) && Marshal.dump(trainer.party)==party_before &&
          !trainer.party.any? { |mon| mon.equal?(loan) } && $game_temp.battle_rules.empty? &&
          proof.bag_state==ring_expected,"native trial did not restore original party, held item or rules")
        proof.instance_variable_set(:@active_loan,nil)
      end
    end
    PBDebug.singleton_class.prepend(FaultWitness)
    TrainerBattle.singleton_class.prepend(LoaderWitness)
    BattleCreationHelperMethods.singleton_class.prepend(SceneWitness)
    marker=source::READY_FILE
    check(!File.exist?(marker) && !File.symlink?(marker),"detached readiness preseeded")
    $map_factory.setup(terrace)
    $game_player.moveto(12,15)
    scene,old=Scene_Map.new,$scene
    begin
      load File.join(game,"Data","shalour-mega-trial-candidate.rb")
      check(source.method(:korrina).source_location.first.end_with?("shalour-mega-trial-candidate.rb") &&
        source.method(:loan).source_location==loan_method.source_location &&
        source.method(:offer_lucario).source_location==offer.source_location && source.loan($player).nil?,
        "candidate changed original general loan or optional gift method")
      $scene=scene
      scene.send(:createSpritesets)
      rows.each do |op,row|
        check(at==row[0,3] && $player.badges==badge_bits && source.stairs_open? &&
          $player.party.equal?(@original_party) && Marshal.dump(@original_party)==party_before &&
          $PokemonGlobal.partner.nil? && $game_temp.battle_rules.empty? && !flags.key?("tower_lucario_received") &&
          !flags.key?("tower_tm47_received"),"unrelated route, party or giveaway state changed")
        @mode=op
        case op
        when "W"
          walk(scene,*row)
        when "N"
          check(!source.ready?,"native test starts unready")
          native_action(scene,row)
          check(LOADED.empty? && CONFIRMS.empty? && DELIVERIES.empty? && bag_state==bag_before &&
            $stats.mega_evolution_count==mega_initial && !flags.key?(source::TRIAL_WIN),"unready candidate granted progress")
          File.open(marker,"wx") { |file| file.write(source::READY_VALUE) }
          check(source.ready? && source.stairs_open? && bag_state==bag_before &&
            !flags.key?("tower_ring_received"),"technical eligibility granted story item before interaction")
        when "X"
          native_action(scene,row)
          check(CONFIRMS==[["X",:duel]] && DELIVERIES==[[:MEGARING,1,1,true]] &&
            bag_state==ring_expected && flags["tower_ring_received"]==true &&
            $stats.mega_evolution_count==mega_initial && LOADED.empty? && OUTCOMES.empty? && !source.tutorial_complete?,
            "declining the real trial must leave only a single original native ring")
          trace("MEGA_TRIAL_NATIVE_RING_ONCE_DECLINE_NO_BATTLE_OR_EVOLUTION")
        when "F"
          # Native RNG can yield an actual loss. Allow a bounded second natural
          # attempt; never set HP, stats, any form, battle decision, or reward.
          2.times do |attempt|
            before=proofs.length
            native_action(scene,row,125)
            check(proofs.length==before+1 && LOADED.length==proofs.length &&
              OUTCOMES.length==proofs.length && MEGAS.length==proofs.length &&
              $stats.mega_evolution_count==mega_initial+proofs.length,
              "one actual stock Mega and one outcome per accepted attempt required")
            last=OUTCOMES.last
            observed=proofs.last
            check(last[2]>0 && last[4]==observed[0] && last[5]==true &&
              MEGAS.last[0]==observed[0],"trial lost actual menu/loan witness")
            if source.tutorial_complete?
              check(last[0,2]==[1,1] && last[3]==0 && observed[3]==true &&
                flags[source::TRIAL_WIN]==true && CONFIRMS.last==["F",:gift_declined] &&
                DELIVERIES==[[:MEGARING,1,1,true]] && bag_state==ring_expected,
                "trial completion did not follow actual KO plus native Mega")
              trace("MEGA_TRIAL_NATIVE_PLAYER_VICTORY_PENDING_OPTIONAL_GIFT_DECLINED")
              break
            end
            check(last[0,2]==[2,2] && observed[3]==false && !flags.key?(source::TRIAL_WIN) &&
              CONFIRMS.last==["F",:duel],"non-winning trial violated original state")
            trace("MEGA_TRIAL_NATIVE_LOSS_CAN_RETRY_NO_TRIAL_RECEIPT attempt=#{attempt+1}")
          end
          check(source.tutorial_complete?,"bounded real trial attempts did not defeat Korrina")
        when "R"
          count=OUTCOMES.length
          native_action(scene,row)
          check(OUTCOMES.length==count && LOADED.length==count && CONFIRMS.last==["R",:gift_declined] &&
            DELIVERIES==[[:MEGARING,1,1,true]] && source.tutorial_complete? &&
            bag_state==ring_expected && !flags.key?("tower_lucario_received"),"repeat reopened battle or granted gift")
          trace("MEGA_TRIAL_NATIVE_REPEAT_NO_RING_DUPLICATE_NO_BATTLE_NO_GIFT")
        end
      end
    ensure
      @mode=nil
      @active_loan=nil
      File.delete(marker) if File.file?(marker) && !File.symlink?(marker)
      source.define_singleton_method(:korrina,original)
      source.singleton_class.remove_method(:shalour_detached_trial_loan) if
        source.singleton_class.private_method_defined?(:shalour_detached_trial_loan)
      source.define_singleton_method(:trial,trial)
      source.singleton_class.remove_method(:pbReceiveItem)
      source.singleton_class.remove_method(:pbConfirmMessage)
      scene.send(:disposeSpritesets)
      $scene=old
    end
    check(at==[terrace,12,15] && !source.ready? && source.tutorial_complete? &&
      $player.party.equal?(@original_party) && Marshal.dump($player.party)==party_before &&
      !flags.key?("tower_lucario_received") && !flags.key?("tower_tm47_received") &&
      flags.keys.sort==(flag_before+["tower_ring_received",source::TRIAL_WIN]).sort &&
      Marshal.dump(state["achievements"])==achievements && bag_state==ring_expected &&
      source.method(:korrina).source_location==original.source_location &&
      source.method(:loan).source_location==loan_method.source_location &&
      !source.singleton_class.private_method_defined?(:shalour_detached_trial_loan) &&
      $stats.mega_evolution_count==mega_initial+MEGAS.length,"wrong return, rollback or unproven optional award")
    trace("MEGA_TRIAL_ORIGINAL_PARTY_HELD_ITEMS_RULES_AND_CALLBACK_RESTORED")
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
    check(e.name=="KALOS_MEGA_KORRINA","wrong original terrace successor event")
    $game_player.turn_generic(row[4])
    check($game_player.check_event_trigger_there([0]) && e.starting,"original successor event did not start")
    due=System.uptime+seconds
    loop do
      frame(scene)
      break if !e.starting && !$game_system.map_interpreter.running?
      check(System.uptime<due,"original successor action did not settle")
    end
    check(at==row[0,3],"original successor unexpectedly moved player")
  end
end
