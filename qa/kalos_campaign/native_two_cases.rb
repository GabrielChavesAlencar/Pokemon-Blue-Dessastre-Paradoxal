# Detached Windows QA. The current Factory script is read unchanged.
module KalosLaverreFactoryScientistsWindowsProof
  MARKER="KALOS_FACTORY_NATIVE_QA_PROVISIONAL_BACK_CASE_OK".freeze
  COUNTS={"T"=>4,"O"=>1,"C"=>1,"B"=>1,"R"=>1,"Q"=>1}.freeze
  RUNTIME_CANDIDATE="Data/KalosBallFactoryPairCandidate.rb"
  KEYS=%w[FABRICA_POKEBOLAS_PATIO FABRICA_POKEBOLAS_PRODUCAO FABRICA_POKEBOLAS_COMANDO].freeze
  def self.check(ok,msg); raise "Kalos Laverre Factory Scientists QA: #{msg}" unless ok; end
  def self.at; [$game_map.map_id,$game_player.x,$game_player.y]; end
  def self.trace(s); File.open(@trace,"a") { |f| f.puts(s) }; end
  EXPECTED_KEYS={ "B"=>:celosia }.freeze
  ATTACKS={MANECTRIC: :EARTHPOWER, LIEPARD: :AURASPHERE}.freeze
  CASE=ENV.fetch("KALOS_FACTORY_QA_CASE").freeze
  raise "Unapproved Factory variant" unless %w[serena-win calem-defeat].include?(CASE)
  WIN=(CASE=="serena-win")
  PLAYER_ID=WIN ? 1 : 2
  PLAYER_TYPE=WIN ? :PLAYER_TRAINER_FRLG_Red : :PLAYER_TRAINER_FRLG_Leaf
  LEAD=WIN ? ["Mewtwo",:MEWTWO,100] : ["Magikarp",:MAGIKARP,5]
  ALLY=(WIN ? [:BLUE_KALOS_FACTORY_ALLY_F,"Serena",0] : [:BLUE_KALOS_FACTORY_ALLY_M,"Calem",0]).freeze
  ALLY_TEAM=[[:MEOWSTIC,37,WIN ? 1 : 0],[:ABSOL,37,0],[:DELPHOX,39,0]].freeze
  BACK_SHA={
    "BLUE_KALOS_FACTORY_ALLY_M_back.png"=>"9f5e0fa8b6c02b059085b1d75af994cf8f875c9c4f25c33b57f322dd28e7499c",
    "BLUE_KALOS_FACTORY_ALLY_F_back.png"=>"27ff930d33e9a4ee8a099276906b1cda84dc7e88fa2e3850730d1fc9df559981"
  }.freeze
  def self.proof_marker
    "#{MARKER} case=#{CASE} partner=#{ALLY[1]} outcome=#{WIN ? 1 : 2} return_legs=4 no_save=1 released=0"
  end
  REGISTRATIONS=[]
  SEND_OUTS=[]
  INTRO_ACKS=[]
  LOADED=[]; OUTCOMES=[]; PAYOUT_MESSAGES=[]

  def self.mode; @mode; end
  def self.expected; @expected.fetch(@mode); end
  def self.completed; @completed; end
  # Stock mkxp-z can load Digest while omitting Digest::SHA256. Keep this
  # disposable verifier self-contained; it is never part of the game script.
  module FactoryQA_SHA256
    MASK = 0xffffffff
    STATE = %w[6a09e667 bb67ae85 3c6ef372 a54ff53a 510e527f 9b05688c 1f83d9ab 5be0cd19].map { |h| h.to_i(16) }.freeze
    ROUND = %w[
      428a2f98 71374491 b5c0fbcf e9b5dba5 3956c25b 59f111f1 923f82a4 ab1c5ed5
      d807aa98 12835b01 243185be 550c7dc3 72be5d74 80deb1fe 9bdc06a7 c19bf174
      e49b69c1 efbe4786 0fc19dc6 240ca1cc 2de92c6f 4a7484aa 5cb0a9dc 76f988da
      983e5152 a831c66d b00327c8 bf597fc7 c6e00bf3 d5a79147 06ca6351 14292967
      27b70a85 2e1b2138 4d2c6dfc 53380d13 650a7354 766a0abb 81c2c92e 92722c85
      a2bfe8a1 a81a664b c24b8b70 c76c51a3 d192e819 d6990624 f40e3585 106aa070
      19a4c116 1e376c08 2748774c 34b0bcb5 391c0cb3 4ed8aa4a 5b9cca4f 682e6ff3
      748f82ee 78a5636f 84c87814 8cc70208 90befffa a4506ceb bef9a3f7 c67178f2
    ].map { |h| h.to_i(16) }.freeze
    VECTORS = {
      ""=>"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
      "abc"=>"ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad",
      "abcdbcdecdefdefgefghfghighijhijkijkljklmklmnlmnomnopnopq"=>
        "248d6a61d20638b8e5c026930c3e6039a33ce45964ff2167f6ecedd419db06c1"
    }.freeze

    def self.ror(x,n)
      (x >> n) | ((x << (32 - n)) & MASK)
    end

    def self.hexdigest(raw)
      count=raw.bytesize
      raise "Invalid QA SHA-256 input" if count>=8*1024*1024
      message=raw.b + "\x80".b + ("\0" * ((55 - count) % 64)) + [0,count*8].pack("N2")
      state=STATE.dup
      0.step(message.bytesize-1,64) do |offset|
        words=message.byteslice(offset,64).unpack("N16")
        16.upto(63) do |i|
          x,y=words[i-15],words[i-2]
          s0=ror(x,7)^ror(x,18)^(x>>3)
          s1=ror(y,17)^ror(y,19)^(y>>10)
          words[i]=(words[i-16]+s0+words[i-7]+s1)&MASK
        end
        a,b,c,d,e,f,g,h=state
        ROUND.each_with_index do |constant,i|
          s1=ror(e,6)^ror(e,11)^ror(e,25)
          choice=(e&f)^((~e)&g)
          t1=(h+s1+choice+constant+words[i])&MASK
          s0=ror(a,2)^ror(a,13)^ror(a,22)
          majority=(a&b)^(a&c)^(b&c)
          t2=(s0+majority)&MASK
          a,b,c,d,e,f,g,h=(t1+t2)&MASK,a,b,c,(d+t1)&MASK,e,f,g
        end
        state=state.zip([a,b,c,d,e,f,g,h]).map { |x,y| (x+y)&MASK }
      end
      state.pack("N8").unpack1("H*")
    end

    def self.verified?
      VECTORS.all? { |raw,expected| hexdigest(raw)==expected }
    end
  end

  def self.stage_backs!(root)
    check(FactoryQA_SHA256.verified?,"SHA-256 known-answer vectors failed")
    pending=BACK_SHA.to_h do |name,sha|
      src=File.join(root,"verified-back-inputs",name)
      dest="Graphics/Trainers/#{name}"
      check(!File.exist?(dest) && !File.symlink?(dest) && File.file?(src) && !File.symlink?(src),"provisional back collision")
      check(File.size(src)<8*1024*1024,"provisional bitmap exceeded expected bound")
      raw=File.binread(src)
      check(FactoryQA_SHA256.hexdigest(raw)==sha,"unverified bitmap")
      [dest,raw]
    end
    pending.each { |dest,raw| File.open(dest,"wbx") { |f| f.write(raw) } }
  end

  module NoSave
    def save_to_file(*args)
      raise "Factory QA must not save"
    end
  end
  def self.battle_action?; EXPECTED_KEYS.key?(@mode); end
  def self.identity; @identity.fetch(@mode); end
  def self.party_rows(foes)
    foes.map { |p| [p.species,p.level,p.form,p.ability_id,p.moves.map(&:id)] }
  end

  # Native PBDebug.logonerr catches StandardError inside battle turns and
  # opens a blocking exception dialog. QA must report that fault, not turn a
  # crash into a victory or keep an unattended modal up until runner timeout.
  class NativeBattleFault < Exception; end

  module FaultWitness
    def logonerr(&body)
      return super unless KalosLaverreFactoryScientistsWindowsProof.battle_action?
      super do
        begin
          body.call
        rescue StandardError => error
          KalosLaverreFactoryScientistsWindowsProof.trace("LAVERRE_FACTORY_SCIENTISTS_ENGINE_ERROR #{error.class} #{error.message.to_s.dump}")
          raise NativeBattleFault, "native factory scientists battle error", cause: error
        end
      end
    end
  end

  module LoaderWitness
    def generate_foes(*args)
      stage=KalosLaverreFactoryScientistsWindowsProof.mode
      return super unless stage
      KalosLaverreFactoryScientistsWindowsProof.check(KalosLaverreFactoryScientistsWindowsProof.battle_action? && LOADED.length==KalosLaverreFactoryScientistsWindowsProof.completed,"unexpected or repeated factory scientists fight")
      teams,_items,party,_starts=result=super
      identity=teams.map { |tr| [tr.trainer_type,tr.name,tr.version] }
      raw=KalosLaverreFactoryScientistsWindowsProof.party_rows(party.compact)
      LOADED<<[identity,raw]
      KalosLaverreFactoryScientistsWindowsProof.trace("LAVERRE_FACTORY_SCIENTISTS_NATIVE_LOAD #{LOADED.last.inspect}")
      KalosLaverreFactoryScientistsWindowsProof.check(identity==KalosLaverreFactoryScientistsWindowsProof.identity && raw==KalosLaverreFactoryScientistsWindowsProof.expected,
        "native loader did not select exact authored factory scientists party")
      result
    end
  end

  module SceneWitness
    def create_battle_scene
      scene=super
      stage=KalosLaverreFactoryScientistsWindowsProof.mode
      return scene unless stage
      KalosLaverreFactoryScientistsWindowsProof.check(KalosLaverreFactoryScientistsWindowsProof.battle_action? && scene.is_a?(Battle::Scene) &&
        %i[pbUpdateSubstituteSprite pbAnimateSubstitute pbForceEndSpeech].all? { |m| scene.respond_to?(m,true) },
        "actual stock battle scene missing")
      scene.extend(NativeInputs)
    end
  end

  # The stock non-single command phase opens even :User/0 target boxes.
  # Confirm its real cursor once from the stock selector, never choose a foe
  # for Splash or write a battle choice/turn/outcome from the QA harness.
  CALEM_TARGETS=[]
  def self.with_calem_splash_confirm
    check(!WIN && @calem_cursor.nil?,"unexpected/nested native target input")
    @calem_cursor={deadline:System.uptime+8,used:false}
    begin
      index=yield
      check(@calem_cursor[:used],"native Splash target did not consume Use")
      index
    ensure
      @calem_cursor=nil
    end
  end
  def self.check_calem_target_deadline!
    check(System.uptime<@calem_cursor[:deadline],"native Splash target not confirmable") if @calem_cursor
  end
  def self.confirm_calem_splash?
    return false if !@calem_cursor || @calem_cursor[:used]
    check_calem_target_deadline!
    @calem_cursor[:used]=true
  end
  module NativeTargetInput
    def trigger?(key)
      if key==Input::USE && caller_locations(1,1).first&.base_label=="pbChooseTarget" &&
         KalosLaverreFactoryScientistsWindowsProof.confirm_calem_splash?
        return true
      end
      super
    end
  end

  module NativeInputs
    def pbStartBattle(battle)
      super
      @foes=battle.pbParty(1).compact
      @actions=0
      reg=$PokemonGlobal.partner
      allies=battle.allSameSideBattlers(0).reject { |b| battle.pbOwnedByPlayer?(b.index) }
      names=allies.map { |b| [b.index,b.species] }
      KalosLaverreFactoryScientistsWindowsProof.trace("LAVERRE_FACTORY_SCIENTISTS_LIVE #{@foes.map { |p| [p.species,p.level,p.hp] }.inspect} ALLY #{names.inspect}")
      KalosLaverreFactoryScientistsWindowsProof.check(battle.decision==0 && !battle.singleBattle? &&
        [battle.pbSideSize(0),battle.pbSideSize(1)]==[2,2] &&
        KalosLaverreFactoryScientistsWindowsProof.party_rows(@foes)==KalosLaverreFactoryScientistsWindowsProof.expected &&
        @foes.length==2 && @foes.all? { |p| p.hp>0 && !p.mega? } &&
        reg && reg.length==5 && reg[0,2]==ALLY[0,2] &&
        BlueKalosBallFactory.ally_registration?(reg,ALLY) &&
        reg[3].map { |p| [p.species,p.level,p.form] }==ALLY_TEAM &&
        reg[3].first.gender==(WIN ? 1 : 0) && allies.length==1 && allies.first.species==:MEOWSTIC &&
        reg[3].any? { |p| p.equal?(allies.first.pokemon) } &&
        battle.allOtherSideBattlers(0).length==2 && !battle.pbHasMegaRing?(0) && !battle.pbHasMegaRing?(1),
        "wrong living native double roster, player ownership or authored Serena partner")
      REGISTRATIONS << [reg[0,2],reg.length,names]
    end
    def pbCommandMenu(idx,*)
      KalosLaverreFactoryScientistsWindowsProof.check(@battle.pbOwnedByPlayer?(idx),"automated command affects opponent")
      KalosLaverreFactoryScientistsWindowsProof.trace("LAVERRE_FACTORY_SCIENTISTS_NATIVE_COMMAND idx=#{idx}")
      0
    end
    def pbSendOutBattlers(send_outs,*args)
      KalosLaverreFactoryScientistsWindowsProof.trace("LAVERRE_FACTORY_SCIENTISTS_SEND_OUT_START #{send_outs.map { |i,mon| [i,mon.species] }.inspect}")
      answer=super
      SEND_OUTS << send_outs.map { |i,mon| [i,mon.species] }
      KalosLaverreFactoryScientistsWindowsProof.trace("LAVERRE_FACTORY_SCIENTISTS_SEND_OUT_DONE")
      answer
    end
    # Stock auto-close does not run until the real Window_AdvancedTextPokemon
    # finishes printing. A wrapped page keeps it busy until Use/Back resumes it.
    # Acknowledge only actual pauses of this scene's current native message.
    def pbUpdate(cw=nil)
      result=super
      KalosLaverreFactoryScientistsWindowsProof.check_calem_target_deadline! unless WIN
      scope=@qa_message_scope
      return result unless scope && cw && cw.equal?(scope.fetch(:window))
      KalosLaverreFactoryScientistsWindowsProof.check(System.uptime<scope.fetch(:deadline),
        "native battle message failed to finish inside its page budget: #{scope.fetch(:text).dump}")
      return result unless cw.pausing?
      scope[:ack]+=1
      KalosLaverreFactoryScientistsWindowsProof.check(scope.fetch(:ack)<=4 && cw.busy?,
        "invalid or repeated native battle message page pause")
      position=cw.position
      pbPlayDecisionSE
      cw.resume
      KalosLaverreFactoryScientistsWindowsProof.check(!cw.pausing?,"native battle message pause did not resume")
      KalosLaverreFactoryScientistsWindowsProof.trace("LAVERRE_FACTORY_SCIENTISTS_PAGE_ACK #{scope.fetch(:ack)} pos=#{position}")
      result
    end
    def pbDisplayMessage(text,*args,&block)
      KalosLaverreFactoryScientistsWindowsProof.trace("LAVERRE_FACTORY_SCIENTISTS_MESSAGE_START #{text.to_s.dump}")
      PAYOUT_MESSAGES<<text if text.start_with?("You got $", "You picked up $")
      prior=@qa_message_scope
      window=@sprites.fetch("messageWindow")
      KalosLaverreFactoryScientistsWindowsProof.check(prior.nil? && window.is_a?(Window_AdvancedTextPokemon) &&
        %i[pausing? busy? position resume].all? { |method| window.respond_to?(method) },
        "unexpected native battle message window or nested scope")
      scope={window:window,text:text,deadline:System.uptime+18,ack:0}
      @qa_message_scope=scope
      answer=super
      if text.include?("#{ALLY[1]} sent out Meowstic!") && text.include?("Go! #{LEAD[0]}!")
        INTRO_ACKS << scope.fetch(:ack)
        KalosLaverreFactoryScientistsWindowsProof.trace("LAVERRE_FACTORY_SCIENTISTS_PLAYER_INTRO_DONE page_acks=#{scope.fetch(:ack)}")
      end
      KalosLaverreFactoryScientistsWindowsProof.trace("LAVERRE_FACTORY_SCIENTISTS_MESSAGE_DONE")
      answer
    ensure
      @qa_message_scope=prior
    end
    def pbDisplayPausedMessage(text,&block); pbDisplayMessage(text,false,&block); end
    def pbDisplayConfirmMessage(*); false; end
    def pbShowCommands(*); raise "Unmodeled native factory scientists battle UI"; end
    def pbChooseTarget(idx,target_data,*args)
      unless WIN
        choice=@battle.choices[idx]
        battler=@battle.battlers[idx]
        texts=pbCreateTargetTexts(idx,target_data)
        first=pbFirstTarget(idx,target_data)
        KalosLaverreFactoryScientistsWindowsProof.check(@battle.pbOwnedByPlayer?(idx) &&
          battler && !battler.fainted? && battler.species==:MAGIKARP && choice[0]==:UseMove &&
          choice[2] && choice[2].id==:SPLASH &&
          target_data.equal?(GameData::Target.get(:User)) && target_data.num_targets==0 &&
          first==idx && texts.each_index.select { |i| texts[i] && !texts[i].empty? }==[idx],
          "native Splash target/ownership changed")
        result=KalosLaverreFactoryScientistsWindowsProof.with_calem_splash_confirm { super(idx,target_data,*args) }
        KalosLaverreFactoryScientistsWindowsProof.check(result==first,"native Splash cursor selected wrong target")
        CALEM_TARGETS << result
        KalosLaverreFactoryScientistsWindowsProof.trace("KALOS_FACTORY_CALEM_SPLASH_NATIVE_TARGET_OK idx=#{idx} stock_cursor=1")
        return result
      end
      target=@battle.allOtherSideBattlers(idx).select { |b| b.hp>0 }.min_by(&:index)
      KalosLaverreFactoryScientistsWindowsProof.check(@battle.pbOwnedByPlayer?(idx) && target &&
        target_data.num_targets==1,"unexpected native double target")
      target.index
    end
    def pbFightMenu(idx,*)
      target=@battle.allOtherSideBattlers(idx).select { |b| b.hp>0 }.min_by(&:index)
      KalosLaverreFactoryScientistsWindowsProof.check(@battle.pbOwnedByPlayer?(idx) && target,"wrong owned native double command")
      attack=WIN ? ATTACKS.fetch(target.species) : :SPLASH
      types=target.pbTypes(true)
      move_type=GameData::Move.get(attack).type
      modifier=Effectiveness.calculate(move_type,*types)
      pick=@battle.battlers[idx].moves.index { |m| m && m.id==attack }
      @actions+=1
      KalosLaverreFactoryScientistsWindowsProof.trace("LAVERRE_FACTORY_SCIENTISTS_MOVE idx=#{idx} target=#{target.species} move=#{attack} slot=#{pick.inspect}")
      KalosLaverreFactoryScientistsWindowsProof.check(pick && (!WIN || modifier>0) && @actions<=24 && yield(pick),
        "native double rejected real player move")
      true
    end
    def pbEndBattle(result)
      OUTCOMES<<[result,@battle.decision,@actions,@foes.map(&:hp),
                 !@battle.pbHasMegaRing?(0) && !@battle.pbHasMegaRing?(1) && @foes.none?(&:mega?)]
      KalosLaverreFactoryScientistsWindowsProof.trace("LAVERRE_FACTORY_SCIENTISTS_NATIVE_END #{OUTCOMES.last.inspect}")
      super
    end
  end

  def self.run
    work=File.realpath(ENV.fetch("RUNNER_TEMP"))
    root=File.realpath(ENV.fetch("KALOS_WINDOWS_LAVERRE_FACTORY_SCIENTISTS_RESULT")); game=File.realpath(Dir.pwd)
    check(ENV.fetch("GITHUB_ACTIONS")=="true" && ENV.fetch("RUNNER_ENVIRONMENT")=="github-hosted" &&
      root==File.join(work,"Kalos-Windows-QA-result") && game==File.join(work,"Kalos-Windows-Stock") &&
      !defined?(BlueKalosCoumarineRail) && !defined?(BlueRegionTravel) && !defined?(BlueRegionalPolicy) &&
      !defined?(BlueRegions),"requires detached stock Windows")
    @trace=File.join(root,"stages.txt"); trace("STOCK_WINDOWS_BOOT_GAME_SETUP_COMPLETE")
    id_rows=File.readlines("Data/laverre-factory-scientists-windows-ids.txt",chomp:true).map do |line|
      key,id,*extra=line.split(",")
      check(KEYS.include?(key) && id.match?(/\A[1-9][0-9]{0,2}\z/) && extra.empty?,"bad fixture alias")
      [key,Integer(id,10)]
    end
    ids=id_rows.to_h
    check(id_rows.length==3 && ids.keys.sort==KEYS.sort && ids.values.uniq.length==3,"expected exact yard/production endpoints")
    yard,floor,office=ids.values_at(*KEYS)
    rows=File.readlines("Data/laverre-factory-scientists-windows-steps.txt",chomp:true).map do |line|
      op,*row=line.split(",")
      check((op=="W" || COUNTS.key?(op)) && row.length=={"W"=>4,"T"=>9,"O"=>5,"C"=>5,"B"=>5,"R"=>5,"Q"=>5}.fetch(op),"malformed native itinerary")
      ints=row.map { |s| Integer(s,10) }
      check(ids.value?(ints[0]) && (op!="T" || ids.value?(ints[5])),"out-of-scope map")
      [op,ints]
    end
    entry=[yard,14,10,1,8,floor,15,19,8]
    celosia=[office,7,7,3402,8]
    bryony=[office,17,7,3403,8]
    office_entry=[floor,15,1,1,8,office,12,13,8]
    office_exit=[office,12,13,1,2,floor,15,1,2]
    exit_route=[floor,15,19,2,2,yard,14,10,2]
    check(rows.reject { |op,_| op=="W" }==[["T",entry],["T",office_entry],["O",celosia],["C",celosia],
      ["B",celosia],["R",celosia],["Q",bryony],["T",office_exit],["T",exit_route]] &&
      (60..145).cover?(rows.count { |op,_| op=="W" }) &&
      COUNTS.all? { |op,n| rows.count { |k,_| k==op }==n },"wrong authored scientist pair itinerary")
    %w[RegionsData.rb Regions.rb KalosOpeningStory.rb KalosPostViola.rb KalosCamphrier.rb KalosRouteSeven.rb KalosConnecting.rb KalosAmbrette.rb KalosGlittering.rb KalosCyllage.rb KalosCyllageField.rb KalosGeosenge.rb KalosReflection.rb KalosRoute12Surf.rb KalosCoumarineCoast.rb KalosCoumarineRail.rb KalosCoumarineGym.rb KalosRoute13Fly.rb KalosPowerPlant.rb KalosPowerGenerator.rb KalosLumioseNorth.rb KalosPrismTower.rb KalosLaverreTrail.rb KalosLaverreServices.rb KalosLaverreGym.rb KalosBallFactoryPairCandidate.rb].each { |f| load File.join(game,"Data",f) }
    rail=BlueKalosCoumarineRail
    check(defined?(SaveData) && SaveData.respond_to?(:save_to_file),"stock save guard missing")
    SaveData.singleton_class.prepend(NoSave)
    Game.start_new
    check(pbChangePlayer(PLAYER_ID) && $player.trainer_type==PLAYER_TYPE && $player.female? != WIN,
          "wrong stock player metadata")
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
    north=BlueKalosLumioseNorth; tower=BlueKalosPrismTower; laverre=BlueKalosLaverreTrail
    services=BlueKalosLaverreServices; gym=BlueKalosLaverreGym; factory=BlueKalosBallFactory
    check(north.state.equal?(state) && tower.flags.equal?(flags) && laverre.flags.equal?(flags) &&
      services.flags.equal?(flags) && gym.flags.equal?(flags) && factory.flags.equal?(flags) &&
      !north.ready? && !gym.ready? && !services.ready? && !factory.ready? && !factory.factory_open? &&
      !defined?(BlueKalosLumioseCabBindings) && GameData::Trainer.try_get(:BLUE_KALOS_FACTORY_GRUNT_M,"Doca",0).nil? &&
      GameData::Trainer.try_get(:BLUE_KALOS_FACTORY_SCIENTIST,"Celosia",0).nil?,
      "unexpected story, services or factory combat readiness before disposable QA")
    flags[gen::GRID]=gen::TRANSMITTING
    quizzes=(0...4).map { |i| tower.key(i) }
    clemont="prism_clemont_won"; valerie="laverre_valerie_won"
    wing=gym::TRAINERS.values.map(&:last)+gym::SEALS.values.map(&:first)
    check((quizzes+wing+[clemont,valerie,"laverre_tm99_received"]).none? { |k| flags.key?(k) } &&
      BlueRegions.local_achievements(state,"KALOS").none? { |k| %w[VOLTAGE FAIRY].include?(k) },
      "unexpected revived factory checkpoint")
    quizzes.each { |key| flags[key]=true }
    check(BlueRegions.award(state,"KALOS","VOLTAGE") && BlueRegions.award(state,"KALOS","FAIRY"),
      "verified prior local badges cannot be restored")
    flags[clemont]=true; flags[valerie]=true
    wing.each { |key| flags[key]=true } # Prior legitimate battles and seals; not replayed here.
    verified=%i[dock assembly packing dispatch admin]
    # Earlier production 46836764056, admin 46838677603, and the original Chespin choice 46581648432.
    # No battle or item replay; no future scientist/president receipt seeded.
    check(flags.keys.none? { |k| k.start_with?(factory::PREFIX) } && !flags.key?("starter"),"wrong fresh pair checkpoint")
    verified.each { |key| flags[factory::PREFIX+key.to_s+"_won"]=true }
    flags["starter"]="CHESPIN"
    pair_wins={factory::PREFIX+"celosia_won"=>true,factory::PREFIX+"bryony_won"=>true,factory::PAIR_RECEIPT=>"#{ALLY[1]}:0"}
    phases=[flags,flags.merge(pair_wins)].map { |v| Marshal.dump(v) }
    achievements=Marshal.dump(state["achievements"])
    %w[trainer_types trainers].each do |kind|
      paths=Dir.glob("PBS/#{kind}{,_*}.txt").select { |p| File.file?(p) && !File.symlink?(p) }.sort
      check(paths.include?("PBS/#{kind}.txt") && paths.include?("PBS/#{kind}_kalos_ball_factory.txt"),"scoped scientists PBS missing")
      Compiler.send("compile_#{kind}",*paths)
    end
    kind=:BLUE_KALOS_FACTORY_SCIENTIST
    @identity={"B"=>[[kind,"Celosia",0],[kind,"Bryony",0]]}
    @expected={"B"=>[[:MANECTRIC,41,0,:INTIMIDATE,%i[THUNDERBOLT FLAMETHROWER VOLTSWITCH TERABLAST]],
      [:LIEPARD,41,0,:LIMBER,%i[DARKPULSE NASTYPLOT ENCORE COPYCAT]]]}
    authored=@identity.fetch("B").flat_map { |profile| GameData::Trainer.get(*profile).pokemon }
    partner=GameData::Trainer.get(*ALLY).pokemon.map { |p| [p[:species],p[:level],p[:form] || 0,p[:gender]] }
    check(authored.map { |m| [m[:species],m[:level],m[:form] || 0] }==@expected.fetch("B").map { |p| p[0,3] } &&
      authored.all? { |m| !m[:ability] && (m[:moves].nil? || m[:moves].empty?) } &&
      GameData::TrainerType.get(kind).base_money==140 &&
      partner.map { |p| p[0,3] }==ALLY_TEAM &&
      partner.first[3]==(WIN ? 1 : 0) && factory.factory_ally(flags,$player)==ALLY &&
      GameData::Trainer.try_get(ALLY[0],ALLY[1],1).nil? &&
      GameData::Trainer.try_get(:BLUE_KALOS_FACTORY_ADMIN,"Comando",0).nil?,
      "compiled original opponents, exact authored Serena (including form 1), or isolated scope changed")
    lead=Pokemon.new(LEAD[1],LEAD[2])
    moves=WIN ? ATTACKS.values.uniq : [:SPLASH]
    moves.each do |move|
      check(lead.hasMove?(move) || (WIN && lead.compatible_with_move?(move)),"unexpected stock QA lead")
      lead.learn_move(move) unless lead.hasMove?(move)
    end
    $player.party.replace([lead])
    check(moves.all? { |move| lead.hasMove?(move) } && $player.able_pokemon_count==1 &&
          $game_switches[97]!=true && !BattleCreationHelperMethods.skip_battle?,"native pair not eligible")
    bag=Marshal.dump($bag); badges=$player.badges.dup; money=$player.money; money_stat=$stats.battle_money_gained
    @dialogue=[]; @confirm=[]; @completed=0
    check(factory.method(:pbMessage).owner==Object,"stock dialogue receiver unavailable")
    factory.define_singleton_method(:pbMessage) { |text,*| KalosLaverreFactoryScientistsWindowsProof.record(text) }
    check(factory.method(:pbConfirmMessage).owner==Object,"original confirmation receiver unavailable")
    factory.define_singleton_method(:pbConfirmMessage) { |text,*| KalosLaverreFactoryScientistsWindowsProof.confirm(text) }
    Input.singleton_class.prepend(NativeTargetInput) unless WIN
    PBDebug.singleton_class.prepend(FaultWitness)
    TrainerBattle.singleton_class.prepend(LoaderWitness)
    BattleCreationHelperMethods.singleton_class.prepend(SceneWitness)
    marks={power::READY_FILE=>power::READY_VALUE,gen::READY_FILE=>gen::READY_VALUE,north::READY_FILE=>north::READY_VALUE,
      tower::READY_FILE=>tower::READY_VALUE,laverre::READY_FILE=>laverre::READY_VALUE,gym::READY_FILE=>gym::READY_VALUE,
      factory::READY_FILE=>factory::READY_VALUE}
    check(marks.keys.none? { |p| File.exist?(p) || File.symlink?(p) },"local markers already exist")
    $map_factory.setup(yard); $game_player.moveto(14,18)
    scene,old=Scene_Map.new,$scene
    visits=[]; phase=0; total=0
    offer=_INTL("{1}: Eu ajudo você contra as duas cientistas. Vamos?",ALLY[1])
    later=_INTL("A equipe da fábrica pode sair do abrigo. Fale com a presidência para retomar a produção.")
    repeat=_INTL("Este posto da Equipe Flare foi neutralizado.")
    no_art=_INTL("O confronto em dupla ainda não está disponível. A saída da fábrica permanece livre.")
    begin
      $scene=scene; scene.send(:createSpritesets)
      marks.each { |p,val| File.open(p,"wx") { |f| f.write(val) } }
      check(gen.power_online? && tower.voltage_open? && gym.gym_open? && gym.fairy_open? &&
        factory.ready? && factory.factory_open? && factory.office_open? && !factory.combat_complete?,
        "prior verified production receipts must open office but not clear it")
      rows.each do |op,row|
        @mode=op
        invariants={
          map: at==row[0,3], state: state.equal?($PokemonGlobal.blue_regions) && north.state.equal?(state) &&
            gym.flags.equal?(flags) && factory.flags.equal?(flags),
          flags: Marshal.dump(flags)==phases.fetch(phase) && !flags.key?("laverre_tm99_received"),
          prior: power.ready? && gen.ready? && north.ready? && tower.ready? && laverre.ready? && gym.ready? && !services.ready? &&
            gen.power_online? && tower.voltage_open? && gym.gym_open? && gym.fairy_open?,
          gates: factory.ready? && factory.factory_open? &&
            factory.office_open? && (factory.combat_complete? == (phase==1)) && !factory.factory_safe?,
          badges: $player.badges==badges && Marshal.dump(state["achievements"])==achievements,
          unrelated: fly_disabled?(route) && !defined?(BlueKalosLumioseCabBindings) && !surf.route_open?,
          inventory: Marshal.dump($bag)==bag, party: $player.party==[lead],
          payout: $player.money==money+total && $stats.battle_money_gained==money_stat+(WIN ? total : 0),
          battle: $scene.equal?(scene) && $PokemonGlobal.partner.nil? && $game_temp.battle_rules.empty?
        }
        invalid=invariants.reject { |_,ok| ok }.keys
        check(invalid.empty?,"op=#{op} at=#{at.inspect} expected=#{row[0,3].inspect} failed=#{invalid.inspect}")
        case op
        when "W"; walk(scene,*row)
        when "O"
          check(factory.method(:ally_back_art_ready?).source_location.first.end_with?(RUNTIME_CANDIDATE) &&
            factory.scientist_contact?(:celosia,$game_map,$game_player) &&
            !factory.scientist_contact?(:bryony,$game_map,$game_player) &&
            !factory.ally_back_art_ready?(ALLY),"wrong original contact or unexpected exact art")
          native_action(scene,row,"KALOS_FACTORY_FLARE_CELOSIA","battle(:celosia)")
          check(@confirm.empty? && @dialogue==[no_art] && LOADED.empty? && OUTCOMES.empty? &&
            $PokemonGlobal.partner.nil? && Marshal.dump(flags)==phases[0],"missing back advanced actual Factory state")
          stage_backs!(root)
          check(factory.ally_back_art_ready?(ALLY),"stock partner bitmap resolution failed")
          trace("KALOS_FACTORY_PROVISIONAL_ALIAS_ACTUAL_LOOKUP_OK #{ALLY[0]}")
        when "C"
          native_action(scene,row,"KALOS_FACTORY_FLARE_CELOSIA","battle(:celosia)")
          check(@confirm==[offer] && @dialogue==[no_art] && LOADED.empty? && OUTCOMES.empty? &&
            $PokemonGlobal.partner.nil? && $game_temp.battle_rules.empty? && Marshal.dump(flags)==phases[0],
            "decline must not register, battle or change story")
          trace("KALOS_NATIVE_FACTORY_PAIR_SERENA_CONSENT_DECLINED_NO_BATTLE")
        when "B"
          native_action(scene,row,"KALOS_FACTORY_FLARE_CELOSIA","battle(:celosia)",125)
          result=OUTCOMES.last
          check(SEND_OUTS.any? { |send| send.include?([2,:MEOWSTIC]) } &&
            @confirm==[offer,offer] && LOADED.length==1 && OUTCOMES.length==1 &&
            REGISTRATIONS.length==1 && INTRO_ACKS.length==1 && result && result[2]>=1 && result[4] &&
            $PokemonGlobal.partner.nil? && $game_temp.battle_rules.empty?,
            "detached pair/stock intro/cleanup evidence incomplete")
          if WIN
            total=11_480
            check(result[0,2]==[1,1] && result[3]==[0,0] && @dialogue==[no_art,later] &&
              Marshal.dump(flags)==phases[1] && factory.combat_complete? && !factory.factory_safe? &&
              $player.money==money+total && $stats.battle_money_gained==money_stat+total &&
              PAYOUT_MESSAGES==[_INTL("You got ${1} for winning!",total.to_s_formatted)],
              "true native win, exact payout and receipt required")
            phase=1
          else
            total=$player.money-money
            check(!CALEM_TARGETS.empty? && result[0,2]==[2,2] && result[3].any? { |hp| hp>0 } && @dialogue==[no_art] &&
              Marshal.dump(flags)==phases[0] && !factory.combat_complete? &&
              !factory.factory_safe? && total<=0 && $stats.battle_money_gained==money_stat &&
              PAYOUT_MESSAGES.empty?,"natural defeat must return without a win, payout, or receipt")
          end
          @completed=1
        when "R","Q"
          name,key=op=="R" ? ["KALOS_FACTORY_FLARE_CELOSIA",:celosia] : ["KALOS_FACTORY_FLARE_BRYONY",:bryony]
          native_action(scene,row,name,"battle(:#{key})")
          want_dialogue=WIN ? ([no_art,later,repeat]+(op=="Q" ? [repeat] : [])) : [no_art]
          want_confirm=WIN ? 2 : (op=="R" ? 3 : 4)
          check(factory.scientist_contact?(key,$game_map,$game_player) && @dialogue==want_dialogue &&
            @confirm==[offer]*want_confirm && LOADED.length==1 && OUTCOMES.length==1 &&
            REGISTRATIONS.length==1 && Marshal.dump(flags)==phases[phase] &&
            $player.money==money+total && $PokemonGlobal.partner.nil?,
            "scientist replay, refusal or receipt changed")
        when "T"
          if row==entry
            gate(row,"FABRICA_POKEBOLAS_PRODUCAO",floor,15,19,8)
          elsif row==office_entry
            gate(row,"FABRICA_POKEBOLAS_COMANDO",office,12,13,8,"office")
            check(phase==0 && factory.office_open? && !factory.combat_complete?,
              "real office access is exclusive to all four production wins")
          elsif row==office_exit
            verify_direct(row,"FABRICA_POKEBOLAS_PRODUCAO",floor,15,1,2)
          else
            check(row==exit_route,"unexpected transfer")
            verify_direct(row,"FABRICA_POKEBOLAS_PATIO",yard,14,10,2)
          end
          transfer(scene,row); visits<<$game_map.map_id
          if row==office_entry
            check($game_map.events.keys.sort==[1,3401,3402,3403,3404] && at==[office,12,13] &&
              phase==0 && @completed==0 && Marshal.dump(flags)==phases[0] &&
              !factory.combat_complete? && !factory.factory_safe?,
              "wrong original office, or changed office battle/restoration state")
            trace("KALOS_NATIVE_FACTORY_SCIENTISTS_4_OF_4_PHYSICAL_OFFICE_ARRIVAL_BEFORE_COMBAT")
          end
        end
      end
      check(phase==(WIN ? 1 : 0) && @completed==1 && (WIN ? total==11_480 : total<=0) &&
        factory.factory_open? && factory.office_open? && factory.combat_complete? == WIN &&
        !factory.factory_safe? && Marshal.dump(flags)==phases[phase],"native scientist roundtrip incomplete")
    ensure
      @mode=nil
      marks.keys.each { |p| File.delete(p) if File.file?(p) && !File.symlink?(p) }
      factory.singleton_class.send(:remove_method,:pbMessage)
      factory.singleton_class.send(:remove_method,:pbConfirmMessage)
      scene.send(:disposeSpritesets); $scene=old
    end
    check(REGISTRATIONS.length==1 && REGISTRATIONS.first[0,2]==[ALLY[0,2],5] && visits==[floor,office,floor,yard] && at==[yard,14,18] && !factory.ready? && !factory.factory_open? &&
          !factory.office_open? && !factory.combat_complete? && !factory.factory_safe? && gym.fairy_open? && !gym.ready? && !laverre.ready? &&
          !north.ready? && !tower.ready? && !gen.ready? && !power.ready? &&
          fly_disabled?(route) && Marshal.dump($bag)==bag && Marshal.dump(flags)==phases[phase] &&
          $player.money==money+total && $stats.battle_money_gained==money_stat+(WIN ? 11_480 : 0) && $player.badges==badges &&
          Marshal.dump(state["achievements"])==achievements,"failed native factory scientists, return or cleanup")
    File.open(File.join(root,"native-proof.txt"),"wx") { |f| f.write(proof_marker) }
  end

  def self.confirm(text)
    check((WIN ? %w[C B] : %w[C B R Q]).include?(@mode),"unexpected scientist consent")
    @confirm<<text
    @mode=="B"
  end

  def self.record(text)
    @dialogue << text
  end

  def self.verify_direct(row,target,dest,tx,ty,facing)
    e=event(row,1)
    check(e.name=="Kalos Portal #{target}" && e.list.map { |c| [c.code,c.indent,c.parameters] }==
          [[201,0,[0,dest,tx,ty,facing,0]],[0,0,[]]],"authored office/factory direct return changed")
  end

  def self.fly_disabled?(route)
    !defined?(BlueRegionalPolicy) && !defined?(BlueKalosFlyBindings) &&
      !File.exist?(route::POLICY_FILE) && !File.symlink?(route::POLICY_FILE) &&
      !route.policy_enabled? && route.field_result==:unavailable
  end

  def self.gate(row,target,dest,tx,ty,facing,scope="factory")
    e=event(row,1)
    check(e.name=="Kalos Portal #{target}" && e.list.map { |c| [c.code,c.indent,c.parameters] }==
      [[111,0,[12,"BlueKalosBallFactory.#{scope}_open?"]],[201,1,[0,dest,tx,ty,facing,0]],
       [0,1,[]],[411,0,[]],[355,1,["BlueKalosBallFactory.#{scope}_blocked"]],[0,1,[]],[412,0,[]],[0,0,[]]],
      "wrong authored Factory floor port")
    e
  end

  def self.native_action(scene,row,name,handler,seconds=12)
    e=event(row,0)
    check(e.name==name && e.list.map { |c| [c.code,c.parameters] }==
          [[355,["BlueKalosBallFactory.#{handler}"]],[0,[]]],"wrong authored Factory admin interaction")
    $game_map.events.each_value(&:clear_starting); $game_player.turn_generic(row[4])
    check($game_player.check_event_trigger_there([0]) && e.starting,"native Factory office interaction did not start")
    due=System.uptime+seconds
    loop do
      frame(scene)
      check(at==row[0,3],"Factory office interaction moved the player")
      break if !e.starting && !$game_system.map_interpreter.running?
      check(System.uptime<due,"Factory office interaction stalled")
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
