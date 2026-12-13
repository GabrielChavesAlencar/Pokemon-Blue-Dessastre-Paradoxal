# frozen_string_literal: true
require "json"
require_relative "alola_primary_v01_verdant_wild_native"

# QA harness only. The scene supplies menu choices, while movement,
# battle instantiation, capture, bag consumption and party storage stay native.
module AlolaPrimaryV01VerdantCaptureProbe
  MARKER = "ALOLA_PRIMARY_V01_VERDANT_STEP_CAPTURE_NATIVE_OK"
  COLD = "ALOLA_PRIMARY_V01_VERDANT_CAPTURE_REOPEN_OK"
  W=BlueAlolaV01VerdantWild
  J=AlolaPrimaryV01VerdantPostReconProbe
  H=AlolaPrimaryV01HauProbe
  Y=AlolaPrimaryV01SchoolyardProbe
  INV=BlueAlolaV01VerdantReward::INV
  CAPTURE_STEPS=[[15,26].freeze,[16,26].freeze].freeze
  # The pinned Decades Master Ball is deliberately reusable (Consumable = false).
  # A first-turn Quick Ball exercises the normal bag consumption and capture.
  BALL = :QUICKBALL
  TRACE = "Data/alola-primary-v01-verdant-capture-trace.txt"
  def self.trace(line)
    File.open(TRACE, "ab") { |f| f.puts(line) }
  end

  def self.fail_fast(error)
    trace("field witness exception #{error.class}: #{error.message}")
    error.backtrace.first(15).each { |line| trace(line) }
    File.binwrite("Data/alola-home6027-error.txt",error.full_message)
    # The stock battle scene catches exceptions and can wait for input.
    # This probe runs only in the disposable CI Game.exe.
    exit! 1
  end

  def self.need(ok, msg)
    raise msg unless ok
  end

  module SceneInput
    def pbStartBattle(battle)
      AlolaPrimaryV01VerdantCaptureProbe.start_battle(battle)
      super
    rescue StandardError => error
      AlolaPrimaryV01VerdantCaptureProbe.fail_fast(error)
    end

    def pbCommandMenu(*)
      witness=AlolaPrimaryV01VerdantCaptureProbe
      witness.need($bag.quantity(witness::BALL).positive?, "native battle requested another command after the only Quick Ball")
      1
    rescue StandardError => error
      AlolaPrimaryV01VerdantCaptureProbe.fail_fast(error)
    end
    def pbDisplayConfirmMessage(*); false; end
    def pbDisplayPausedMessage(text,&animation); pbDisplayMessage(text,true,&animation); end

    def pbItemMenu(index, first, &choice)
      witness = AlolaPrimaryV01VerdantCaptureProbe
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
      AlolaPrimaryV01VerdantCaptureProbe.fail_fast(error)
    end

    def pbShowPokedex(species)
      AlolaPrimaryV01VerdantCaptureProbe.with_dex_entry(species) { super(species) }
    rescue StandardError => error
      AlolaPrimaryV01VerdantCaptureProbe.fail_fast(error)
    end

    def pbEndBattle(result)
      AlolaPrimaryV01VerdantCaptureProbe.end_battle(@battle,result)
      super
    rescue StandardError => error
      AlolaPrimaryV01VerdantCaptureProbe.fail_fast(error)
    end
  end

  module SceneAdapter
    def create_battle_scene
      scene = super
      AlolaPrimaryV01VerdantCaptureProbe.active? ? scene.extend(SceneInput) : scene
    end
  end

  # A real catch may present the native Pokédex screen. Press Back once
  # in its input loop, never in field movement or during the battle menus.
  module DexBriefInput
    def trigger?(button)
      witness=AlolaPrimaryV01VerdantCaptureProbe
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
    need(@can_encounter && !@slot && W.rows_here && W::ROWS.any? { |sp,form,_| [sp,form]==[row.species,row.form] } &&
         W::LEVELS.include?(encounter.fetch(1)),"wrong Verdant source slot or encounter outside cleared cave floor")
    trace("native step selected #{row.species}/#{row.form}/#{encounter.fetch(1)}")
    @slot = row
  end

  def self.start_battle(battle)
    foe = battle.pbParty(1).compact
    p = foe.first
    x,y = pos[1..2]
    candidate=@slot
    candidate=BlueStory.replacement(candidate,BlueStory.cap) if candidate && BlueStory.enabled? && BlueStory.cap
    need(@can_encounter && candidate && !@battle && pos[0]==W::MAP && CAPTURE_STEPS.include?([x,y]) &&
         battle.wildBattle? && !battle.trainerBattle? && foe.size==1 &&
         [p.species,p.form,p.level]==[candidate.species,candidate.form,BlueCampaign.wild_level],
         "field battle used a wrong cave, encounter or battle type")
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
      stable = (pos==[W::MAP,x,y] && AlolaHomeNative.idle?) ? stable+1 : 0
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

  def self.run(phase,nonce,saves,profile)
    AlolaPrimaryV01LillieProbe.ensure_stone_catalog
    slot=File.expand_path(SaveData.get_full_path("File A"))
    need(File.dirname(slot).casecmp?(saves) && Dir.children(saves)==[File.basename(slot)],
      "Verdant capture outside disposable profile")
    before=File.binread(slot)
    original=SaveData.read_from_file(slot)
    need(SaveData.valid?(original),"Verdant capture requires a native save")
    SaveData.mark_values_as_unloaded
    Game.load(original)
    need(BlueAlolaV01VerdantPostRecon.state&.fetch("seen") && !File.exist?("Data/Map6012.rxdata"),
      "Verdant capture requires the post-trial clear and sealed Route 3")
    sidecar=File.join(profile,"verdant-caught-session.json")
    fence=File.join(profile,phase+"-fence")
    Dir.mkdir(fence)
    AlolaIkiSeamSaveBoundary.install!
    W.install!
    $player.autosave_steps=0
    $game_system.encounter_disabled=true
    if phase=="verdant_capture_v01_cold"
      record=JSON.parse(File.binread(sidecar))
      caught=$player.party.last
      need(record["nonce"]==nonce && pos==record["position"] && caught &&
        record["caught"]==[caught.personalID,caught.species.to_s,caught.form,caught.level,caught.poke_ball.to_s] &&
        $player.party.map(&:personalID)==record["party"] && $player.owned?(caught.species) &&
        INV.inventory.transform_keys(&:to_s)==record["bag"] && W.rows_here &&
        File.binread(slot)==before && Dir.empty?(fence),"caught Pokémon, Pokédex, inventory or location did not survive reopening")
      File.binwrite("Data/alola-home6027-#{phase}.txt",[nonce,COLD,W::MAP,4].join(","))
      puts COLD
      return
    end

    need(phase=="verdant_capture_v01" && pos==J::ROUTE && $player.party.size.between?(1,5) &&
      $player.party.any?(&:able?) && !File.exist?(sidecar),"Verdant capture lacks its authentic entrance or party space")
    initial=$player.party.map(&:personalID)
    bag=INV.inventory
    BattleCreationHelperMethods.singleton_class.prepend(SceneAdapter)
    Input.singleton_class.prepend(DexBriefInput)
    @dex_open=@dex_dismissed=@dex_expected=false
    EventHandlers.add(:on_wild_species_chosen,:blue_alola_v01_verdant_capture_witness,
      proc { |picked| AlolaPrimaryV01VerdantCaptureProbe.slot_chosen(picked) })
    @active=true
    @can_encounter=false
    @throws=0
    @slot=@battle=@outcome=nil
    srand(603256)
    scratch_scene(fence) do
      Y.action(25,2,J::ROUTE,J::STAND,8,timeout:80)
      need(pos==J::STAND && !@slot && !@battle && !$PokemonEncounters.encounter_possible_here?,
        "native cave wild encounter leaked onto the arrival square")
      need($bag.quantity(BALL)==0 && $bag.add(BALL,1) && $game_temp.battle_rules.empty?,
        "capture fixture already used")
      @can_encounter=true
      $game_system.encounter_disabled=false
      setBattleRule("single","noexp","nomoney","noanims","outcomevar",-1)
      $PokemonEncounters.reset_step_count
      walk(8,15,26)
      60.times do |i|
        break if @outcome
        walk(*(i.even? ? [6,16,26] : [4,15,26]))
      end
    end
    caught=$player.party.last
    need(@outcome==4 && @foe && $player.party.map(&:personalID)==initial+[@foe.personalID] &&
      caught.personalID==@foe.personalID && caught.poke_ball==BALL && INV.inventory==bag &&
      $player.owned?(caught.species) && @dex_dismissed==!!@dex_expected && W.rows_here &&
      Dir.empty?(fence) && File.binread(slot)==before,"capture did not preserve the authentic team, bag or save")
    $game_system.encounter_disabled=false
    need(Game.save("File A",safe:true),"could not save the genuine native capture")
    File.binwrite(sidecar,JSON.generate({"nonce"=>nonce,"position"=>pos,"party"=>$player.party.map(&:personalID),
      "caught"=>[caught.personalID,caught.species.to_s,caught.form,caught.level,caught.poke_ball.to_s],
      "bag"=>INV.inventory.transform_keys(&:to_s)}))
    File.binwrite("Data/alola-home6027-#{phase}.txt",[nonce,MARKER,W::MAP,4].join(","))
    puts MARKER
  rescue StandardError => error
    fail_fast(error)
  ensure
    @active=false
    $game_temp&.clear_battle_rules
    EventHandlers.remove(:on_wild_species_chosen,:blue_alola_v01_verdant_capture_witness)
  end
end
