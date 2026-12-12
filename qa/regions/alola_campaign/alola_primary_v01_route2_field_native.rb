# frozen_string_literal: true
require_relative "alola_primary_v01_route2_land_native"

# QA harness only. The scene supplies menu choices, while movement,
# battle instantiation, capture, bag consumption and party storage stay native.
module AlolaPrimaryV01Route2FieldProbe
  MARKER = "ALOLA_PRIMARY_V01_ROUTE2_STEP_CAPTURE_NATIVE_OK"
  S=AlolaPrimaryV01Route02SeamProbe
  L=BlueAlolaV01Route2Land
  U=BlueAlolaV01HauoliNorth
  CAPTURE_STEPS=[[15,24],[16,24]].freeze
  # The pinned Decades Master Ball is deliberately reusable (Consumable = false).
  # A first-turn Quick Ball exercises the normal bag consumption and capture.
  BALL = :QUICKBALL
  TRACE = "Data/alola-primary-v01-route2-field-trace.txt"
  def self.trace(line)
    File.open(TRACE, "ab") { |f| f.puts(line) }
  end

  def self.fail_fast(error)
    trace("field witness exception #{error.class}: #{error.message}")
    error.backtrace.first(15).each { |line| trace(line) }
    # Battle engine code can intercept an exception and show a blocking dialog.
    # This entry point runs only in the isolated CI Game.exe.
    exit! 1
  end

  def self.need(ok, msg)
    raise msg unless ok
  end

  module SceneInput
    def pbStartBattle(battle)
      AlolaPrimaryV01Route2FieldProbe.start_battle(battle)
      super
    rescue StandardError => error
      AlolaPrimaryV01Route2FieldProbe.fail_fast(error)
    end

    def pbCommandMenu(*)
      witness=AlolaPrimaryV01Route2FieldProbe
      witness.need($bag.quantity(witness::BALL).positive?, "native battle requested another command after the only Quick Ball")
      1
    rescue StandardError => error
      AlolaPrimaryV01Route2FieldProbe.fail_fast(error)
    end
    def pbDisplayConfirmMessage(*); false; end
    def pbDisplayPausedMessage(text,&animation); pbDisplayMessage(text,true,&animation); end

    def pbItemMenu(index, first, &choice)
      witness = AlolaPrimaryV01Route2FieldProbe
      ball = witness::BALL
      item = GameData::Item.get(ball)
      target = @battle.battlers.fetch(index).pbDirectOpposing(true)
      witness.need(index == 0 && first && target && target.index == 1 && item.battle_use == 4 && item.consumed_after_use?,
                   "invalid native Ball menu target")
      witness.trace("native item selection #{item.id}/#{item.battle_use}/#{target.index}")
      # Use the same callback arguments as the pinned single-target Bag screen.
      result = choice.call(item.id, item.battle_use, target.index, -1, self)
      witness.trace("native item callback result #{result.inspect}")
      witness.need(result, "native Ball command was rejected")
      witness.ball_used
    rescue StandardError => error
      AlolaPrimaryV01Route2FieldProbe.fail_fast(error)
    end

    def pbShowPokedex(species)
      AlolaPrimaryV01Route2FieldProbe.with_dex_entry(species) { super(species) }
    rescue StandardError => error
      AlolaPrimaryV01Route2FieldProbe.fail_fast(error)
    end

    def pbEndBattle(result)
      AlolaPrimaryV01Route2FieldProbe.end_battle(@battle,result)
      super
    rescue StandardError => error
      AlolaPrimaryV01Route2FieldProbe.fail_fast(error)
    end
  end

  module SceneAdapter
    def create_battle_scene
      scene = super
      AlolaPrimaryV01Route2FieldProbe.active? ? scene.extend(SceneInput) : scene
    end
  end

  # A real catch may present the native Pokédex screen. Press Back once
  # in its input loop, never in field movement or during the battle menus.
  module DexBriefInput
    def trigger?(button)
      witness=AlolaPrimaryV01Route2FieldProbe
      if button==Input::BACK && witness.native_dex_open? &&
         caller_locations(1,10).any? { |loc| loc.base_label=="pbSceneBrief" }
        return true if witness.dismiss_dex_once
      end
      super
    end
  end

  def self.native_dex_open?
    active? && @dex_open && !@dex_dismissed
  end

  def self.dismiss_dex_once
    return false unless native_dex_open?
    @dex_dismissed=true
    trace("native capture Pokédex brief acknowledged")
    true
  end

  def self.with_dex_entry(species)
    need(!@dex_open && !@dex_dismissed && @dex_expected && @foe && species==@foe.species &&
         @throws==1 && $player.has_pokedex && $player.owned?(species),
         "native Pokédex opened before the caught Pokémon was registered")
    @dex_open=true
    trace("native capture Pokédex brief opened for #{species}")
    yield
    need(@dex_dismissed,"native caught Pokédex did not accept its normal Back input")
  ensure
    @dex_open=false
  end

  def self.active?; @active.equal?(true); end
  def self.pos; [$game_map.map_id,$game_player.x,$game_player.y]; end

  def self.slot_chosen(encounter)
    return unless active?
    row = GameData::Species.get(encounter.fetch(0))
    lo,hi,rows=L::AUTHORED.fetch([:south,:day])
    need(@can_encounter && !@slot && rows.any? { |sp,form,_| [sp,form]==[row.species,row.form] } &&
         encounter.fetch(1).between?(lo,hi),"wrong Route2 source slot or encounter before grass")
    trace("native step selected #{row.species}/#{row.form}/#{encounter.fetch(1)}")
    @slot = row
  end

  def self.start_battle(battle)
    foe = battle.pbParty(1).compact
    p = foe.first
    x,y = pos[1..2]
    candidate=@slot
    candidate=BlueStory.replacement(candidate,BlueStory.cap) if candidate && BlueStory.enabled? && BlueStory.cap
    need(@can_encounter && candidate && !@battle && pos[0]==6011 && CAPTURE_STEPS.include?([x,y]) &&
         battle.wildBattle? && !battle.trainerBattle? && foe.size==1 &&
         [p.species,p.form,p.level]==[candidate.species,candidate.form,BlueCampaign.wild_level],
         "field battle used a wrong route, encounter or battle type")
    trace("battle initialized #{p.species}/#{p.form}/#{p.level}")
    @battle,@foe=battle,p
    @dex_expected=$player.has_pokedex && !$player.owned?(p.species) &&
      $player.pokedex.species_in_unlocked_dex?(p.species)
  end

  def self.ball_used
    need(@battle && @throws==0 && $bag.quantity(BALL)==0,"native use did not consume the one test Ball")
    trace("native item consumed")
    @throws+=1
  end

  def self.end_battle(battle,result)
    trace("native end candidate result=#{result.inspect} decision=#{battle.decision.inspect} throws=#{@throws}")
    need(@battle.equal?(battle) && result==4 && battle.decision==4 && @throws==1,
         "wild battle did not end with the native capture decision")
    trace("native battle decision #{result}")
    @outcome=result
  end

  def self.walk(direction, x, y)
    need(AlolaHomeNative.idle? && $game_player.passable?($game_player.x,$game_player.y,direction),
         "blocked physical witness step at #{pos.inspect}")
    $game_player.move_generic(direction,true)
    deadline = System.uptime + 45
    stable = 0
    until stable >= 3 || @outcome
      Graphics.update
      Input.update
      $scene.update
      need(System.uptime < deadline,"step timed out at #{pos.inspect}")
      stable = (pos==[6011,x,y] && AlolaHomeNative.idle?) ? stable+1 : 0
    end
  end

  def self.scratch_scene(fence)
    old=$scene
    $scene=Scene_Map.new
    $scene.send(:createSpritesets)
    Graphics.transition(0)
    AlolaIkiSeamSaveBoundary.with(AlolaIkiSeamSaveBoundary::Fence.new(fence)) { yield }
  ensure
    $scene.send(:disposeSpritesets) if $scene.respond_to?(:disposeSpritesets,true)
    $scene=old
  end

  def self.prove(nonce,saves,profile)
    AlolaPrimaryV01LillieProbe.ensure_stone_catalog
    slot=File.expand_path(SaveData.get_full_path("File A"))
    need(File.dirname(slot).casecmp?(saves) && Dir.children(saves)==[File.basename(slot)],"Route2 capture outside disposable profile")
    before=File.binread(slot)
    original=SaveData.read_from_file(slot)
    need(SaveData.valid?(original),"Route2 actual save invalid")
    SaveData.mark_values_as_unloaded
    Game.load(original)
    need(pos==S::ROUTE && U.ready? && !File.exist?("Data/Map6032.rxdata"),"Route2 capture lacks authentic entry")
    need($player.party.size.between?(1,5) && $player.party.any?(&:able?),"no room for native capture")
    initial=$player.party.map(&:personalID)
    L.install!
    L.define_singleton_method(:night?) { false }
    BattleCreationHelperMethods.singleton_class.prepend(SceneAdapter)
    Input.singleton_class.prepend(DexBriefInput)
    @dex_open=@dex_dismissed=@dex_expected=false
    EventHandlers.add(:on_wild_species_chosen,:blue_alola_v01_route2_capture_witness,
      proc { |picked| AlolaPrimaryV01Route2FieldProbe.slot_chosen(picked) })
    AlolaIkiSeamSaveBoundary.install!
    box=File.join(profile,"field-fence")
    Dir.mkdir(box)
    @active=true
    @can_encounter=false
    @throws=0
    @slot=@battle=@outcome=nil
    $game_system.encounter_disabled=false
    $player.autosave_steps=0
    srand(601156)
    scratch_scene(box) do
      File.readlines("Data/alola-primary-v01-route2-field-approach.csv",chomp:true).each do |line|
        direction,x,y=line.split(",").map { |v| Integer(v) }
        walk(direction,x,y)
      end
      need(pos==[6011,14,24] && !@slot && !@battle,"wild encounter leaked into dry approach")
      need($bag.quantity(BALL)==0 && $bag.add(BALL,1) && $game_temp.battle_rules.empty?,
        "capture fixture already used")
      @can_encounter=true
      setBattleRule("single","noexp","nomoney","noanims","outcomevar",-1)
      $PokemonEncounters.reset_step_count
      probes=%i[pbBattleAnimation pbSceneStandby pbStartBattle pbDisplayMessage pbDisplayPausedMessage
        pbDisplayConfirmMessage pbConfirmMessage pbMessageDisplay pbCommandMenu pbItemMenu triggerCanUseInBattle
        pbRegisterItem pbConsumeItemInBag pbCommandPhaseLoop pbBeginAttackPhase pbAttackPhase pbAttackPhaseItems
        pbCaptureCalc pbThrowPokeBall pbStorePokemon pbEndBattle pbRecordAndStoreCaughtPokemon pbNameEntry
        pbShowPokedex pbPokedex pbDexEntry pbSceneBrief pbCaughtPokemon pbRegisterCaught pbChooseNewEnemy pbCanRun? pbRun]
      records=0
      tracer=TracePoint.new(:call,:return,:raise) do |event|
        next if records>=500
        if event.event==:raise
          records+=1
          error=event.raised_exception
          trace("#{error.class}: #{error.message} at #{event.path}:#{event.lineno}")
        elsif probes.include?(event.method_id)
          records+=1
          trace("#{event.event} #{event.defined_class} #{event.method_id}")
        end
      end
      tracer.enable do
        walk(6,15,24)
        60.times do |i|
          break if @outcome
          walk(*(i.even? ? [6,16,24] : [4,15,24]))
        end
      end
    end
    caught=$player.party.last
    need(@outcome==4 && @foe && $player.party.map(&:personalID)==initial+[@foe.personalID] &&
       caught.personalID==@foe.personalID && caught.poke_ball==BALL && $bag.quantity(BALL)==0 &&
       $player.owned?(caught.species) && @dex_dismissed==!!@dex_expected &&
       Dir.empty?(box) && File.binread(slot)==before,"capture did not preserve authentic team, bag or save")
    File.binwrite("Data/alola-home6027-route2_field_v01.txt",[nonce,MARKER,6011,4].join(","))
    puts "ALOLA_PRIMARY_V01_ROUTE2_NATIVE_CAUGHT #{caught.species}/#{caught.form}/#{caught.level}"
    puts MARKER
  rescue StandardError => error
    fail_fast(error)
  ensure
    @active=false
    $game_temp&.clear_battle_rules
    EventHandlers.remove(:on_wild_species_chosen,:blue_alola_v01_route2_capture_witness)
  end
end
