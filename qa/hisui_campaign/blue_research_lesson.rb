# frozen_string_literal: true
require_relative "world_port"

module Hisui
  # Connects Mission 4 to the scoped ledger, not to a global Pokédex or badge.
  class BlueResearchLesson
    FIRST_REPORT_RANK = 500
    FIELD = %w[obsidian crimson cobalt coronet alabaster].freeze
    SHA = /\A[0-9a-f]{64}\z/

    def initialize(port:, ledger:, services:, event_live:, event_reviewed:, show_briefing:,
                   open_tasks:, confirm_report:, award_rank:, verify_rank:)
      @port, @ledger, @services = port, ledger, services
      @event_live, @event_reviewed = event_live, event_reviewed
      @show_briefing, @open_tasks, @confirm_report = show_briefing, open_tasks, confirm_report
      @award_rank, @verify_rank = award_rank, verify_rank
      @report_busy = false
    end

    def observe(map_id:, receipt:)
      row = @port.bind(map_id)
      return :unverified unless row && FIELD.include?(row["map_region"]) && enabled? &&
                                receipt.is_a?(Hash) && receipt["map_id"] == map_id &&
                                receipt["proof"].to_s.match?(SHA)
      allowed_place = Array(row["places"]).include?(receipt["place"])
      return :unverified unless allowed_place
      # The ledger also independently checks the physical action, species/form,
      # task ID and native total supplied by the reviewed observation source.
      @ledger.observe(receipt)
    end

    def story_handlers(fallback)
      routes = fallback.dup
      routes["dialogue"] = lambda do |args|
        if args[:mission] == 4 && args[:key] == "briefing"
          verified_lesson(args, "fieldlands-camp", "Laventon", "briefing", @show_briefing)
        else
          fallback["dialogue"]&.call(args)
        end
      end
      routes["research"] = lambda do |args|
        if args[:mission] == 4 && args[:key] == "tasks"
          verified_lesson(args, "aspiration-hill", "Rei/Akari", "tasks", @open_tasks)
        elsif args[:mission] == 4 && args[:key] == "submit"
          report(args)
        else
          fallback["research"]&.call(args)
        end
      end
      routes["rank"] = lambda do |args|
        if args[:mission] == 4 && args[:key] == "rank-one"
          confirm_first_rank(args, fallback["rank"])
        else
          fallback["rank"]&.call(args)
        end
      end
      routes.freeze
    end

    # The first report can be below 500. The same reviewed professor can file
    # additional reports; this never acknowledges Mission 4 a second time.
    def report_again(map_id:, event_id:)
      waiting_rank = @port.progress.current_step(4)&.fetch("key", nil) == "rank-one"
      return nil unless waiting_rank || @port.progress.completed.include?(4)
      report({map_id: map_id, event_id: event_id, place: "fieldlands-camp", actor: "Laventon"}.freeze)
    end

    private

    def enabled?
      @port.progress.completed.include?(3) && @port.progress.fact?("hisui_pokedex")
    end

    def reviewed?(args, place, actor, action)
      context = @port.bind(args[:map_id])
      enabled? && context && args[:place] == place && args[:actor] == actor &&
        Array(context["places"]).include?(place) && @event_live.call(args[:map_id], args[:event_id]) == true &&
        @event_reviewed.call(args[:map_id], args[:event_id], place, actor, action) == true
    end

    def report(args)
      return nil if @report_busy
      @report_busy = true
      begin
        site = lesson_site(args, "fieldlands-camp", "Laventon", "submit")
        return nil unless site && @confirm_report.call(args) == true &&
                          lesson_site(args, "fieldlands-camp", "Laventon", "submit") == site
        @services.submit_research(map_id: site[0], event_id: site[1])
      ensure
        @report_busy = false
      end
    end

    def verified_lesson(args, place, actor, action, callback)
      site = lesson_site(args, place, actor, action)
      return nil unless site && callback.call(args) == true &&
                        lesson_site(args, place, actor, action) == site
      {"confirmed" => true}.freeze
    end

    def lesson_site(args, place, actor, action)
      map, event = args.values_at(:map_id, :event_id)
      keys = [:map_id, :event_id, :place, :actor, :mission, :key]
      step = args[:key]
      identity = [map, event, place, actor, args[:mission], step.is_a?(String) ? step.dup.freeze : step]
      digest = @port.bind(map)&.fetch("map_sha256", nil)
      return nil unless digest.is_a?(String) && digest.match?(SHA)
      digest = digest.dup.freeze
      return nil unless reviewed?(args, place, actor, action) && args.values_at(*keys) == identity &&
                        @port.bind(map)&.fetch("map_sha256", nil) == digest && enabled?
      [*identity, digest].freeze
    end

    def confirm_first_rank(args, rank_handler)
      return nil unless reviewed?(args, "galaxy-hall-1f", "Cyllene", "rank-one") && rank_handler &&
                        @ledger.submitted_points >= FIRST_REPORT_RANK
      map_sha = @port.bind(args[:map_id])&.fetch("map_sha256", nil)
      return nil unless map_sha.is_a?(String) && map_sha.match?(SHA)
      map_sha = map_sha.dup.freeze
      result = rank_handler.call(args)
      points = @ledger.submitted_points
      return nil unless result.is_a?(Hash) && result["rank"] == 1 && points >= FIRST_REPORT_RANK &&
                        result["research_points"] == points && first_rank_current?(args, map_sha, points)
      stamp = "hisui:mission:4:rank-one"
      receipt = @award_rank.call(args, stamp, 1)
      return nil unless receipt.is_a?(Hash) && receipt["stamp"] == stamp && receipt["rank"] == 1 &&
                        %w[applied already_applied].include?(receipt["status"]) &&
                        receipt["proof"].to_s.match?(SHA) && @verify_rank.call(args, receipt) == true &&
                        first_rank_current?(args, map_sha, points)
      {"rank" => 1, "research_points" => points}.freeze
    end

    # The rank screen may yield. A changed ledger or lost Cyllene event
    # cannot commit progress; the same native award receipt remains retryable.
    def first_rank_current?(args, map_sha, points)
      reviewed?(args, "galaxy-hall-1f", "Cyllene", "rank-one") &&
        @port.bind(args[:map_id])&.fetch("map_sha256", nil) == map_sha &&
        @ledger.submitted_points == points
    end
  end
end
