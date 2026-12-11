# frozen_string_literal: true
require_relative "alola_primary_v01_native_zones"

# QA harness only. The scene supplies menu choices, while movement,
# battle instantiation, capture, bag consumption and party storage stay native.
module AlolaPrimaryFieldWitness
  MARKER = "ALOLA_PRIMARY_V01_WILD_FIELD_CAPTURE_OK"
  WEST_SPECIES = [:CATERPIE,:BUNEARY,:YUNGOOS].freeze
  # The pinned Decades Master Ball is deliberately reusable (Consumable = false).
  # A first-turn Quick Ball exercises the normal bag consumption and capture.
  BALL = :QUICKBALL
  TRACE = "Data/alola-primary-v01-field-trace.txt"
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
      AlolaPrimaryFieldWitness.start_battle(battle)
      super
    end

    def pbCommandMenu(*); 1; end
    def pbDisplayConfirmMessage(*); false; end
    def pbDisplayPausedMessage(text,&animation); pbDisplayMessage(text,true,&animation); end

    def pbItemMenu(index, first, &choice)
      witness = AlolaPrimaryFieldWitness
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
      AlolaPrimaryFieldWitness.fail_fast(error)
    end

    def pbEndBattle(result)
      AlolaPrimaryFieldWitness.end_battle(@battle,result)
      super
    end
  end

  module SceneAdapter
    def create_battle_scene
      scene = super
      AlolaPrimaryFieldWitness.active? ? scene.extend(SceneInput) : scene
    end
  end

  def self.active?; @active.equal?(true); end
  def self.pos; [$game_map.map_id,$game_player.x,$game_player.y]; end

  def self.slot_chosen(encounter)
    return unless active?
    row = GameData::Species.get(encounter.fetch(0))
    need(@can_encounter && !@slot && WEST_SPECIES.include?(row.species) &&
         (2..3).include?(encounter.fetch(1)), "unexpected native slot outside the west test")
    trace("native step selected #{row.species}/#{row.form}/#{encounter.fetch(1)}")
    @slot = row
  end

  def self.start_battle(battle)
    foe = battle.pbParty(1).compact
    p = foe.first
    x,y = pos[1..2]
    need(@can_encounter && @slot && !@battle && pos[0]==6010 && x.between?(3,6) && y==7 &&
         battle.wildBattle? && !battle.trainerBattle? && foe.size==1 &&
         [p.species,p.form,p.level]==[@slot.species,@slot.form,BlueCampaign.wild_level],
         "field battle used a wrong route, encounter or battle type")
    trace("battle initialized #{p.species}/#{p.form}/#{p.level}")
    @battle,@foe=battle,p
  end

  def self.ball_used
    need(@battle && @throws==0 && $bag.quantity(BALL)==0,"native use did not consume the one test Ball")
    trace("native item consumed")
    @throws+=1
  end

  def self.end_battle(battle,result)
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
      stable = (pos==[6010,x,y] && AlolaHomeNative.idle?) ? stable+1 : 0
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
    trace("start field VM")
    Game.start_new
    trace("new game ready")
    need(!$DEBUG && $game_map.map_id==278 && defined?(BlueCampaign) && BlueCampaign.active?,
         "stock campaign harness missing")
    AlolaPrimaryZones.load_table("Data/alola-primary-v01-6010-zones.csv")
    AlolaPrimaryZones.install!
    AlolaPrimaryZones.define_singleton_method(:night?) { false }
    BattleCreationHelperMethods.singleton_class.prepend(SceneAdapter)
    EventHandlers.add(:on_wild_species_chosen,:blue_alola_v01_capture_witness,
                      proc { |picked| AlolaPrimaryFieldWitness.slot_chosen(picked) })
    AlolaIkiSeamSaveBoundary.install!
    fence = File.join(profile,"field-fence")
    Dir.mkdir(fence)
    $map_factory.setup(6027)
    need(AlolaStarterEvent.begin_journey("ULTRA_SUN",nonce),"scratch start could not claim Alola")
    $map_factory.setup(6010)
    $PokemonEncounters.setup(6010)
    @can_encounter=false
    @active=true
    @throws=0
    @slot=@battle=@outcome=nil
    $game_system.encounter_disabled=false
    # An able temporary partner prevents the generic empty-party rule from
    # masking the specific before-starter progression condition.
    $player.party << Pokemon.new(:BULBASAUR,5)
    $game_player.moveto(7,7)
    scratch_scene(fence) do
      6.times { walk(4,6,7); walk(6,7,7) }
    end
    trace("12 physical steps before starter finished")
    need(!@slot && !@battle,"wild encounter leaked before the Alola starter")
    $player.party.clear
    journey = $PokemonGlobal.instance_variable_get(AlolaStarterEvent::JOURNEY)
    context = {owner:journey["owner"],edition:journey["edition"],entry: :new_game,region: :alola,
      map_id:6010,event: :route_01_starter_choice,capacity:6}
    need(AlolaStarterDelivery.give(campaign:$PokemonGlobal,party:$player.party,context:context,choice:"ROWLET",
         build:->(id,level){Pokemon.new(id,level)}) == :granted, "scratch starter gate unavailable")
    $game_player.moveto(42,37)
    scratch_scene(fence) do
      6.times { walk(2,42,38); walk(8,42,37) }
    end
    trace("12 physical steps on dry path finished")
    need(!@slot && !@battle,"wild encounter leaked onto the path")
    need($bag.quantity(BALL)==0 && $bag.add(BALL,1) && $game_temp.battle_rules.empty?,
         "capture fixture already used")
    $game_player.moveto(7,7)
    @can_encounter=true
    setBattleRule("single","noexp","nomoney","noanims","outcomevar",-1)
    $PokemonEncounters.reset_step_count
    srand(601060)
    trace("starting scratch capture steps")
    probes = [:pbBattleAnimation,:pbSceneStandby,:pbStartBattle,:pbDisplayMessage,
      :pbDisplayPausedMessage,:pbDisplayConfirmMessage,:pbConfirmMessage,:pbMessageDisplay,
      :pbCommandMenu,:pbItemMenu,:triggerCanUseInBattle,:pbRegisterItem,:pbConsumeItemInBag,
      :pbCommandPhaseLoop,:pbBeginAttackPhase,:pbAttackPhase,:pbAttackPhaseItems,:pbCaptureCalc,:pbThrowPokeBall,:pbStorePokemon,:pbEndBattle,
      :pbRecordAndStoreCaughtPokemon,:pbNameEntry,:pbShowPokedex,:pbPokedex]
    records = 0
    tracer = TracePoint.new(:call,:return,:raise) do |event|
      if event.event == :raise
        ex = event.raised_exception
        if records < 400
          records += 1
          AlolaPrimaryFieldWitness.trace("raise #{ex.class}: #{ex.message} at #{event.path}:#{event.lineno}")
        end
        next
      end
      next unless probes.include?(event.method_id) && records < 400
      records += 1
      AlolaPrimaryFieldWitness.trace("#{event.event} #{event.defined_class} #{event.method_id}")
    end
    tracer.enable do
      scratch_scene(fence) do
        walk(4,6,7)
        50.times do |i|
          break if @outcome
          step = i.even? ? [4,5,7] : [6,6,7]
          walk(*step)
        end
      end
    end
    trace("capture step returned")
    caught=$player.party.last
    need(@outcome==4 && @foe && $player.party.size==2 && caught.personalID==@foe.personalID &&
         caught.poke_ball==BALL && $bag.quantity(BALL)==0 && Dir.empty?(fence),
         "native capture did not keep the wild individual or consumed the wrong inventory")
    File.binwrite("Data/alola-home6027-field_capture.txt",[nonce,MARKER,6010,4].join(","))
    puts "ALOLA_PRIMARY_V01_CAPTURE_NATIVE_EVENT #{caught.species}/#{caught.form}/#{caught.level} ball=#{caught.poke_ball}"
    puts MARKER
  rescue StandardError => error
    fail_fast(error)
  ensure
    @active=false
    $game_temp&.clear_battle_rules
    EventHandlers.remove(:on_wild_species_chosen,:blue_alola_v01_capture_witness)
  end
end
