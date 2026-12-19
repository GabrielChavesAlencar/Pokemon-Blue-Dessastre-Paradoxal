# frozen_string_literal: true
require_relative "blue_actor_bindings"
require_relative "blue_npc_pages"
require_relative "blue_battles"
require_relative "runtime_story"
require_relative "blue_opening_links"
require_relative "blue_opening_door_events"
require_relative "blue_opening_loop"
require_relative "blue_opening_start"
require_relative "blue_practice_throw"
require_relative "blue_entry_trial"
require_relative "blue_entry_trial_reuse"
require_relative "blue_crafting_lesson"
require_relative "blue_research_lesson"
require_relative "blue_mai_request"
require_relative "blue_kleavor_quest"
require_relative "blue_arezu_quest"
require_relative "blue_coast_quest"
require_relative "blue_highlands_quest"
require_relative "blue_icelands_quest"
require_relative "blue_disaster_quest"
require_relative "blue_lake_journey"
require_relative "blue_coronet_climax"
require_relative "blue_counterpart_quest"
require_relative "blue_postgame_routes"
require_relative "blue_finale"
require_relative "blue_terrain_roles"
require_relative "blue_services"
require_relative "research_ledger"
require_relative "blue_story_inventory"
require_relative "blue_story_captures"
require_relative "blue_expeditions"
require_relative "blue_rides"
require_relative "noble_arena"
require_relative "volo_sequence"
require_relative "blue_origin_climax"
require_relative "blue_lake_trials"
require_relative "blue_regigigas_gate"
require_relative "runtime_audio"
require_relative "audio_intake"

module Hisui
  # No auto-boot. The authoring branch has no eligible manifest or host.
  # All modules share exactly one Progress (including after HS01 adoption).
  class BlueCampaignSession
    STATE_SCHEMA = "hisui-qa-campaign-session-v1".freeze
    ACTOR_SOURCES = %i[services inventory expeditions captures nobles climax volo lakes regigigas].freeze
    attr_reader :port, :inventory, :rides, :expeditions

    def initialize(folder:, manifest:, host:, admission:, progress: nil, state: nil, dice: Random.new)
      @host, @admission = host, admission
      @manifest = manifest
      raise ArgumentError, "independent QA approval required" unless admitted?
      root = record("installed_root", String)
      music = JsonInput.read(folder, "music.json")
      intake = AudioIntake.resolve(reference: music, records: record("audio_receipts", Hash),
                                  game_root: root, authorization: callback(:audio_authorized))
      @catalog = Catalog.new(folder, tracks: intake.fetch(:tracks))
      @battle_cues = {wild: "encounter_wild", trainer: "encounter_trainer",
                      alpha: "encounter_alpha", noble: "encounter_noble"}.select do |_, context|
        track = music.fetch("contexts").fetch(context).fetch("battle")
        intake.fetch(:tracks).key?(track)
      end.freeze
      @legendary_cues = music.fetch("contexts").fetch("encounter_legendary").fetch("battle_by_event")
        .select { |_, track| intake.fetch(:tracks).key?(track) }.freeze
      options = record("module_options", Hash)
      if options.key?(:opening)
        raise ArgumentError, "opening uses one scoped state record" if state || progress
        @opening_state = BlueOpeningState.new(catalog: @catalog,
          scope: -> { admitted? && callback(:opening_state_scope).call == true })
        status, @opening, progress, opening_research = @opening_state.load_session
        raise ArgumentError, "invalid opening state" unless %i[new restored].include?(status)
      end
      @port = WorldPort.new(@catalog, registry: record("registry", Hash),
                           resolve_species: ->(token) { @battle.species_for(token) },
                           dice: dice, restored_progress: progress)
      registry = record("registry", Hash)
      unless !registry.empty? && registry.keys.all? { |id| installed?(id) }
        raise ArgumentError, "Hisui native map list incomplete"
      end

      reward_manifest = @catalog.load_file("story_reward_routes.json")
      unless reward_manifest.is_a?(Hash) && reward_manifest["schema"] == "hisui-reward-routes-v1" &&
             reward_manifest["routes"].is_a?(Hash) && !reward_manifest["routes"].empty?
        raise ArgumentError, "invalid Hisui reward route manifest"
      end
      @inventory = BlueStoryInventory.new(port: @port, catalog: @catalog,
        routes: reward_manifest.fetch("routes"), **options_for(options, :inventory))
      @ledger = ResearchLedger.new(**options_for(options, :research))
      if opening_research && !@ledger.restore(opening_research)
        raise ArgumentError, "invalid opening research state"
      end
      if state
        raise ArgumentError, "ambiguous restored progress" if progress
        raise ArgumentError, "invalid QA state" unless restore_state(state)
      end

      actors = BlueActorBindings.new(demands: @catalog.load_file("native_actor_demands.json"),
        fights: @catalog.battles.to_h { |row| [row.fetch("key"), row] },
        installed_root: root, baseline_sha256: record("baseline_sha256", String),
        **options_for(options, :actors))
      battle_options = options_for(options, :battle).merge(with_battle_audio: method(:with_verified_battle_audio))
      @battle = BlueBattles.new(port: @port, exact_trainer: actors.method(:trainer),
        binding_for_trainer_type: ->(_) { nil }, **battle_options)
      npc_options = options_for(options, :npc).merge(live_event: method(:live_event?))
      @npc = BlueNPCPages.new(port: @port, actors: actors,
        run_action: ->(row, state) { dispatch_action(row, state) }, **npc_options)
      capture_options = options_for(options, :captures)
      native_capture = capture_options.fetch(:launch_capture)
      capture_options = capture_options.merge(launch_capture: lambda do |args, species, level, mode_hint, mode, before|
        if mode == :alpha
          with_verified_battle_audio(:alpha) { native_capture.call(args, species, level, mode_hint, mode, before) }
        else
          event = legendary_capture_cue(args, mode)
          if event
            with_verified_battle_audio(:legendary, legendary: event) do
              native_capture.call(args, species, level, mode_hint, mode, before)
            end
          else
            native_capture.call(args, species, level, mode_hint, mode, before)
          end
        end
      end)
      @captures = BlueStoryCaptures.new(port: @port, battles: @battle, **capture_options)

      if @manifest.key?("regional_gate_bindings")
        native_gate_transfer = callback(:regional_gate_transfer)
        @regional_gates = GateRuntime.new(port: @port, gates: record("regional_gate_bindings", Hash),
          verified_map: ->(id, digest) { @active && admitted? && installed?(id) && @port.bind(id)["map_sha256"] == digest },
          passable: callback(:regional_gate_passable), transfer: lambda do |id, x, y, direction|
            source = @port.bind(callback(:current_map).call)
            destination = @port.bind(id)
            next false unless source && destination
            # Regional gates must not offer a second route around the same
            # Jubilife exile rule that the expedition return already respects.
            entering_village = source["map_region"] != "jubilife" && destination["map_region"] == "jubilife"
            next false if entering_village && !village_return_allowed?
            native_gate_transfer.call(id, x, y, direction)
          end)
        @regional_gate_position = callback(:regional_gate_position)
      end

      @expeditions = BlueExpeditions.new(port: @port, village_return_allowed: method(:village_return_allowed?),
        **options_for(options, :expeditions))
      ride_options = options_for(options, :rides).merge(installed: ->(id) { @active && admitted? && installed?(id) })
      @rides = BlueRides.new(port: @port,
        flute_owned: -> { @inventory.has_all_story_items?(["celestica_flute"]) }, **ride_options)
      @services = BlueServices.new(port: @port, catalog: @catalog, ledger: @ledger,
                                  **options_for(options, :services))
      noble_options = options_for(options, :nobles)
      native_noble_duel = noble_options.fetch(:run_duel)
      noble_options = noble_options.merge(run_duel: lambda do |token, entry|
        with_verified_battle_audio(:noble) { native_noble_duel.call(token, entry) }
      end)
      @nobles = NobleArena.new(port: @port, **noble_options)
      @climax = BlueOriginClimax.new(port: @port, captures: @captures, **options_for(options, :climax))
      volo_options = options_for(options, :volo)
      native_volo_round = volo_options.fetch(:round)
      volo_options = volo_options.merge(round: lambda do |token, key, party|
        event = key == "VOLO" ? "VOLO" : "GIRATINA"
        with_verified_battle_audio(:legendary, legendary: event) { native_volo_round.call(token, key, party) }
      end)
      @volo = VoloSequence.new(port: @port, catalog: @catalog, plates: @inventory.method(:owned_plate_keys),
                               **volo_options)
      @lakes = BlueLakeTrials.new(port: @port, inventory: @inventory, **options_for(options, :lakes))
      @regigigas = BlueRegigigasGate.new(port: @port, inventory: @inventory, **options_for(options, :regigigas))

      handlers = record("fallback_story_handlers", Hash)
      ACTOR_SOURCES.each do |owner|
        handlers = instance_variable_get("@#{owner}").story_handlers(handlers)
      end
      @first_volo = BlueFirstVolo.new(port: @port, battle: @battle,
        witness: ->(map_id, event_id, _) { live_event?(map_id, event_id) })
      handlers = @first_volo.story_handlers(handlers)
      if @opening
        raise ArgumentError, "opening requires both reciprocal doors" unless options.key?(:opening_links)
        phase = @opening.snapshot.fetch(:phase)
        phase_order = BlueOpeningLinks::PHASES
        phase_index = phase_order.index(phase)
        # A resumed checkpoint can omit adapters it has already passed, but a
        # fresh launch or unfinished catch tutorial must have its native path.
        raise ArgumentError, "invalid opening phase" unless phase_index
        if phase == :unstarted && !options.key?(:opening_start)
          raise ArgumentError, "fresh opening requires native New Game arrival"
        end
        if phase_index < phase_order.index(:practice_complete) && !options.key?(:practice_throw)
          raise ArgumentError, "unfinished opening requires native practice throws"
        end
        @opening_loop = BlueOpeningLoop.new(opening: @opening, port: @port,
          base_digest: record("baseline_sha256", String), installed: method(:installed?),
          current_map: callback(:current_map), live_event: method(:live_event?),
          permit: -> { @active && admitted? && callback(:opening_state_scope).call == true },
          persist: method(:persist_opening_event),
          after_opening: ->(id, event, row) { @entry_trial_reuse&.call(id, event, row) },
          **options_for(options, :opening))
      end
      if @opening_loop && options.key?(:practice_throw)
        @practice_throw = BluePracticeThrow.new(target: @opening_loop.method(:practice_target),
          deliver: @opening_loop.method(:practice_verdict), **options_for(options, :practice_throw))
      end
      if @opening_loop && options.key?(:opening_start)
        @opening_start = BlueOpeningStart.new(port: @port,
          base_digest: record("baseline_sha256", String), installed: method(:installed?),
          phase: @opening_loop.method(:phase), deliver: @opening_loop.method(:start_arrival),
          **options_for(options, :opening_start))
      end
      if options.key?(:opening_links)
        link_options = options_for(options, :opening_links)
        attest_opening_pair = link_options.fetch(:attest_pair)
        opening_pose = link_options.fetch(:player_pose)
        link_options = link_options.merge(
          attest_pair: lambda do |key, pair|
            attest_opening_pair.call(key, pair) == true &&
              pair.values_at("exterior", "interior").all? { |row| installed?(row.fetch("map_id")) }
          end,
          player_pose: lambda do
            pose = opening_pose.call
            pose if pose.is_a?(Array) && pose.first == callback(:current_map).call
          end
        )
        if @opening_loop
          link_options = link_options.merge(opening_phase: @opening_loop.method(:phase),
            register_quarters_arrival: @opening_loop.method(:quarters_arrival))
        end
        @opening_links = BlueOpeningLinks.new(port: @port,
          base_digest: record("baseline_sha256", String), **link_options)
      end
      if options.key?(:entry_trial)
        @entry_trial = BlueEntryTrial.new(port: @port,
          witness: ->(args) { live_event?(args[:map_id], args[:event_id]) },
          **options_for(options, :entry_trial))
        handlers = @entry_trial.story_handlers(handlers)
      end
      if options.key?(:crafting_lesson)
        @crafting_lesson = BlueCraftingLesson.new(port: @port,
          witness: ->(args) { live_event?(args[:map_id], args[:event_id]) },
          **options_for(options, :crafting_lesson))
        handlers = @crafting_lesson.story_handlers(handlers)
      end
      if options.key?(:research_lesson)
        @research_lesson = BlueResearchLesson.new(port: @port, ledger: @ledger, services: @services,
          event_live: method(:live_event?), **options_for(options, :research_lesson))
        handlers = @research_lesson.story_handlers(handlers)
      end
      if options.key?(:mai_request)
        @mai_request = BlueMaiRequest.new(port: @port, battles: @battle,
          live: method(:live_event?), **options_for(options, :mai_request))
        handlers = @mai_request.story_handlers(handlers)
      end
      if options.key?(:kleavor_quest)
        @kleavor_quest = BlueKleavorQuest.new(port: @port, battles: @battle,
          live: method(:live_event?), **options_for(options, :kleavor_quest))
        handlers = @kleavor_quest.story_handlers(handlers)
      end
      if options.key?(:arezu_quest)
        @arezu_quest = BlueArezuQuest.new(port: @port, battles: @battle, inventory: @inventory,
          live: method(:live_event?), **options_for(options, :arezu_quest))
        handlers = @arezu_quest.story_handlers(handlers)
      end
      if options.key?(:coast_quest)
        @coast_quest = BlueCoastQuest.new(port: @port, battles: @battle,
          live: method(:live_event?), **options_for(options, :coast_quest))
        handlers = @coast_quest.story_handlers(handlers)
      end
      if options.key?(:highlands_quest)
        @highlands_quest = BlueHighlandsQuest.new(port: @port, battles: @battle,
          live: method(:live_event?), **options_for(options, :highlands_quest))
        handlers = @highlands_quest.story_handlers(handlers)
      end
      if options.key?(:icelands_quest)
        @icelands_quest = BlueIcelandsQuest.new(port: @port, battles: @battle, inventory: @inventory,
          live: method(:live_event?), **options_for(options, :icelands_quest))
        handlers = @icelands_quest.story_handlers(handlers)
      end
      if options.key?(:disaster_quest)
        @disaster_quest = BlueDisasterQuest.new(port: @port, inventory: @inventory,
          live: method(:live_event?), **options_for(options, :disaster_quest))
        handlers = @disaster_quest.story_handlers(handlers)
      end
      if options.key?(:lake_journey)
        @lake_journey = BlueLakeJourney.new(port: @port, inventory: @inventory,
          live: method(:live_event?), **options_for(options, :lake_journey))
        handlers = @lake_journey.story_handlers(handlers)
      end
      if options.key?(:coronet_climax)
        @coronet_climax = BlueCoronetClimax.new(port: @port, battles: @battle, inventory: @inventory,
          live: method(:live_event?), **options_for(options, :coronet_climax))
        handlers = @coronet_climax.story_handlers(handlers)
      end
      if options.key?(:counterpart_quest)
        @counterpart_quest = BlueCounterpartQuest.new(port: @port, battles: @battle, climax: @climax,
          live: method(:live_event?), **options_for(options, :counterpart_quest))
        handlers = @counterpart_quest.story_handlers(handlers)
      end
      if options.key?(:postgame_routes)
        @postgame_routes = BluePostgameRoutes.new(port: @port, battles: @battle, captures: @captures,
          inventory: @inventory, live: method(:live_event?), **options_for(options, :postgame_routes))
        handlers = @postgame_routes.story_handlers(handlers)
      end
      if options.key?(:finale)
        origin = if options.key?(:origin_runtime)
                   origin_options = options_for(options, :origin_runtime)
                   challenge = origin_options.fetch(:play_challenge)
                   origin_options = origin_options.merge(play_challenge: lambda do |fight, token|
                     with_verified_battle_audio(:legendary, legendary: "ARCEUS") { challenge.call(fight, token) }
                   end)
                   OriginRuntime.new(port: @port, map_installed: method(:installed?), **origin_options)
                 end
        @finale = BlueFinale.new(port: @port, inventory: @inventory, origin: origin,
          live: method(:live_event?), **options_for(options, :finale))
        handlers = @finale.story_handlers(handlers)
      end
      if @research_lesson
        # Later Cyllene scenes can confirm the narrative beat without
        # persisting the Survey Corps star. Award only after the quest's own
        # scene has confirmed, with one receipt per mission for safe retries.
        rank_options = options_for(options, :research_lesson)
        rank_handler = handlers.fetch("rank")
        award_rank = rank_options.fetch(:award_rank)
        verify_rank = rank_options.fetch(:verify_rank)
        handlers = handlers.merge("rank" => lambda do |args|
          followup_rank(args, rank_handler, award_rank, verify_rank)
        end).freeze
      end
      @script = StoryRuntime.new(port: @port, catalog: @catalog,
        bindings: record("story_bindings", Hash), handlers: handlers, ready: method(:story_preflight),
        after_commit: ->(args, result) { @inventory.after_commit(args, result); save_in_memory })
      if @entry_trial && @opening_loop
        @entry_trial_reuse = BlueEntryTrialReuse.new(port: @port, story_bindings: record("story_bindings", Hash),
          base_digest: record("baseline_sha256", String), live: method(:live_event?), dispatch: method(:story_event))
      end
      terrain = BlueTerrainRoles.new(port: @port, **options_for(options, :terrain))
      grid_loader = NativeZoneBindings.new(port: @port, base_digest: record("baseline_sha256", String),
                                           catalog: @catalog)
      grids = grid_loader.load(record("zone_receipts", Array), read_blob: callback(:read_grid),
                              identity: callback(:map_identity))
      step = StepRuntime.new(port: @port, grids: grids, launch_wild: @battle.method(:launch_wild))
      step_options = options_for(options, :steps)
      enabled_on_tile = step_options.fetch(:enable_step)
      # Zone receipts are checked at construction; recheck the current map
      # before rolling so a replacement map cannot reuse the cached grid.
      step_options = step_options.merge(enable_step: lambda do |id, x, y|
        @active && installed?(id) && enabled_on_tile.call(id, x, y) == true
      end)
      @steps = BluePlayerSteps.new(port: @port, runtime: step, terrain_role: terrain.method(:call),
                                    **step_options)
      @audio = AudioRuntime.new(port: @port, catalog: @catalog, **options_for(options, :audio))
      @clock = callback(:period)
      @active = false
    end

    # Host must explicitly wrap a verified disposable game loop. Even after
    # detaching the stock prepend is harmless because it has no QA host.
    def with_qa_loop
      raise ArgumentError, "QA loop is not authorized" if @active || !admitted?
      if @opening_loop && !@opening_links.ready?
        raise ArgumentError, "unproven opening doors"
      end
      @active = true
      begin
        BluePlayerStepHook.install(@steps, permit: ->(hook) { admitted? && callback(:hook_permitted).call(hook) == true })
        HisuiBlueNPC.with_qa_dispatcher(method(:npc_event)) do
          if @opening_loop
            @opening_loop.with_input do
              BlueOpeningDoorEvents.with_dispatch(method(:opening_native_door)) { yield self }
            end
          else
            yield self
          end
        end
      ensure
        @practice_throw&.clear_pending
        @opening_start&.clear_pending
        @opening_links&.clear_pending
        @expeditions.clear_transfer_evidence
        BluePlayerStepHook.detach(@steps)
        @active = false
        # Release only this session's cue, even if the host quit the QA loop
        # on the same map and never emitted a map-change notification.
        @audio.enter(map_id: nil, time: nil)
      end
    end

    # Only the explicitly configured QA host calls this after entering a
    # reviewed regional gate event. Opening doors keep their separate adapter.
    def regional_gate(map_id:, event_id:)
      return :pass_to_base unless @regional_gates && @active && admitted? && @port.bind(map_id)
      return :hisui_blocked unless live_event?(map_id, event_id)
      pose = @regional_gate_position.call
      return :hisui_blocked unless pose.is_a?(Array) && pose.length == 3 && pose.first == map_id
      x, y = pose[1, 2]
      @regional_gates.cross(map_id: map_id, event_id: event_id, x: x, y: y) do
        live_event?(map_id, event_id) && @regional_gate_position.call == [map_id, x, y]
      end
    end

    def full_position_changed(map_id)
      return :pass_to_base unless @active && admitted?
      @audio.enter(map_id: map_id, time: @clock.call, installed: installed?(map_id))
    end

    # A real transfer completion arms the existing Fieldlands Camp story event.
    # A declared map or an ordinary map-change notification cannot arm it.
    def expedition_arrival(ticket:, actual:)
      return nil unless @active && admitted?
      verified = actual.is_a?(Array) && actual.length == 4 &&
                 actual[0] == callback(:current_map).call && installed?(actual[0])
      @expeditions.arrived(ticket: ticket, actual: verified ? actual : nil)
    end

    def expedition_cancelled(ticket:)
      return :blocked unless @active && admitted?
      @expeditions.transfer_cancelled(ticket: ticket)
    end

    def research_observation(map_id:, receipt:)
      return :unverified unless @research_lesson && @active && admitted? && installed?(map_id) &&
                                callback(:current_map).call == map_id
      result = @research_lesson.observe(map_id: map_id, receipt: receipt)
      save_in_memory if result == :recorded
      result
    end

    def research_report_event(map_id:, event_id:)
      return :blocked unless @research_lesson && live_event?(map_id, event_id)
      evidence = @research_lesson.report_again(map_id: map_id, event_id: event_id)
      save_in_memory if evidence
      evidence || :blocked
    end

    def lake_entry_allowed?(mission:, map_id:, event_id:)
      @lake_journey && live_event?(map_id, event_id) &&
        @lake_journey.enter?(mission: mission, map_id: map_id, event_id: event_id) == true
    end

    def retry_lake_reward(source:, map_id:, event_id:)
      return :blocked unless @lake_journey && live_event?(map_id, event_id)
      report = @lake_journey.claim(source: source, map_id: map_id, event_id: event_id)
      save_in_memory if report && report.values.include?(:applied)
      report || :blocked
    end

    def story_event(map_id:, event_id:)
      return :blocked unless live_event?(map_id, event_id)
      if repeat_research_report?(map_id, event_id)
        return research_report_event(map_id: map_id, event_id: event_id)
      end
      result = @script.interact(map_id: map_id, event_id: event_id)
      if %i[hisui_completed hisui_not_ready].include?(result) && retry_source_rewards(map_id, event_id)
        return :hisui_reward_claimed
      end
      result
    end

    def opening_new_game(launch:)
      return :blocked unless @opening_start && @active && admitted?
      @opening_start.request(launch: launch)
    end

    def opening_new_game_arrival(ticket:)
      return :blocked unless @opening_start && @active && admitted?
      @opening_start.arrived(ticket: ticket)
    end

    def opening_new_game_cancelled(ticket:)
      return :blocked unless @opening_start && @active && admitted?
      @opening_start.cancelled(ticket: ticket)
    end

    def opening_practice_throw(map_id:, event_id:, input:)
      return :blocked unless @practice_throw && @active && admitted?
      @practice_throw.request(map_id: map_id, event_id: event_id, input: input)
    end

    def opening_practice_verdict(ticket:, evidence:)
      return :blocked unless @practice_throw && @active && admitted?
      @practice_throw.resolved(ticket: ticket, evidence: evidence)
    end

    def opening_practice_cancelled(ticket:)
      return :blocked unless @practice_throw && @active && admitted?
      @practice_throw.cancelled(ticket: ticket)
    end

    def opening_native_door(map_id, event_id)
      return :blocked unless @opening_links && live_event?(map_id, event_id)
      key = @opening_links.door_key(map_id, event_id)
      return :unbound unless key
      opening_door(key: key, map_id: map_id, event_id: event_id)
    end

    def opening_door(key:, map_id:, event_id:)
      return :blocked unless @opening_links && live_event?(map_id, event_id)
      @opening_links.cross(key: key, map_id: map_id, event_id: event_id)
    end

    def opening_door_arrival(ticket:)
      return :blocked unless @opening_links && @active && admitted?
      # Let the matching request finish even if its arrival map was replaced.
      # The pair and live pose are rechecked before any opening receipt advances.
      @opening_links.arrived(ticket: ticket)
    end

    def opening_door_cancelled(ticket:)
      return :blocked unless @opening_links && @active && admitted?
      @opening_links.cancelled(ticket: ticket)
    end

    def save_in_memory
      return :out_of_scope unless @active && admitted? && installed?(callback(:current_map).call)
      if @opening_state
        return @opening_state.persist(opening: @opening, progress: @port.progress, research: @ledger.snapshot)
      end
      callback(:write_scoped_state).call(
        {"schema" => STATE_SCHEMA, "campaign" => @port.progress.regional_snapshot,
         "research" => @ledger.snapshot}
      )
    end

    private

    def followup_rank(args, handler, award, verify)
      rank_routes = {
        [8, "rank-two"] => 2, [10, "rank-three"] => 3,
        [11, "rank-four"] => 4, [12, "rank-five"] => 5
      }.freeze
      rank = rank_routes[args.values_at(:mission, :key)]
      return handler.call(args) unless rank
      return nil unless args[:place] == "galaxy-hall-1f" && args[:actor] == "Cyllene" &&
                        live_event?(args[:map_id], args[:event_id])
      evidence = handler.call(args)
      return nil unless evidence.is_a?(Hash) && evidence["rank"] == rank &&
                        evidence["research_points"] == @ledger.submitted_points &&
                        live_event?(args[:map_id], args[:event_id])
      stamp = "hisui:mission:#{args[:mission]}:#{args[:key]}"
      receipt = award.call(args, stamp, rank)
      return nil unless receipt.is_a?(Hash) && receipt["stamp"] == stamp && receipt["rank"] == rank &&
                        %w[applied already_applied].include?(receipt["status"]) &&
                        receipt["proof"].to_s.match?(/\A[0-9a-f]{64}\z/) &&
                        verify.call(args, receipt) == true && live_event?(args[:map_id], args[:event_id])
      evidence
    end

    def legendary_capture_cue(args, mode)
      mission, key = args.values_at(:mission, :battle_key)
      return "DIALGA_PALKIA" if mission == 17 && key == "first_legend" && mode == :capture
      return "DIALGA_PALKIA_ORIGIN" if mission == 18 && key == "counterpart_origin" && mode == :origin
      return "LAKE_GUARDIANS" if mission == 21 && %w[mesprit azelf uxie].include?(key) && mode == :capture
      nil
    end

    def with_verified_battle_audio(kind, legendary: nil, &battle)
      map_id = callback(:current_map).call
      return kind == :wild ? false : :blocked unless @active && installed?(map_id)
      context = if kind == :legendary
                  "encounter_legendary" if @legendary_cues.key?(legendary)
                else
                  @battle_cues[kind]
                end
      return battle.call unless context
      @audio.with_battle(map_id: map_id, clock: @clock, battle_context: context, legendary: legendary, &battle)
    end

    # The opening uses its own input path, so choosing a starter never runs
    # StoryRuntime's after_commit. Pay its canonical item reward here, once
    # the starter handoff is saved and only while inside the scoped tutorial.
    def persist_opening_event(_stage)
      status = save_in_memory
      return status unless status == :persisted_in_memory && @opening_loop &&
                           @opening_loop.phase == :starter_chosen
      report = @inventory.flush_rewards(labels: ["poke_ball:20"].freeze)
      report.value?(:applied) ? save_in_memory : status
    end

    # A full bag can leave a confirmed reward pending. Retry the queued
    # transaction on a later live story interaction before the host checks
    # prerequisites, so needing that item cannot stall the next step forever.
    def story_preflight(args, progress)
      map_id, event_id = args.values_at(:map_id, :event_id)
      identity = story_source(map_id, event_id)
      return false unless identity && live_event?(map_id, event_id)
      result = @inventory.flush_rewards
      save_in_memory if result.value?(:applied)
      # An inventory write or readiness callback may yield. Do not launch a
      # battle, award an item or run dialogue from the event we just left.
      return false unless story_source(map_id, event_id) == identity && live_event?(map_id, event_id)
      return false unless callback(:story_ready).call(args, progress) == true
      live_event?(map_id, event_id) && story_source(map_id, event_id) == identity
    end

    def story_source(map_id, event_id)
      map = @port.bind(map_id)
      row = record("story_bindings", Hash)[[map_id, event_id]]
      return nil unless map && row.is_a?(Hash) && row["owner"] == REGION
      sha = map["map_sha256"]
      return nil unless sha.is_a?(String) && sha.match?(/\A[0-9a-f]{64}\z/) &&
                        row["proof"].to_s.match?(/\A[0-9a-f]{64}\z/) &&
                        (!row.key?("map_sha256") || row["map_sha256"] == sha) &&
                        Array(map["places"]).include?(row["place"])
      fields = %w[owner mission step place actor native_story_route proof].freeze
      (row.values_at(*fields) + [sha]).map { |value| value.is_a?(String) ? value.dup.freeze : value }.freeze
    end

    # A player may also return to the original reward NPC after clearing
    # bag space. Do not re-run the completed event or claim unrelated items.
    def retry_source_rewards(map_id, event_id)
      return false unless live_event?(map_id, event_id)
      map = @port.bind(map_id)
      row = record("story_bindings", Hash)[[map_id, event_id]]
      return false unless map && row.is_a?(Hash) && row["owner"] == REGION &&
                          row["proof"].to_s.match?(/\A[0-9a-f]{64}\z/) &&
                          row["map_sha256"] == map["map_sha256"] &&
                          Array(map["places"]).include?(row["place"])
      mission = @catalog.missions[row["mission"]]
      step = mission && mission.fetch("steps").find do |candidate|
        candidate.values_at("key", "place") == row.values_at("step", "place")
      end
      return false unless step
      labels = Array(step["grant"]).select { |label| @port.progress.fact?(label) }
      # Mission 21 awards the Draco Plate through a system step with no
      # event of its own. After all three captures, any reviewed guardian
      # event can retry the same queued reward if the bag was full.
      if row["mission"] == 21 && step["kind"] == "capture" &&
         %w[mesprit azelf uxie].include?(step["battle"]) &&
         @port.progress.completed.include?(21) &&
         %w[mesprit azelf uxie].all? { |guardian| @port.progress.fact?("caught:#{guardian}") } &&
         @port.progress.fact?("draco_plate")
        labels = labels | ["draco_plate"]
      end
      # The Giratina round has no separate interaction: the reviewed Volo
      # event owns the entire chain. If the bag was full on the first grant,
      # reclaim both pending rewards there without repeating any battle.
      if row["mission"] == 26 && @port.progress.completed.include?(26) &&
         step.values_at("key", "kind", "place", "actor", "battle") ==
           ["volo", "battle", "temple-of-sinnoh", "Volo", "volo_final"]
        finale = mission.fetch("steps").find do |candidate|
          candidate.values_at("key", "kind", "place", "actor", "battle") ==
            ["giratina", "battle-sequence", "temple-of-sinnoh", "Giratina", "giratina_altered_then_origin"]
        end
        if finale
          rewards = Array(finale["grant"]) & %w[spooky_plate azure_flute]
          labels |= rewards.select { |label| @port.progress.fact?(label) }
        end
      end
      return false if labels.empty? || !live_event?(map_id, event_id)
      report = @inventory.flush_rewards(labels: labels)
      return false unless report.value?(:applied)
      save_in_memory
      true
    end

    def village_return_allowed?
      return true unless @port.progress.fact?("jubilife_banished")
      @port.progress.fact?("jubilife_readmitted") ||
        (@port.progress.fact?("red_chain") && @inventory.has_all_story_items?(["red_chain"]))
    end

    # Reuse Laventon's existing native submission event after the first report.
    # A repeat report updates only the ledger, never advances Mission 4 or awards rank.
    def repeat_research_report?(map_id, event_id)
      return false unless @research_lesson
      progress = @port.progress
      return false unless progress.completed.include?(4) || progress.current_step(4)&.fetch("key", nil) == "rank-one"
      row = record("story_bindings", Hash)[[map_id, event_id]]
      map = @port.bind(map_id)
      row.is_a?(Hash) && map && map["map_region"] == "obsidian" &&
        row.values_at("owner", "mission", "step", "place") == [REGION, 4, "submit", "fieldlands-camp"] &&
        row["proof"].to_s.match?(/\A[0-9a-f]{64}\z/) &&
        row["map_sha256"] == map["map_sha256"] && Array(map["places"]).include?("fieldlands-camp")
    end

    def live_event?(map_id, event_id)
      @active && admitted? && installed?(map_id) && event_id.is_a?(Integer) && event_id.positive? &&
        callback(:current_map).call == map_id && callback(:current_event).call == event_id
    end

    def restore_state(state)
      state.is_a?(Hash) && state["schema"] == STATE_SCHEMA &&
        @port.progress.restore_regional_snapshot(state["campaign"]) == :restored && @ledger.restore(state["research"])
    end

    def npc_event(map_id, event_id, name)
      return :blocked unless @active && admitted? && installed?(map_id)
      @npc.interact(map_id: map_id, event_id: event_id, event_name: name,
                    bindings: record("npc_bindings", Hash))
    end

    def dispatch_action(row, state)
      map_id = callback(:current_map).call
      event_id = callback(:current_event).call
      # NPC verification may run host callbacks before handing off the action.
      # Require the same live event and installed revision at dispatch time.
      return :blocked unless live_event?(map_id, event_id) &&
                             record("npc_bindings", Hash)[[map_id, event_id]].equal?(row)
      if row["action"] == "story"
        story_event(map_id: map_id, event_id: event_id)
      elsif row["action"] == "service"
        @services.interact(map_id: map_id, event_id: event_id, actor: row["actor"], action: row["service"])
      else
        callback(:field_action).call(map_id, event_id, row, state)
      end
    end

    def installed?(id)
      row = @port.bind(id)
      return false unless row && row["map_sha256"].to_s.match?(/\A[0-9a-f]{64}\z/)
      observed = callback(:map_identity).call(id)
      observed.is_a?(Hash) && observed["indexed"] == true && observed["owner"] == REGION &&
        observed["base_digest"] == @manifest["baseline_sha256"] &&
        observed["map_sha256"] == row["map_sha256"]
    end

    def admitted?
      @manifest.is_a?(Hash) && @manifest["owner"] == REGION &&
        @manifest["base_kind"] == "disposable_qa" &&
        @manifest["user_saves_present"] == false &&
        @manifest["baseline_sha256"].to_s.match?(/\A[0-9a-f]{64}\z/) &&
        @admission.call(@manifest) == true
    end

    def record(key, klass)
      row = @manifest[key]
      raise ArgumentError, "missing reviewed QA input #{key}" unless row.is_a?(klass)
      row
    end

    def callback(key)
      fn = @host.fetch(key)
      raise ArgumentError, "missing native adapter #{key}" unless fn.respond_to?(:call)
      fn
    end

    def options_for(options, key)
      row = options.fetch(key)
      raise ArgumentError, "invalid native options for #{key}" unless row.is_a?(Hash) && row.keys.all? { |k| k.is_a?(Symbol) }
      row
    end

    module JsonInput
      def self.read(folder, filename)
        JSON.parse(File.binread(File.join(folder, filename)))
      end
    end
  end
end
