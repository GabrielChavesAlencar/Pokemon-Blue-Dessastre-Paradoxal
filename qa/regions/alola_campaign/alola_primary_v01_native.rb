# frozen_string_literal: true
require_relative "alola_seam_iki_diagnose"

module AlolaHomeNative
  CASE = "ALOLA_PRIMARY_V01_HOME_ROUTE_CONTENT_NATIVE_OK"
  BASE = "ALOLA_PRIMARY_V01_STOCK_OK"
  PICKUPS = {101 => [:POTION, 14, 9], 102 => [:PARALYZEHEAL, 9, 6]}.freeze
  GRANT = "ALOLA_PRIMARY_V01_TWO_NATIVE_PICKUPS_OK"
  REOPEN = "ALOLA_PRIMARY_V01_TWO_NATIVE_PICKUPS_REOPEN_OK"
  HOME_STAND = [6027, 11, 13].freeze
  ROUTE_STAND = [6010, 42, 37].freeze

  def self.need(ok, msg)
    raise msg unless ok
  end

  def self.position
    [$game_map.map_id, $game_player.x, $game_player.y]
  end

  def self.idle?
    !$game_player.moving? && !$game_player.jumping? && !$game_temp.player_transferring &&
      !pbMapInterpreter.running? && !$game_map.events.values.any?(&:starting)
  end

  def self.step(dir, expected, allowed=true)
    need(idle? && !$game_player.through, "movement not idle")
    need($game_player.passable?($game_player.x, $game_player.y, dir) == allowed,
         "collision mismatch from #{position.inspect}")
    $game_player.move_generic(dir, true)
    deadline = System.uptime + 12
    stable = 0
    loop do
      Graphics.update
      Input.update
      $scene.update
      need(System.uptime < deadline, "expected #{expected.inspect}; actual #{position.inspect}")
      stable = (position == expected && idle?) ? stable + 1 : 0
      break if stable == 3
    end
  end

  def self.check_door(map, width, height, xy, params, expected_ids)
    raw = load_data("Data/Map#{map}.rxdata")
    need([raw.width, raw.height] == [width,height] && raw.events.keys.sort == expected_ids,
         "unexpected map size or an extra event")
    ev = raw.events.fetch(1)
    page = ev.pages.fetch(0)
    need([ev.x, ev.y] == xy && page.trigger == 1 && page.list.map(&:code) == [201,0] &&
         page.list.first.parameters == params, "wrong compiled door destination")
  end

  # Only the display is substituted. The compiled branch, native pbItemBall,
  # ItemStorageHelper, refresh, and save/load run unchanged.
  module PickupMessages
    def pbMessage(*args, **kwargs, &block)
      return super unless AlolaHomeNative.capture_message(args[0])
      0
    end

    def pbItemBall(item, *args, **kwargs, &block)
      result = super
      AlolaHomeNative.record_item_result(item, result)
      result
    end

    private :pbMessage, :pbItemBall
  end

  def self.capture_message(message)
    return false unless @pickup_messages
    @pickup_messages << message
    true
  end

  def self.record_item_result(item, result)
    @pickup_calls << [item, result] if @pickup_calls
  end

  def self.pickup_state(id, taken)
    event = $game_map.events.fetch(id)
    need(($game_self_switches[[6010, id, "A"]] == true) == taken &&
         event.character_name == (taken ? "" : "AlolaV01ItemBallKanto"),
         "pickup #{id} switch/graphic mismatch")
  end

  def self.use_pickup(id, should_start, expected_result = nil)
    item, x, y = PICKUPS.fetch(id)
    need(position == [6010, x,y] && idle?, "incorrect pickup approach")
    $game_player.turn_up
    @pickup_messages = []
    @pickup_calls = []
    need($game_player.check_event_trigger_there([0]) == should_start, "unexpected Action result for #{item}")
    deadline = System.uptime + 12
    stable = 0
    until stable >= 4
      Graphics.update
      Input.update
      $scene.update
      need(System.uptime < deadline, "pickup interpreter never settled: #{item}")
      stable = idle? ? stable + 1 : 0
    end
    expected_calls = should_start ? [[item, expected_result]] : []
    need(@pickup_calls == expected_calls && (should_start || @pickup_messages.empty?),
         "pickup #{item}: expected native result #{expected_calls.inspect}, got #{@pickup_calls.inspect} with #{@pickup_messages.length} messages")
  ensure
    @pickup_calls = nil
    @pickup_messages = nil
  end

  def self.with_full_pocket(item)
    pocket = GameData::Item.get(item).pocket
    sizes = Settings::BAG_MAX_POCKET_SIZE
    test_sizes = sizes.dup
    test_sizes[pocket-1] = 1
    cap = Settings::BAG_MAX_PER_SLOT
    Settings.send(:remove_const, :BAG_MAX_POCKET_SIZE)
    Settings.const_set(:BAG_MAX_POCKET_SIZE, test_sizes.freeze)
    need($bag.add(item, cap) && $bag.quantity(item) == cap && !$bag.can_add?(item),
         "could not saturate the scratch pocket using native bag methods")
    yield cap
    need($bag.remove(item, cap) && $bag.quantity(item) == 0, "scratch pocket cleanup failed")
  ensure
    if sizes && Settings::BAG_MAX_POCKET_SIZE != sizes
      Settings.send(:remove_const, :BAG_MAX_POCKET_SIZE)
      Settings.const_set(:BAG_MAX_POCKET_SIZE, sizes)
    end
  end

  def self.pickup_scene(fence)
    old = $scene
    $scene = Scene_Map.new
    $game_system.encounter_disabled = true
    $scene.send(:createSpritesets)
    Graphics.transition(0)
    AlolaIkiSeamSaveBoundary.with(AlolaIkiSeamSaveBoundary::Fence.new(fence)) { yield }
  ensure
    $scene.send(:disposeSpritesets) if $scene.respond_to?(:disposeSpritesets,true)
    $scene = old
  end

  def self.run_pickups(phase, nonce, saves, profile)
    Object.prepend(PickupMessages)
    AlolaIkiSeamSaveBoundary.install!
    slot = File.expand_path(SaveData.get_full_path("File A"))
    need(File.dirname(slot).casecmp?(saves), "slot is not inside scratch saves")
    if phase == "pickup_grant"
      need(Dir.empty?(saves), "scratch slot already used")
      Game.start_new
      need($game_map.map_id == 278, "stock start changed")
      $map_factory.setup(6010)
      _,x,y = PICKUPS.fetch(101)
      $game_player.moveto(x,y)
      pickup_scene(saves) do
        pickup_state(101,false)
        with_full_pocket(:POTION) do |cap|
          use_pickup(101,true,false)
          pickup_state(101,false)
          need($bag.quantity(:POTION) == cap, "failed pickup mutated full bag")
        end
        PICKUPS.each do |id,(item,px,py)|
          $game_player.moveto(px,py)
          need($bag.quantity(item) == 0, "unexpected initial pickup inventory")
          pickup_state(id,false)
          use_pickup(id,true,true)
          pickup_state(id,true)
          use_pickup(id,false)
          need($bag.quantity(item) == 1, "pickup was not granted exactly once")
        end
      end
      # Anchors of the four land groups will be selected against these real
      # terrain positions, not against the decorative preview colors.
      grass = []
      $game_map.height.times do |y0|
        $game_map.width.times do |x0|
          grass << [x0,y0] if $game_map.terrain_tag(x0,y0).land_wild_encounters
        end
      end
      need(!grass.empty? && grass.length < $game_map.width * $game_map.height,
           "no distinguishable native grass terrain")
      File.binwrite("Data/alola-primary-v01-6010-grass.csv", grass.map { |xy| xy.join(",") }.join("\n")+"\n")
      need(Dir.empty?(saves) && Game.save("File A", safe:true) &&
           Dir.children(saves) == [File.basename(slot)] &&
           SaveData.valid?(SaveData.read_from_file(slot)), "native scratch save not written")
      marker = GRANT
    else
      need(phase == "pickup_reopen" && Dir.children(saves) == [File.basename(slot)] &&
           File.file?(slot) && !File.symlink?(slot), "missing exact disposable slot")
      before = File.binread(slot)
      data = SaveData.read_from_file(slot)
      need(SaveData.valid?(data), "scratch save invalid before reopen")
      SaveData.mark_values_as_unloaded
      Game.load(data)
      need($scene.is_a?(Scene_Map) && position == [6010,9,6], "native load did not restore location")
      fence = File.join(profile,"pickup-fence")
      Dir.mkdir(fence)
      pickup_scene(fence) do
        PICKUPS.each do |id,(item,px,py)|
          $game_player.moveto(px,py)
          pickup_state(id,true)
          use_pickup(id,false)
          need($bag.quantity(item) == 1, "reopen restored or duplicated the pickup")
        end
      end
      need(Dir.empty?(fence) && Dir.children(saves) == [File.basename(slot)] &&
           File.binread(slot) == before, "cold load rewrote a save")
      marker = REOPEN
    end
    File.binwrite("Data/alola-home6027-#{phase}.txt", [nonce,marker,6010,2].join(","))
    puts marker
  end

  def self.run_zones(nonce, saves)
    require_relative "alola_primary_v01_native_zones"
    need(Dir.children(saves).length==1, "expected the pickup scratch slot, not an installed game")
    Game.start_new
    stock = $PokemonEncounters.encounter_possible_here?
    need($game_map.map_id==278 && !AlolaPrimaryZones.owns_map?, "missing original stock map")
    AlolaPrimaryZones.load_table("Data/alola-primary-v01-6010-zones.csv")
    AlolaPrimaryZones.install!
    need($PokemonEncounters.encounter_possible_here? == stock,"stock map encounter behavior changed")
    $map_factory.setup(6027)
    need(AlolaStarterEvent.begin_journey("ULTRA_SUN",nonce), "scratch Alola new-game contract unavailable")
    $map_factory.setup(6010)
    $PokemonEncounters.setup(6010)
    $game_player.moveto(3,7)
    need(!$PokemonEncounters.encounter_possible_here?, "wild before the starter")
    journey = $PokemonGlobal.instance_variable_get(AlolaStarterEvent::JOURNEY)
    context = {owner:journey["owner"],edition:journey["edition"],entry: :new_game,region: :alola,
      map_id:6010,event: :route_01_starter_choice,capacity:6}
    need(AlolaStarterDelivery.give(campaign:$PokemonGlobal,party:$player.party,context:context,choice:"ROWLET",
         build:->(id,level){Pokemon.new(id,level)}) == :granted, "scratch starter could not be issued")
    # Journey::Wild finalizes the generated level at BlueCampaign.wild_level,
    # after the real USUM slot is drawn. Test them as distinct policies.
    need(BlueCampaign.active? && $player.party.map(&:level)==[5],
         "campaign balancing is not active on the scratch starter")
    native_level = BlueCampaign.wild_level
    need(native_level==2,"stock campaign wild formula changed for a level-5 starter")
    [false,true].each do |night|
      AlolaPrimaryZones.define_singleton_method(:night?) { night }
      [
        [[3,7],2..3,night ? [:CATERPIE,:BUNEARY,:RATTATA] : [:CATERPIE,:BUNEARY,:YUNGOOS]],
        [[51,44],4..7,[:SLOWPOKE,:WINGULL,:INKAY]]
      ].each do |(x,y),levels,expected_species|
        $game_player.moveto(x,y)
        stats = {}
        need($PokemonEncounters.encounter_possible_here? && $PokemonEncounters.encounter_type == :Land,
             "native engine did not expose grass at #{x},#{y}")
        srand(6010+x+y)
        240.times do
          species,level = $PokemonEncounters.choose_wild_pokemon(:Land)
          row = GameData::Species.get(species)
          need(expected_species.include?(row.species) && levels.include?(level),
               "wrong species or slot level in native zone #{x},#{y}: #{species}/#{level}")
          need(row.form==(row.species==:RATTATA ? 1 : 0), "wrong chosen form")
          poke = pbGenerateWildPokemon(species,level)
          need(poke.species==row.species && poke.form==row.form && poke.level==native_level,
               "zone #{x},#{y}, night=#{night}: expected #{[row.species,row.form,native_level].inspect}, generated #{[poke.species,poke.form,poke.level].inspect}")
          stats[poke.species] = true
        end
        need(stats.keys.sort == expected_species.sort,"one species never selected")
      end
    end
    # One additional generation checks the same balance formula with a
    # distinct scratch party level, while the source slots stay unchanged.
    $game_player.moveto(3,7)
    $player.party[0].level=10
    species,level = $PokemonEncounters.choose_wild_pokemon(:Land)
    normal = pbGenerateWildPokemon(species,level)
    need((2..3).include?(level) && normal.level==4 && BlueCampaign.wild_level==4,
         "source slot or native balancing did not remain independent")
    $player.party[0].level=5
    puts "ALOLA_PRIMARY_ZONE_BALANCE_POLICY_OK source_slot=#{level} generated=#{normal.level}"
    [[42,37],[49,8],[17,15],[28,16]].each do |x,y|
      $game_player.moveto(x,y)
      need(!$PokemonEncounters.encounter_possible_here? && !$PokemonEncounters.encounter_type,
           "path or unaudited zone started encounters: #{x},#{y}")
    end
    $game_player.moveto(51,44)
    $PokemonGlobal.surfing = true
    need(!$PokemonEncounters.encounter_possible_here?,"Surf unlocked without Lapras")
    $PokemonGlobal.surfing = false
    $map_factory.setup(6027)
    $PokemonEncounters.setup(6027)
    need(!$PokemonEncounters.encounter_possible_here?, "wild in the player's house")
    $map_factory.setup(278)
    $PokemonEncounters.setup(278)
    $game_player.moveto($data_system.start_x,$data_system.start_y)
    need($PokemonEncounters.encounter_possible_here? == stock,"stock behavior did not restore")
    marker = "ALOLA_PRIMARY_V01_NATIVE_ZONES_TWO_TABLES_OK"
    File.binwrite("Data/alola-home6027-zones.txt",[nonce,marker,6010,78,960].join(","))
    puts marker
  end

  def self.run
    nonce = ENV.fetch("BLUE_ALOLA_HOME6027_NONCE")
    profile = File.realpath(ENV.fetch("BLUE_ALOLA_HOME6027_PROFILE"))
    saves = File.realpath(File.join(profile,"saves"))
    need(nonce.match?(/\A[0-9a-f]{24}\z/) && File.dirname(saves).downcase == profile.downcase, "not an empty disposable profile")
    SaveData.send(:remove_const,:SAVE_DIR)
    SaveData.const_set(:SAVE_DIR,saves.freeze)
    SaveData.initialize_bootup_values
    phase = ENV.fetch("BLUE_ALOLA_HOME6027_PHASE")
    if %w[lush_petals_v01 lush_petals_v01_cold].include?(phase)
      require_relative "alola_primary_v01_lush_petals_native"
      return AlolaPrimaryV01LushPetalsProbe.run(phase,nonce,saves,profile)
    end
    if %w[cemetery_petal_v01 cemetery_petal_v01_cold].include?(phase)
      require_relative "alola_primary_v01_hauoli_cemetery_native"
      return AlolaPrimaryV01CemeteryProbe.run(phase,nonce,saves,profile)
    end
    if %w[mina_trial_v01 mina_trial_v01_cold].include?(phase)
      require_relative "alola_primary_v01_mina_trial_native"
      return AlolaPrimaryV01MinaTrialProbe.run(phase,nonce,saves,profile)
    end
    if %w[mina_houseboat_v01 mina_houseboat_v01_cold].include?(phase)
      require_relative "alola_primary_v01_mina_houseboat_native"
      return AlolaPrimaryV01MinaHouseboatProbe.run(phase,nonce,saves,profile)
    end
    if %w[ultra_return_v01 ultra_return_v01_cold].include?(phase)
      require_relative "alola_primary_v01_ultra_return_native"
      return AlolaPrimaryV01UltraReturnProbe.run(phase,nonce,saves,profile)
    end
    if %w[ultra_necrozma_v01 ultra_necrozma_v01_cold].include?(phase)
      require_relative "alola_primary_v01_ultra_necrozma_native"
      return AlolaPrimaryV01UltraNecrozmaProbe.run(phase,nonce,saves,profile)
    end
    if %w[megalo_tower_v01 megalo_tower_v01_cold].include?(phase)
      require_relative "alola_primary_v01_megalo_tower_native"
      return AlolaPrimaryV01MegaloTowerProbe.run(phase,nonce,saves,profile)
    end
    if %w[ultra_warp_ride_v01 ultra_warp_ride_v01_cold].include?(phase)
      require_relative "alola_primary_v01_ultra_warp_ride_native"
      return AlolaPrimaryV01UltraWarpRideProbe.run(phase,nonce,saves,profile)
    end
    if %w[altar_ceremony_v01 altar_ceremony_v01_cold altar_ceremony_v01_win].include?(phase)
      require_relative "alola_primary_v01_altar_ceremony_native"
      return AlolaPrimaryV01AltarCeremonyProbe.run(phase,nonce,saves,profile)
    end
    if %w[captainless_trial_v01 captainless_trial_v01_cold].include?(phase)
      require_relative "alola_primary_v01_captainless_trial_native"
      return AlolaPrimaryV01CaptainlessTrialProbe.run(phase,nonce,saves,profile)
    end
    if %w[vast_poni_final_valley_v01 vast_poni_final_valley_v01_cold].include?(phase)
      require_relative "alola_primary_v01_vast_poni_final_valley_native"
      return AlolaPrimaryV01VastPoniFinalValleyProbe.run(phase,nonce,saves,profile)
    end
    if %w[vast_poni_third_v01 vast_poni_third_v01_cold].include?(phase)
      require_relative "alola_primary_v01_vast_poni_third_native"
      return AlolaPrimaryV01VastPoniThirdProbe.run(phase,nonce,saves,profile)
    end
    if %w[vast_poni_caves_v01 vast_poni_caves_v01_cold].include?(phase)
      require_relative "alola_primary_v01_vast_poni_caves_native"
      return AlolaPrimaryV01VastPoniCavesProbe.run(phase,nonce,saves,profile)
    end
    if %w[vast_poni_entry_v01 vast_poni_entry_v01_cold].include?(phase)
      require_relative "alola_primary_v01_vast_poni_entry_native"
      return AlolaPrimaryV01VastPoniEntryProbe.run(phase,nonce,saves,profile)
    end
    if %w[poni_skull_gate_v01 poni_skull_gate_v01_cold].include?(phase)
      require_relative "alola_primary_v01_poni_skull_gate_native"
      return AlolaPrimaryV01PoniSkullGateProbe.run(phase,nonce,saves,profile)
    end
    if %w[exeggutor_flute_v01 exeggutor_flute_v01_cold].include?(phase)
      require_relative "alola_primary_v01_exeggutor_flute_native"
      return AlolaPrimaryV01ExeggutorFluteProbe.run(phase,nonce,saves,profile)
    end
    if %w[exeggutor_rescue_v01 exeggutor_rescue_v01_cold].include?(phase)
      require_relative "alola_primary_v01_exeggutor_rescue_native"
      return AlolaPrimaryV01ExeggutorRescueProbe.run(phase,nonce,saves,profile)
    end
    if %w[exeggutor_ferry_v01 exeggutor_ferry_v01_cold].include?(phase)
      require_relative "alola_primary_v01_exeggutor_ferry_native"
      return AlolaPrimaryV01ExeggutorFerryProbe.run(phase,nonce,saves,profile)
    end
    if %w[hapu_ceremony_v01 hapu_ceremony_v01_cold].include?(phase)
      require_relative "alola_primary_v01_hapu_ceremony_native"
      return AlolaPrimaryV01HapuCeremonyProbe.run(phase,nonce,saves,profile)
    end
    if %w[poni_stone_puzzle_v01 poni_stone_puzzle_v01_cold].include?(phase)
      require_relative "alola_primary_v01_poni_stone_puzzle_native"
      return AlolaPrimaryV01PoniStonePuzzleProbe.run(phase,nonce,saves,profile)
    end
    if %w[poni_hope_approach_v01 poni_hope_approach_v01_cold].include?(phase)
      require_relative "alola_primary_v01_poni_hope_approach_native"
      return AlolaPrimaryV01PoniHopeApproachProbe.run(phase,nonce,saves,profile)
    end
    if %w[machamp_shove_v01 machamp_shove_v01_cold].include?(phase)
      require_relative "alola_primary_v01_machamp_shove_native"
      return AlolaPrimaryV01MachampShoveProbe.run(phase,nonce,saves,profile)
    end
    if %w[ancient_poni_path_v01 ancient_poni_path_v01_cold].include?(phase)
      require_relative "alola_primary_v01_ancient_poni_path_native"
      return AlolaPrimaryV01AncientPoniPathProbe.run(phase,nonce,saves,profile)
    end
    if %w[poni_berries_v01 poni_berries_v01_cold].include?(phase)
      require_relative "alola_primary_v01_poni_berry_piles_native"
      return AlolaPrimaryV01PoniBerryPilesProbe.run(phase,nonce,saves,profile)
    end
    if %w[poni_pickups_v01 poni_pickups_v01_cold].include?(phase)
      require_relative "alola_primary_v01_poni_pickups_native"
      return AlolaPrimaryV01PoniPickupsProbe.run(phase,nonce,saves,profile)
    end
    if %w[poni_wilds_trainers_v01 poni_wilds_trainers_v01_cold].include?(phase)
      require_relative "alola_primary_v01_poni_wilds_trainers_native"
      return AlolaPrimaryV01PoniWildsTrainersProbe.run(phase,nonce,saves,profile)
    end
    if %w[poni_wild_encounters_v01 poni_wild_encounters_v01_cold].include?(phase)
      require_relative "alola_primary_v01_poni_wild_encounters_native"
      return AlolaPrimaryV01PoniWildEncounterProbe.run(phase,nonce,saves,profile)
    end
    if %w[poni_wilds_v01 poni_wilds_v01_cold].include?(phase)
      require_relative "alola_primary_v01_poni_wilds_native"
      return AlolaPrimaryV01PoniWildsProbe.run(phase,nonce,saves,profile)
    end
    if %w[aether_depart_poni_v01 aether_depart_poni_v01_cold].include?(phase)
      require_relative "alola_primary_v01_aether_depart_poni_native"
      return AlolaPrimaryV01AetherDepartPoniProbe.run(phase,nonce,saves,profile)
    end
    if %w[aether_lusamine_v01 aether_lusamine_v01_cold].include?(phase)
      require_relative "alola_primary_v01_aether_lusamine_native"
      return AlolaPrimaryV01AetherLusamineProbe.run(phase,nonce,saves,profile)
    end
    if %w[aether_mansion_v01 aether_mansion_v01_cold].include?(phase)
      require_relative "alola_primary_v01_aether_mansion_native"
      return AlolaPrimaryV01AetherMansionProbe.run(phase,nonce,saves,profile)
    end
    if %w[aether_guzma_v01 aether_guzma_v01_cold].include?(phase)
      require_relative "alola_primary_v01_aether_guzma_native"
      return AlolaPrimaryV01AetherGuzmaProbe.run(phase,nonce,saves,profile)
    end
    if %w[aether_garden_v01 aether_garden_v01_cold].include?(phase)
      require_relative "alola_primary_v01_aether_garden_native"
      return AlolaPrimaryV01AetherGardenProbe.run(phase,nonce,saves,profile)
    end
    if %w[aether_counterattack_v01 aether_counterattack_v01_cold].include?(phase)
      require_relative "alola_primary_v01_aether_counterattack_native"
      return AlolaPrimaryV01AetherCounterattackProbe.run(phase,nonce,saves,profile)
    end
    if %w[aether_lab_search_v01 aether_lab_search_v01_cold].include?(phase)
      require_relative "alola_primary_v01_aether_lab_search_native"
      return AlolaPrimaryV01AetherLabSearchProbe.run(phase,nonce,saves,profile)
    end
    if %w[aether_rescue_labs_v01 aether_rescue_labs_v01_cold].include?(phase)
      require_relative "alola_primary_v01_aether_rescue_labs_native"
      return AlolaPrimaryV01AetherRescueLabsProbe.run(phase,nonce,saves,profile)
    end
    if %w[aether_rescue_faba_v01 aether_rescue_faba_v01_cold].include?(phase)
      require_relative "alola_primary_v01_aether_rescue_faba_native"
      return AlolaPrimaryV01AetherRescueFabaProbe.run(phase,nonce,saves,profile)
    end
    if %w[aether_rescue_dock_v01 aether_rescue_dock_v01_cold].include?(phase)
      require_relative "alola_primary_v01_aether_rescue_dock_native"
      return AlolaPrimaryV01AetherRescueDockProbe.run(phase,nonce,saves,profile)
    end
    if %w[nanu_grand_trial_v01 nanu_grand_trial_v01_cold].include?(phase)
      require_relative "alola_primary_v01_nanu_trial_native"
      return AlolaPrimaryV01NanuTrialProbe.run(phase,nonce,saves,profile)
    end
    if %w[aether_gladion_v01 aether_gladion_v01_cold].include?(phase)
      require_relative "alola_primary_v01_aether_gladion_native"
      return AlolaPrimaryV01AetherGladionProbe.run(phase,nonce,saves,profile)
    end
    if %w[shady_guzma_v01 shady_guzma_v01_cold].include?(phase)
      require_relative "alola_primary_v01_shady_guzma_native"
      return AlolaPrimaryV01ShadyGuzmaProbe.run(phase,nonce,saves,profile)
    end
    if %w[shady_roof_v01 shady_roof_v01_cold].include?(phase)
      require_relative "alola_primary_v01_shady_roof_native"
      return AlolaPrimaryV01ShadyRoofProbe.run(phase,nonce,saves,profile)
    end
    if %w[shady_clues_v01 shady_clues_v01_cold].include?(phase)
      require_relative "alola_primary_v01_shady_clues_native"
      return AlolaPrimaryV01ShadyCluesProbe.run(phase,nonce,saves,profile)
    end
    if %w[po_gate_v01 po_gate_v01_cold].include?(phase)
      require_relative "alola_primary_v01_po_town_gate_native"
      return AlolaPrimaryV01PoTownGateProbe.run(phase,nonce,saves,profile)
    end
    if %w[po_corridor_v01 po_corridor_v01_cold].include?(phase)
      require_relative "alola_primary_v01_po_town_corridor_native"
      return AlolaPrimaryV01PoTownCorridorProbe.run(phase,nonce,saves,profile)
    end
    if %w[sharpedo_v01 sharpedo_v01_cold].include?(phase)
      require_relative "alola_primary_v01_sharpedo_native"
      return AlolaPrimaryV01SharpedoProbe.run(phase,nonce,saves,profile)
    end
    if %w[po_request_v01 po_request_v01_cold].include?(phase)
      require_relative "alola_primary_v01_po_town_request_native"
      return AlolaPrimaryV01PoTownRequestProbe.run(phase,nonce,saves,profile)
    end
    if %w[mimikyu_v01 mimikyu_v01_cold].include?(phase)
      require_relative "alola_primary_v01_mimikyu_trial_native"
      return AlolaPrimaryV01MimikyuProbe.run(phase,nonce,saves,profile)
    end
    if %w[megamart_photos_v01 megamart_photos_v01_cold].include?(phase)
      require_relative "alola_primary_v01_megamart_trial_native"
      return AlolaPrimaryV01MegamartTrialProbe.run(phase,nonce,saves,profile)
    end
    if %w[megamart_approach_v01 megamart_approach_v01_cold].include?(phase)
      require_relative "alola_primary_v01_megamart_approach_native"
      return AlolaPrimaryV01MegamartApproachProbe.run(phase,nonce,saves,profile)
    end
    if %w[aether_skull_v01 aether_skull_v01_cold].include?(phase)
      require_relative "alola_primary_v01_aether_house_skull_native"
      return AlolaPrimaryV01AetherHouseSkullProbe.run(phase,nonce,saves,profile)
    end
    if %w[aether_house_v01 aether_house_v01_cold].include?(phase)
      require_relative "alola_primary_v01_aether_house_native"
      return AlolaPrimaryV01AetherHouseProbe.run(phase,nonce,saves,profile)
    end
    if %w[aether_approach_v01 aether_approach_v01_cold].include?(phase)
      require_relative "alola_primary_v01_aether_approach_native"
      return AlolaPrimaryV01AetherApproachProbe.run(phase,nonce,saves,profile)
    end
    if %w[tapu_village_v01 tapu_village_v01_cold].include?(phase)
      require_relative "alola_primary_v01_tapu_village_native"
      return AlolaPrimaryV01TapuVillageProbe.run(phase,nonce,saves,profile)
    end
    if %w[route13_v01 route13_v01_cold].include?(phase)
      require_relative "alola_primary_v01_route13_native"
      return AlolaPrimaryV01Route13Probe.run(phase,nonce,saves,profile)
    end
    if %w[mudsdale_v01 mudsdale_v01_cold].include?(phase)
      require_relative "alola_primary_v01_mudsdale_native"
      return AlolaPrimaryV01MudsdaleProbe.run(phase,nonce,saves,profile)
    end
    if %w[route11_v01 route11_v01_cold].include?(phase)
      require_relative "alola_primary_v01_route11_native"
      return AlolaPrimaryV01Route11Probe.run(phase,nonce,saves,profile)
    end
    if %w[malie_guzma_v01 malie_guzma_v01_cold].include?(phase)
      require_relative "alola_primary_v01_malie_guzma_native"
      return AlolaPrimaryV01MalieGuzmaProbe.run(phase,nonce,saves,profile)
    end
    if %w[sophocles_trial_v01 sophocles_trial_v01_cold].include?(phase)
      require_relative "alola_primary_v01_sophocles_trial_native"
      return AlolaPrimaryV01SophoclesTrialProbe.run(phase,nonce,saves,profile)
    end
    if %w[hokulani_observatory_v01 hokulani_observatory_v01_cold].include?(phase)
      require_relative "alola_primary_v01_hokulani_observatory_native"
      return AlolaPrimaryV01HokulaniObservatoryProbe.run(phase,nonce,saves,profile)
    end
    if %w[hokulani_bus_v01 hokulani_bus_v01_cold].include?(phase)
      require_relative "alola_primary_v01_hokulani_bus_native"
      return AlolaPrimaryV01HokulaniBusProbe.run(phase,nonce,saves,profile)
    end
    if %w[malie_library_v01 malie_library_v01_cold].include?(phase)
      require_relative "alola_primary_v01_malie_library_native"
      return AlolaPrimaryV01MalieLibraryProbe.run(phase,nonce,saves,profile)
    end
    if %w[ulaula_arrival_v01 ulaula_arrival_v01_cold].include?(phase)
      require_relative "alola_primary_v01_ulaula_arrival_native"
      return AlolaPrimaryV01UlaulaArrivalProbe.run(phase,nonce,saves,profile)
    end
    if %w[first_nihilego_v01 first_nihilego_v01_cold].include?(phase)
      require_relative "alola_primary_v01_first_nihilego_native"
      return AlolaPrimaryV01FirstNihilegoProbe.run(phase,nonce,saves,profile)
    end
    if %w[aether_visit_v01 aether_visit_v01_cold].include?(phase)
      require_relative "alola_primary_v01_aether_visit_native"
      return AlolaPrimaryV01AetherVisitProbe.run(phase,nonce,saves,profile)
    end
    if %w[hano_resort_v01 hano_resort_v01_cold].include?(phase)
      require_relative "alola_primary_v01_hano_resort_native"
      return AlolaPrimaryV01HanoResortProbe.run(phase,nonce,saves,profile)
    end
    if %w[charizard_glide_v01 charizard_glide_v01_cold].include?(phase)
      require_relative "alola_primary_v01_charizard_glide_native"
      return AlolaPrimaryV01CharizardGlideProbe.run(phase,nonce,saves,profile)
    end
    if %w[olivia_grand_trial_v01 olivia_grand_trial_v01_cold].include?(phase)
      require_relative "alola_primary_v01_olivia_grand_trial_native"
      return AlolaPrimaryV01OliviaGrandTrialProbe.run(phase,nonce,saves,profile)
    end
    if %w[life_corridor_v01 life_corridor_v01_cold].include?(phase)
      require_relative "alola_primary_v01_life_corridor_native"
      return AlolaPrimaryV01LifeCorridorProbe.run(phase,nonce,saves,profile)
    end
    if %w[konikoni_shop_v01 konikoni_shop_v01_cold].include?(phase)
      require_relative "alola_primary_v01_konikoni_shop_native"
      return AlolaPrimaryV01KonikoniShopProbe.run(phase,nonce,saves,profile)
    end
    if %w[diglett_route9_v01 diglett_route9_v01_cold].include?(phase)
      require_relative "alola_primary_v01_diglett_route9_native"
      return AlolaPrimaryV01DiglettRoute9Probe.run(phase,nonce,saves,profile)
    end
    if %w[dimensional_lab_v01 dimensional_lab_v01_cold].include?(phase)
      require_relative "alola_primary_v01_dimensional_lab_native"
      return AlolaPrimaryV01DimensionalLabProbe.run(phase,nonce,saves,profile)
    end
    if %w[lush_totem_v01 lush_totem_v01_cold].include?(phase)
      require_relative "alola_primary_v01_lush_totem_native"
      return AlolaPrimaryV01LushTotemProbe.run(phase,nonce,saves,profile)
    end
    if %w[lush_forage_v01 lush_forage_v01_cold].include?(phase)
      require_relative "alola_primary_v01_lush_forage_native"
      return AlolaPrimaryV01LushForageProbe.run(phase,nonce,saves,profile)
    end
    if %w[lush_corridor_v01 lush_corridor_v01_cold].include?(phase)
      require_relative "alola_primary_v01_lush_corridor_native"
      return AlolaPrimaryV01LushCorridorProbe.run(phase,nonce,saves,profile)
    end
    if %w[dividing_peak_v01 dividing_peak_v01_cold].include?(phase)
      require_relative "alola_primary_v01_dividing_peak_native"
      return AlolaPrimaryV01DividingPeakProbe.run(phase,nonce,saves,profile)
    end
    if %w[wela_trial_v01 wela_trial_v01_cold].include?(phase)
      require_relative "alola_primary_v01_wela_trial_native"
      return AlolaPrimaryV01WelaTrialProbe.run(phase,nonce,saves,profile)
    end
    if %w[wela_summit_v01 wela_summit_v01_cold].include?(phase)
      require_relative "alola_primary_v01_wela_summit_native"
      return AlolaPrimaryV01WelaSummitProbe.run(phase,nonce,saves,profile)
    end
    if %w[wela_corridor_v01 wela_corridor_v01_cold].include?(phase)
      require_relative "alola_primary_v01_wela_corridor_native"
      return AlolaPrimaryV01WelaCorridorProbe.run(phase,nonce,saves,profile)
    end
    if %w[royal_practice_v01 royal_practice_v01_cold].include?(phase)
      require_relative "alola_primary_v01_royal_practice_native"
      return AlolaPrimaryV01RoyalPracticeProbe.run(phase,nonce,saves,profile)
    end
    if %w[royal_dome_v01 royal_dome_v01_cold].include?(phase)
      require_relative "alola_primary_v01_royal_dome_native"
      return AlolaPrimaryV01RoyalDomeProbe.run(phase,nonce,saves,profile)
    end
    if %w[route6_corridor_v01 route6_corridor_v01_cold].include?(phase)
      require_relative "alola_primary_v01_route6_corridor_native"
      return AlolaPrimaryV01Route6CorridorProbe.run(phase,nonce,saves,profile)
    end
    if %w[brooklet_trial_v01 brooklet_trial_v01_cold].include?(phase)
      require_relative "alola_primary_v01_brooklet_trial_native"
      return AlolaPrimaryV01BrookletTrialProbe.run(phase,nonce,saves,profile)
    end
    if %w[brooklet_lana_v01 brooklet_lana_v01_cold].include?(phase)
      require_relative "alola_primary_v01_brooklet_lana_native"
      return AlolaPrimaryV01BrookletLanaProbe.run(phase,nonce,saves,profile)
    end
    if %w[route5_story_v01 route5_story_v01_cold].include?(phase)
      require_relative "alola_primary_v01_route5_story_native"
      return AlolaPrimaryV01Route5StoryProbe.run(phase,nonce,saves,profile)
    end
    if %w[stoutland_search_v01 stoutland_search_v01_cold].include?(phase)
      require_relative "alola_primary_v01_stoutland_search_native"
      return AlolaPrimaryV01StoutlandSearchProbe.run(phase,nonce,saves,profile)
    end
    if %w[paniola_story_v01 paniola_story_v01_cold].include?(phase)
      require_relative "alola_primary_v01_paniola_story_native"
      return AlolaPrimaryV01PaniolaProbe.run(phase,nonce,saves,profile)
    end
    if %w[route4_corridor_v01 route4_corridor_v01_cold].include?(phase)
      require_relative "alola_primary_v01_route4_corridor_native"
      return AlolaPrimaryV01Route4CorridorProbe.run(phase,nonce,saves,profile)
    end
    if %w[heahea_story_v01 heahea_story_v01_cold].include?(phase)
      require_relative "alola_primary_v01_heahea_story_native"
      return AlolaPrimaryV01HeaheaStoryProbe.run(phase,nonce,saves,profile)
    end
    if %w[mantine_crossing_v01 mantine_crossing_v01_cold].include?(phase)
      require_relative "alola_primary_v01_mantine_crossing_native"
      return AlolaPrimaryV01MantineCrossingProbe.run(phase,nonce,saves,profile)
    end
    if %w[photo_club_v01 photo_club_v01_cold].include?(phase)
      require_relative "alola_primary_v01_photo_club_native"
      return AlolaPrimaryV01PhotoClubProbe.run(phase,nonce,saves,profile)
    end
    if %w[tauros_iki_v01 tauros_iki_v01_cold].include?(phase)
      require_relative "alola_primary_v01_tauros_iki_native"
      return AlolaPrimaryV01TaurosIkiProbe.run(phase,nonce,saves,profile)
    end
    if %w[iki_grand_trial_v01 iki_grand_trial_v01_cold].include?(phase)
      require_relative "alola_primary_v01_iki_grand_trial_native"
      return AlolaPrimaryV01IkiGrandTrialProbe.run(phase,nonce,saves,profile)
    end
    if %w[route3_return_v01 route3_return_v01_cold].include?(phase)
      require_relative "alola_primary_v01_route3_return_native"
      return AlolaPrimaryV01Route3ReturnProbe.run(phase,nonce,saves,profile)
    end
    if %w[route3_bridge_v01 route3_bridge_v01_cold].include?(phase)
      require_relative "alola_primary_v01_route3_bridge_native"
      return AlolaPrimaryV01Route3BridgeProbe.run(phase,nonce,saves,profile)
    end
    if %w[route3_hau_v01 route3_hau_v01_cold].include?(phase)
      require_relative "alola_primary_v01_route3_hau_native"
      return AlolaPrimaryV01Route3HauProbe.run(phase,nonce,saves,profile)
    end
    if phase=="melemele_wild_v01"
      require_relative "alola_primary_v01_melemele_wild_native"
      return AlolaPrimaryV01MelemeleWildProbe.run(phase,nonce,saves,profile)
    end
    if %w[seaward_rescue_v01 seaward_rescue_v01_cold].include?(phase)
      require_relative "alola_primary_v01_seaward_rescue_native"
      return AlolaPrimaryV01SeawardRescueProbe.run(phase,nonce,saves,profile)
    end
    if %w[meadow_path_v01 meadow_path_v01_cold].include?(phase)
      require_relative "alola_primary_v01_meadow_path_native"
      return AlolaPrimaryV01MeadowPathProbe.run(phase,nonce,saves,profile)
    end
    if %w[route3_seam_v01 route3_seam_v01_cold].include?(phase)
      require_relative "alola_primary_v01_route3_seam_native"
      return AlolaPrimaryV01Route3SeamProbe.run(phase,nonce,saves,profile)
    end
    if %w[kukui_z_demo_v01 kukui_z_demo_v01_cold].include?(phase)
      require_relative "alola_primary_v01_kukui_z_demo_native"
      return AlolaPrimaryV01KukuiZProbe.run(phase,nonce,saves,profile)
    end
    if %w[verdant_ilima_exit_v01 verdant_ilima_exit_v01_cold].include?(phase)
      require_relative "alola_primary_v01_verdant_exit_native"
      return AlolaPrimaryV01VerdantExitProbe.run(phase,nonce,saves,profile)
    end
    if %w[verdant_capture_v01 verdant_capture_v01_cold].include?(phase)
      require_relative "alola_primary_v01_verdant_capture_native"
      return AlolaPrimaryV01VerdantCaptureProbe.run(phase,nonce,saves,profile)
    end
    if phase=="verdant_wild_v01"
      require_relative "alola_primary_v01_verdant_wild_native"
      return AlolaPrimaryV01VerdantWildProbe.run(phase,nonce,saves,profile)
    end
    if %w[verdant_post_recon_v01 verdant_post_recon_v01_cold].include?(phase)
      require_relative "alola_primary_v01_verdant_post_recon_native"
      return AlolaPrimaryV01VerdantPostReconProbe.run(phase,nonce,saves,profile)
    end
    if %w[verdant_reward_v01 verdant_reward_v01_cold].include?(phase)
      require_relative "alola_primary_v01_verdant_reward_native"
      return AlolaPrimaryV01VerdantRewardProbe.run(phase,nonce,saves,profile)
    end
    if %w[verdant_totem_v01 verdant_totem_v01_cold].include?(phase)
      require_relative "alola_primary_v01_verdant_totem_native"
      return AlolaPrimaryV01VerdantTotemProbe.run(phase,nonce,saves,profile)
    end
    if %w[verdant_chamber_v01 verdant_chamber_v01_cold].include?(phase)
      require_relative "alola_primary_v01_verdant_chamber_native"
      return AlolaPrimaryV01VerdantChamberProbe.run(phase,nonce,saves,profile)
    end
    if %w[verdant_final_den_v01 verdant_final_den_v01_cold].include?(phase)
      require_relative "alola_primary_v01_verdant_final_den_native"
      return AlolaPrimaryV01VerdantFinalDenProbe.run(phase,nonce,saves,profile)
    end
    if %w[verdant_skull_v01 verdant_skull_v01_cold].include?(phase)
      require_relative "alola_primary_v01_verdant_skull_native"
      return AlolaPrimaryV01VerdantSkullProbe.run(phase,nonce,saves,profile)
    end
    if %w[verdant_bridge_runtime_v01 verdant_bridge_runtime_v01_cold].include?(phase)
      require_relative "alola_primary_v01_verdant_bridge_runtime_native"
      return AlolaPrimaryV01VerdantBridgeRuntimeProbe.run(phase,nonce,saves,profile)
    end
    if %w[verdant_bridge_v01 verdant_bridge_v01_cold].include?(phase)
      require_relative "alola_primary_v01_verdant_bridge_native"
      return AlolaPrimaryV01VerdantBridgeProbe.run(phase,nonce,saves,profile)
    end
    if %w[verdant_second_den_v01 verdant_second_den_v01_cold].include?(phase)
      require_relative "alola_primary_v01_verdant_second_den_native"
      return AlolaPrimaryV01VerdantSecondDenProbe.run(phase,nonce,saves,profile)
    end
    if %w[verdant_first_den_v01 verdant_first_den_v01_cold].include?(phase)
      require_relative "alola_primary_v01_verdant_first_den_native"
      return AlolaPrimaryV01VerdantFirstDenProbe.run(phase,nonce,saves,profile)
    end
    if %w[verdant_offer_v01 verdant_offer_v01_cold].include?(phase)
      require_relative "alola_primary_v01_verdant_offer_native"
      return AlolaPrimaryV01VerdantOfferProbe.run(phase,nonce,saves,profile)
    end
    if %w[route2_center_hau_v01 route2_center_hau_v01_cold].include?(phase)
      require_relative "alola_primary_v01_route2_center_hau_native"
      return AlolaPrimaryV01Route2CenterHauProbe.run(phase,nonce,saves,profile)
    end
    if %w[verdant_gallery_v01 verdant_gallery_v01_cold].include?(phase)
      require_relative "alola_primary_v01_verdant_gallery_native"
      return AlolaPrimaryV01VerdantGalleryProbe.run(phase,nonce,saves,profile)
    end
    if %w[route2_recon_v01 route2_recon_v01_cold].include?(phase)
      require_relative "alola_primary_v01_route2_recon_native"
      return AlolaPrimaryV01Route2ReconProbe.run(phase,nonce,saves,profile)
    end
    if %w[berry_fields_items_v01 berry_fields_items_v01_cold].include?(phase)
      require_relative "alola_primary_v01_berry_fields_items_native"
      return AlolaPrimaryV01BerryFieldsItemsProbe.run(phase,nonce,saves,profile)
    end
    if %w[berry_fields_v01 berry_fields_v01_cold].include?(phase)
      require_relative "alola_primary_v01_berry_fields_native"
      return AlolaPrimaryV01BerryFieldsProbe.run(phase,nonce,saves,profile)
    end
    if %w[big_wave_skull_v01 big_wave_skull_v01_cold].include?(phase)
      require_relative "alola_primary_v01_big_wave_skull_native"
      return AlolaPrimaryV01BigWaveSkullProbe.run(phase,nonce,saves,profile)
    end
    if %w[route2_beach_v01 route2_beach_v01_cold].include?(phase)
      require_relative "alola_primary_v01_route2_beach_native"
      return AlolaPrimaryV01Route2BeachProbe.run(phase,nonce,saves,profile)
    end
    if %w[route2_ambush_v01 route2_ambush_v01_cold].include?(phase)
      require_relative "alola_primary_v01_route2_ambush_native"
      return AlolaPrimaryV01Route2AmbushProbe.run(phase,nonce,saves,profile)
    end
    if phase=="route2_field_v01"
      require_relative "alola_primary_v01_route2_field_native"
      return AlolaPrimaryV01Route2FieldProbe.prove(nonce,saves,profile)
    end
    if phase=="route2_land_v01"
      require_relative "alola_primary_v01_route2_land_native"
      return AlolaPrimaryV01Route2LandProbe.run(phase,nonce,saves,profile)
    end
    if %w[route2_seam_v01 route2_seam_v01_cold].include?(phase)
      require_relative "alola_primary_v01_route2_seam_native"
      return AlolaPrimaryV01Route02SeamProbe.run(phase,nonce,saves,profile)
    end
    if %w[hauoli_north_v01 hauoli_north_v01_cold].include?(phase)
      require_relative "alola_primary_v01_hauoli_north_native"
      return AlolaPrimaryV01HauoliNorthProbe.run(phase,nonce,saves,profile)
    end
    if %w[hauoli_battles_v01 hauoli_battles_v01_cold].include?(phase)
      require_relative "alola_primary_v01_hauoli_battles_native"
      return AlolaPrimaryV01HauoliBattlesProbe.run(phase,nonce,saves,profile)
    end
    if %w[hauoli_commercial_v01 hauoli_commercial_v01_cold].include?(phase)
      require_relative "alola_primary_v01_hauoli_commercial_native"
      return AlolaPrimaryV01HauoliCommercialProbe.run(phase,nonce,saves,profile)
    end
    if %w[hauoli_bureau_v01 hauoli_bureau_v01_cold].include?(phase)
      require_relative "alola_primary_v01_hauoli_bureau_native"
      return AlolaPrimaryV01HauoliBureauProbe.run(phase,nonce,saves,profile)
    end
    if %w[hauoli_entry_v01 hauoli_entry_v01_cold].include?(phase)
      require_relative "alola_primary_v01_hauoli_entry_native"
      return AlolaPrimaryV01HauoliEntryProbe.run(phase,nonce,saves,profile)
    end
    if %w[school_exit_v01 school_exit_v01_cold].include?(phase)
      require_relative "alola_primary_v01_school_exit_native"
      return AlolaPrimaryV01SchoolExitProbe.run(phase,nonce,saves,profile)
    end
    if %w[school_story_v01 school_story_v01_cold].include?(phase)
      require_relative "alola_primary_v01_school_story_native"
      return AlolaPrimaryV01SchoolStoryProbe.run(phase,nonce,saves,profile)
    end
    if %w[school_entry_v01 school_entry_v01_cold].include?(phase)
      require_relative "alola_primary_v01_school_entry_native"
      return AlolaPrimaryV01SchoolEntryProbe.run(phase,nonce,saves,profile)
    end
    if %w[schoolyard_v01 schoolyard_v01_cold].include?(phase)
      require_relative "alola_primary_v01_schoolyard_native"
      return AlolaPrimaryV01SchoolyardProbe.run(phase,nonce,saves,profile)
    end
    if %w[outskirts_center_v01 outskirts_center_v01_cold].include?(phase)
      require_relative "alola_primary_v01_outskirts_center_native"
      return AlolaPrimaryV01OutskirtsCenterProbe.run(phase,nonce,saves,profile)
    end
    if %w[outskirts_v01 outskirts_v01_cold].include?(phase)
      require_relative "alola_primary_v01_outskirts_native"
      return AlolaPrimaryV01OutskirtsProbe.run(phase,nonce,saves,profile)
    end
    if %w[eclipse_v01 eclipse_v01_cold].include?(phase)
      require_relative "alola_primary_v01_eclipse_native"
      return AlolaPrimaryV01EclipseProbe.run(phase,nonce,saves,profile)
    end
    if %w[lab_v01 lab_v01_cold].include?(phase)
      require_relative "alola_primary_v01_lab_native"
      return AlolaPrimaryV01LabProbe.run(phase,nonce,saves,profile)
    end
    if %w[kukui_v01 kukui_v01_cold].include?(phase)
      require_relative "alola_primary_v01_kukui_native"
      return AlolaPrimaryV01KukuiProbe.run(phase,nonce,saves,profile)
    end
    if %w[festival_v01 festival_v01_cold].include?(phase)
      require_relative "alola_primary_v01_festival_native"
      return AlolaPrimaryV01FestivalProbe.run(phase,nonce,saves,profile)
    end
    if %w[hala_v01 hala_v01_cold].include?(phase)
      require_relative "alola_primary_v01_hala_native"
      return AlolaPrimaryV01HalaProbe.run(phase,nonce,saves,profile)
    end
    if %w[rescue_v01 rescue_v01_cold].include?(phase)
      require_relative "alola_primary_v01_lillie_native"
      require_relative "alola_route01_primary_nebby_reward"
      return AlolaPrimaryV01LillieProbe.reopen(nonce,saves,profile) if phase=="rescue_v01_cold"
      return AlolaPrimaryV01LillieProbe.run(nonce,saves,profile,rescue_card:true)
    end
    if phase == "lillie_v01"
      require_relative "alola_primary_v01_lillie_native"
      return AlolaPrimaryV01LillieProbe.run(nonce,saves,profile)
    end
    if %w[hau_v01 hau_v01_cold].include?(phase)
      require_relative "alola_primary_v01_hau_native"
      return AlolaPrimaryV01HauProbe.run(phase,nonce,saves,profile)
    end
    if phase == "transit"
      require_relative "alola_primary_v01_iki_mahalo_native"
      return AlolaPrimaryV01IkiProbe.run(nonce,profile)
    end
    if phase == "field_capture"
      require_relative "alola_primary_v01_field_native"
      return AlolaPrimaryFieldWitness.prove(nonce,saves,profile)
    end
    return run_zones(nonce, saves) if phase == "zones"
    return run_pickups(phase, nonce, saves, profile) if %w[pickup_grant pickup_reopen].include?(phase)
    need(Dir.empty?(saves), "opening test must not have a save")
    Game.start_new
    need($game_map.map_id == 278 && !GameData::Species.try_get(:BULBASAUR).nil?, "Kanto baseline missing")
    if phase == "baseline"
      need([6010,6027].none? { |id| File.exist?("Data/Map#{id}.rxdata") }, "unexpected Alola maps")
      File.binwrite("Data/alola-home6027-baseline.txt",[nonce,BASE,278].join(","))
      return
    end
    need(phase == "seam" && [6000,6012,6028,6030].none? { |id| File.exist?("Data/Map#{id}.rxdata") },
         "unexpected neighbor activation")
    check_door(6027,22,16,[11,14],[0,6010,42,37,2,0],[1,101,102,103,104])
    check_door(6010,68,65,[42,36],[0,6027,11,13,8,0],[1,2,3,101,102])
    house=load_data("Data/Map6027.rxdata")
    road=load_data("Data/Map6010.rxdata")
    need(house.events[101].pages[0].graphic.character_name=="AlolaV01MomKanto" &&
         house.events[102].pages[0].graphic.character_name=="AlolaV01MeowthKanto",
         "invalid compiled house sprites")
    [101,102].each do |id|
      ev=road.events.fetch(id)
      need(ev.pages[0].list.map(&:code)==[111,123,412,0] &&
           ev.pages[1].condition.self_switch_valid &&
           ev.pages[0].graphic.character_name=="AlolaV01ItemBallKanto",
           "invalid compiled native pickup")
    end
    steps=File.readlines("Data/alola-primary-v01-home-walk.txt",chomp:true).map { |line| line.split.map { |n| Integer(n) } }
    need(steps.length.between?(10,100), "invalid spawn path witness")
    $map_factory.setup(HOME_STAND[0])
    $game_player.moveto(17,4)
    old = $scene
    $scene = Scene_Map.new
    $game_system.encounter_disabled = true
    begin
      $scene.send(:createSpritesets)
      Graphics.transition(0)
      AlolaIkiSeamSaveBoundary.install!
      AlolaIkiSeamSaveBoundary.with(AlolaIkiSeamSaveBoundary::Fence.new(saves)) do
        steps.each do |direction,x,y|
          step(direction,[6027,x,y])
        end
        need(position==HOME_STAND, "initial spawn path does not reach the door")
        step(2,ROUTE_STAND)
        need($game_player.direction == 2 && $game_map.events.keys.sort == [1,2,3,101,102], "wrong arrival or rebound")
        step(2,[6010,42,38])
        step(8,ROUTE_STAND)
        step(8,HOME_STAND)
        need($game_player.direction == 8 && $game_map.events.keys.sort == [1,101,102,103,104] &&
             Dir.empty?(saves), "wrong home return or save modified")
      end
      File.binwrite("Data/alola-home6027-seam.txt",[nonce,CASE,6027,6010,2,steps.length].join(","))
      puts CASE
    ensure
      $scene.send(:disposeSpritesets) if $scene.respond_to?(:disposeSpritesets,true)
      $scene = old
    end
  end
end
