# frozen_string_literal: true
require_relative "world_port"

module Hisui
  # No cabinet, ledger, menu or recipe writes for an unverified native Hisui map.
  # The host rechecks current event placement and commits bag changes atomically.
  class BlueServices
    STOCK_ACTIONS = {
      "marie" => "pasture", "choy" => "supplies", "anvin" => "workbench",
      "ress" => "expeditions", "cyllene" => "rank", "laventon" => "report"
    }.freeze
    RANK_COSTS = [0, 500, 1800, 3500, 6000, 8500].freeze
    RECIPE = {"apricorn" => 1, "tumblestone" => 1}.freeze

    def initialize(port:, catalog:, ledger:, verified_event:, item_binding:, exchange:, actions:)
      @port, @catalog, @ledger = port, catalog, ledger
      @verified_event, @item_binding, @exchange, @actions = verified_event, item_binding, exchange, actions
      @actors = catalog.actors.to_h { |a| [a.fetch("key"), a] }
      @active = false
      @crafting = false
      @reporting = false
    end

    def interact(map_id:, event_id:, actor:, action:)
      return :blocked unless STOCK_ACTIONS[actor] == action
      return :busy if @active
      @active = true
      begin
        # A native eligibility callback can yield or reenter this adapter.
        # Keep the lock through authorization and reject a stale map revision
        # before dispatching the ordinary menu, report or expeditions action.
        installed = @port.bind(map_id)&.fetch("map_sha256", nil)
        return :blocked unless installed.is_a?(String) && installed.match?(/\A[0-9a-f]{64}\z/)
        installed = installed.dup.freeze
        return :blocked unless authorized?(map_id, event_id, actor, action)
        method = @actions[action]
        return :unbound unless method.respond_to?(:call)
        return :blocked unless @port.bind(map_id)&.fetch("map_sha256", nil) == installed
        method.call(map_id, event_id)
      ensure
        @active = false
      end
    end

    # Installs only the matching story actions; other craft/research events
    # (balms, Origin Ore and field practice) keep their own native handlers.
    def story_handlers(fallback)
      routes = fallback.dup
      routes["craft"] = lambda do |args|
        if args[:mission] == 3 && args[:key] == "craft"
          first_poke_ball(map_id: args[:map_id], event_id: args[:event_id])
        else
          fallback["craft"]&.call(args)
        end
      end
      routes["research"] = lambda do |args|
        if args[:mission] == 4 && args[:key] == "submit"
          submit_research(map_id: args[:map_id], event_id: args[:event_id])
        else
          fallback["research"]&.call(args)
        end
      end
      routes["rank"] = lambda do |args|
        rank = {4 => ["rank-one", 1], 8 => ["rank-two", 2], 10 => ["rank-three", 3],
                11 => ["rank-four", 4], 12 => ["rank-five", 5]}[args[:mission]]
        if rank && rank.first == args[:key]
          rank_evidence(map_id: args[:map_id], event_id: args[:event_id], target: rank.last)
        else
          fallback["rank"]&.call(args)
        end
      end
      routes.freeze
    end

    # Used by StoryRuntime for Mission 3, not by the ordinary repeatable menu.
    # The ledger receipt is necessary if the bag operation succeeded but the
    # story event was interrupted before its progress was acknowledged.
    def first_poke_ball(map_id:, event_id:)
      return nil unless @port.progress.fact?("poke_ball_recipe") &&
                        authorized?(map_id, event_id, "rei_akari", "first-poke-ball", story: true)
      craft(map_id, event_id, 1, "mission:3:craft", true, "rei_akari", "first-poke-ball")
    end

    def craft_poke_balls(map_id:, event_id:, amount:)
      return :blocked unless @port.progress.fact?("poke_ball_recipe") &&
                             authorized?(map_id, event_id, "anvin", "workbench")
      return :invalid_count unless amount.is_a?(Integer) && amount.between?(1, 99)
      craft(map_id, event_id, amount, nil, false, "anvin", "workbench")
    end

    # The story event, not this method, persists the rank flag. This does not
    # change global badge level caps or unlock a destination lacking a native gate.
    def rank_evidence(map_id:, event_id:, target:)
      return nil unless target.is_a?(Integer) && target.between?(1, RANK_COSTS.length - 1)
      revision = service_revision(map_id)
      return nil unless revision && authorized?(map_id, event_id, "cyllene", "rank", story: true)
      previous = target == 1 || @port.progress.fact?("survey_rank:#{target - 1}")
      points = @ledger.submitted_points
      return nil unless previous && points >= RANK_COSTS.fetch(target) &&
                        service_revision(map_id) == revision
      {"rank" => target, "research_points" => points}.freeze
    end

    def submit_research(map_id:, event_id:)
      return nil if @reporting
      @reporting = true
      begin
        revision = service_revision(map_id)
        return nil unless revision && @port.progress.fact?("hisui_pokedex") &&
                          authorized?(map_id, event_id, "laventon", "report", story: true) &&
                          @port.progress.fact?("hisui_pokedex") && service_revision(map_id) == revision
        result = @ledger.submit
        {"confirmed" => true, "research_points" => result.fetch(:total),
         "gained" => result.fetch(:gained)}.freeze
      ensure
        @reporting = false
      end
    end

    private

    def service_revision(map_id)
      sha = @port.bind(map_id)&.fetch("map_sha256", nil)
      sha.dup.freeze if sha.is_a?(String) && sha.match?(/\A[0-9a-f]{64}\z/)
    end

    def authorized?(map_id, event_id, actor, action, story: false)
      return false unless @port.bind(map_id) && event_id.is_a?(Integer) && event_id.positive?
      row = @actors[actor]
      return false unless row
      eligible = story || @port.progress.visible_npcs(row.fetch("place")).any? { |a| a.fetch("key") == actor }
      eligible && @verified_event.call(map_id, event_id, actor, action) == true
    end

    def craft(map_id, event_id, amount, receipt, evidence, actor, action)
      return evidence ? nil : :busy if @crafting
      @crafting = true
      begin
        map_sha = @port.bind(map_id)&.fetch("map_sha256", nil)
        return evidence ? nil : :blocked unless map_sha.is_a?(String) && map_sha.match?(/\A[0-9a-f]{64}\z/)
        map_sha = map_sha.dup.freeze
        ids = (RECIPE.keys + ["poke_ball"]).to_h { |item| [item, @item_binding.call(item)] }
        return evidence ? nil : :unbound_item unless ids.values.all? { |id| id.is_a?(Symbol) } &&
                                                         ids.values.uniq.size == ids.size
        # The workbench stays open while the native item catalog is read.
        # Recheck the event and its installed map before debiting materials.
        return evidence ? nil : :blocked unless @port.progress.fact?("poke_ball_recipe") &&
            authorized?(map_id, event_id, actor, action, story: evidence) &&
            @port.bind(map_id)&.fetch("map_sha256", nil) == map_sha

        take = RECIPE.to_h { |item, count| [ids.fetch(item), count * amount] }
        give = {ids.fetch("poke_ball") => amount}
        result = @exchange.call(map_id: map_id, event_id: event_id, take: take.freeze,
                                give: give.freeze, receipt: receipt)
        return result if !evidence && [:applied, :bag_full, :materials_missing].include?(result)
        return :blocked unless evidence
        return nil unless [:applied, :already_applied].include?(result) &&
                          authorized?(map_id, event_id, actor, action, story: true) &&
                          @port.bind(map_id)&.fetch("map_sha256", nil) == map_sha
        # The native receipt permits reentry without charging the first craft
        # twice if a scene transition interrupted campaign acknowledgement.
        {"crafted" => true, "bag" => RECIPE}.freeze
      ensure
        @crafting = false
      end
    end
  end
end
