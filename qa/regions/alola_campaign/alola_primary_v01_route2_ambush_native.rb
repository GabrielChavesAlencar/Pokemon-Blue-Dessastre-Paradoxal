# frozen_string_literal: true
require_relative "alola_primary_v01_route2_seam_native"
require_relative "alola_primary_v01_route2_ambush"

module AlolaPrimaryV01Route2AmbushProbe
  X=BlueAlolaV01Route2Ambush
  N=AlolaHomeNative
  H=AlolaPrimaryV01HauProbe
  A=BlueAlolaFirstHauPrimary
  S=AlolaPrimaryV01Route02SeamProbe
  BALL=:QUICKBALL
  ARRIVAL=[6011,14,24].freeze
  GRASS=[6011,15,24].freeze
  TRACE="Data/alola-primary-v01-route2-ambush-trace.txt"
  MARK="ALOLA_PRIMARY_V01_ROUTE2_NATIVE_EKANS_AMBUSH_OK"
  COLD="ALOLA_PRIMARY_V01_ROUTE2_EKANS_AMBUSH_COLD_OK"

  def self.log(s)
    File.open(TRACE,"ab") { |f| f.puts(s) }
  end
  def self.bomb(error)
    log("#{error.class}: #{error.message}")
    error.backtrace.first(15).each { |line| log(line) }
    exit! 1
  end

  module NativeMenu
    def pbStartBattle(battle)
      witness=AlolaPrimaryV01Route2AmbushProbe
      witness.started(battle)
      super
    rescue StandardError => error
      AlolaPrimaryV01Route2AmbushProbe.bomb(error)
    end
    def pbCommandMenu(*); 1; end
    def pbDisplayConfirmMessage(*); false; end
    def pbDisplayPausedMessage(text,&animation); pbDisplayMessage(text,true,&animation); end
    def pbItemMenu(index, first, &choice)
      witness=AlolaPrimaryV01Route2AmbushProbe
      item=GameData::Item.get(BALL)
      target=@battle.battlers.fetch(index).pbDirectOpposing(true)
      A.need(index==0 && first && target && target.index==1 && item.battle_use==4 &&
        item.consumed_after_use? && choice.call(item.id,item.battle_use,target.index,-1,self) &&
        $bag.quantity(BALL).zero?,"Ekans witness could not issue the native Quick Ball command")
      witness.thrown
    rescue StandardError => error
      AlolaPrimaryV01Route2AmbushProbe.bomb(error)
    end
    def pbShowPokedex(species)
      AlolaPrimaryV01Route2AmbushProbe.dex_entry(species) { super(species) }
    rescue StandardError => error
      AlolaPrimaryV01Route2AmbushProbe.bomb(error)
    end
    def pbEndBattle(decision)
      AlolaPrimaryV01Route2AmbushProbe.ended(@battle,decision)
      super
    rescue StandardError => error
      AlolaPrimaryV01Route2AmbushProbe.bomb(error)
    end
  end

  module Adapter
    def create_battle_scene
      scene=super
      scene.extend(NativeMenu) if AlolaPrimaryV01Route2AmbushProbe.observing?
      scene
    end
  end

  module DexBrief
    def trigger?(button)
      witness=AlolaPrimaryV01Route2AmbushProbe
      if button==Input::BACK && witness.dex_open? &&
         caller_locations(1,10).any? { |loc| loc.base_label=="pbSceneBrief" }
        return true if witness.ack_dex
      end
      super
    end
  end

  def self.dex_open?; @active && @dex_open && !@dex_closed; end
  def self.ack_dex
    return false unless dex_open?
    @dex_closed=true
    log("Ekans native Pokédex entry acknowledged")
    true
  end
  def self.dex_entry(species)
    A.need(@active && !@dex_open && !@dex_closed && @dex_expected && @throws==1 &&
      @foe && species==@foe.species && $player.owned?(species),"wrong native Ekans Pokédex entry")
    @dex_open=true
    yield
    A.need(@dex_closed,"native Ekans Pokédex did not acknowledge normal Back input")
  ensure
    @dex_open=false
  end

  def self.observing?; @active; end
  def self.started(battle)
    @count+=1
    foe=battle.pbParty(1).compact
    A.need(X.active? && A.position==GRASS && @count==1 && foe.one? &&
      foe.first.species==:EKANS,"expected exactly one actual story battle from the grass step")
    @battle,@foe=battle,foe.first
    @dex_expected=$player.has_pokedex && !$player.owned?(@foe.species) &&
      $player.pokedex.species_in_unlocked_dex?(@foe.species)
    log("first grass scripted #{[@foe.species,@foe.level,@foe.ability_id,@foe.moves.map(&:id)].inspect}")
  end
  def self.thrown
    @throws+=1
    A.need(@throws==1,"more than one ball command")
  end
  def self.ended(battle,decision)
    A.need(@battle.equal?(battle) && @result.nil? && @throws==1 && battle.decision==decision,
      "wrong recorded native Ekans end")
    @result=decision
    log("scripted Ekans native battle decision #{decision}")
  end

  def self.step_into_ambush
    A.need(A.position==ARRIVAL && N.idle? && !$game_player.through &&
      $game_player.passable?(14,24,6),"native walk into Ekans grass was blocked")
    began=System.uptime
    $game_player.move_generic(6,true)
    travel_due=began+12
    settle_due=nil
    stable=0
    loop do
      Graphics.update
      Input.update
      $scene.update
      now=System.uptime
      # Scene.update includes the real battle and Pokédex. The movement
      # budget is separate from the clock for returning to an idle map.
      if @result && !settle_due
        settle_due=now+12
        log("native battle returned to the map after #{(now-began).round(2)}s")
      end
      A.need(now<(settle_due || travel_due),
        "Ekans step did not settle: pos=#{A.position.inspect}, battle=#{@result.inspect}, " +
        "moving=#{$game_player.moving?}, jumping=#{$game_player.jumping?}, " +
        "transfer=#{$game_temp.player_transferring}, interpreter=#{pbMapInterpreter.running?}, " +
        "events=#{$game_map.events.values.select(&:starting).map(&:id).inspect}")
      stable=(@result==4 && A.position==GRASS && N.idle?) ? stable+1 : 0
      break if stable==3
    end
  end

  def self.walk_dry
    File.readlines("Data/alola-primary-v01-route2-field-approach.csv",chomp:true).each do |line|
      d,x,y=line.split(",").map { |v| Integer(v) }
      N.step(d,[6011,x,y])
    end
  end

  def self.run(phase,nonce,saves,profile)
    AlolaPrimaryV01LillieProbe.ensure_stone_catalog
    slot=File.expand_path(SaveData.get_full_path("File A"))
    A.need(File.dirname(slot).casecmp?(saves) && Dir.children(saves)==[File.basename(slot)],
      "ambush requires one isolated save")
    before=File.binread(slot)
    original=SaveData.read_from_file(slot)
    A.need(SaveData.valid?(original),"ambush predecessor invalid")
    SaveData.mark_values_as_unloaded
    Game.load(original)
    closed=[6012,6032,6033,6034,6035]
    A.need(X::NORTH.ready? && closed.none? { |id| File.exist?("Data/Map#{id}.rxdata") } &&
      $game_map.events.keys==[1],"ambush was mounted outside the authenticated Route2 stage")
    X::LAND.install!
    X.install!
    BattleCreationHelperMethods.singleton_class.prepend(Adapter)
    Input.singleton_class.prepend(DexBrief)
    @dex_open=@dex_closed=@dex_expected=false
    AlolaIkiSeamSaveBoundary.install!
    fence=File.join(profile,phase+"-fence")
    Dir.mkdir(fence)
    @active=true
    @count=@throws=0
    @result=@battle=@foe=nil
    $player.autosave_steps=0
    if phase=="route2_ambush_v01"
      A.need(A.position==S::ROUTE && X.state==:pending && !X.start_from_step(Object.new),
        "ambush entry invalid or direct call accepted")
      A.need($player.party.size.between?(1,5) && $bag.quantity(BALL).zero? && $bag.add(BALL,1),
        "ambush QA party/bag fixture not available")
      ids=$player.party.map(&:personalID)
      srand(603582)
      H.scene(fence) do
        walk_dry
        A.need(A.position==ARRIVAL && @count.zero? && X.state==:pending,"ambush happened on dry land")
        $game_player.turn_generic(6)
        A.need(@count.zero? && X.state==:pending,"turning started the Ekans ambush")
        step_into_ambush
      end
      A.need(@count==1 && @result==4 && A.position==GRASS && X.state==:done &&
        @foe && $player.party.map(&:personalID)==ids+[@foe.personalID] &&
        $bag.quantity(BALL).zero? && $player.party.last.poke_ball==BALL && $player.owned?(:EKANS) &&
        @dex_closed==!!@dex_expected && Dir.empty?(fence) &&
        File.binread(slot)==before && Game.save("File A",safe:true),
        "native capture, persistent receipt or scratch save boundary differs")
      mark=MARK
    else
      A.need(phase=="route2_ambush_v01_cold" && X.state==:done && A.position==GRASS,
        "ambush receipt did not survive reopening")
      $game_system.encounter_disabled=true
      H.scene(fence) do
        N.step(4,ARRIVAL)
        N.step(6,GRASS)
      end
      A.need(X.state==:done && @count.zero? && File.binread(slot)==before && Dir.empty?(fence),
        "Ekans replayed or wrote on cold return")
      mark=COLD
    end
    File.binwrite("Data/alola-home6027-#{phase}.txt",[nonce,mark,6011,1].join(","))
    puts mark
  rescue StandardError => error
    bomb(error)
  ensure
    @active=false
  end
end
