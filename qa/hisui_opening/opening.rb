# frozen_string_literal: true
module Hisui
  # Pure rules for the visual QA slice. No engine hooks, global switches, or saves.
  class Opening
    STARTERS = %i[rowlet cyndaquil oshawott].freeze
    PLAYBOOK = {
      wake: [:arrival, :prelude_beach],
      meet_laventon: [:laventon, :prelude_beach],
      recover_arc_phone: [:arc_phone, :prelude_beach],
      begin_practice: [:practice, :practice_field],
      enter_jubilife: [:jubilife, :jubilife_seaside_gate],
      visit_wallflower: [:wallflower, :wallflower],
      enter_quarters: [:quarters, :your_quarters],
      rest: [:morning, :your_quarters],
      report_to_cyllene: [:entry_trial, :galaxy_hall],
      speak_to_laventon: [:starter_choice, :galaxy_hall],
    }.freeze
    SEQUENCE = [[:unstarted, :wake], [:arrival, :meet_laventon],
                [:laventon, :recover_arc_phone], [:arc_phone, :begin_practice],
                [:practice_complete, :enter_jubilife], [:jubilife, :visit_wallflower],
                [:wallflower, :enter_quarters], [:quarters, :rest],
                [:morning, :report_to_cyllene], [:entry_trial, :speak_to_laventon]].to_h.freeze

    def initialize
      @phase, @region_location = :unstarted, :prelude_beach
      @phone = false
      @balls = 0
      @caught = []
      @broke_free = nil
      @starter = nil
    end

    def snapshot
      { phase: @phase, location: @region_location, arc_phone: @phone,
        practice_balls: @balls, practice_captures: @caught.dup.freeze,
        practice_escaped_once: @broke_free, starter: @starter,
        expedition_enabled: false }.freeze
    end

    # Schema-aware Hisui record only; never opens or rewrites a game save.
    def regional_record
      snapshot.transform_keys(&:to_s).merge("schema" => "hisui-opening-v1").freeze
    end

    def restore_regional_record(raw)
      return :invalid unless raw.is_a?(Hash)
      record = raw.transform_keys(&:to_s)
      return :invalid unless record["schema"] == "hisui-opening-v1" && record["expedition_enabled"] == false
      phases = %i[unstarted arrival laventon arc_phone practice practice_complete jubilife wallflower
                  quarters morning entry_trial starter_choice starter_chosen]
      fase = phases.find { |value| value.to_s == record["phase"].to_s }
      return :invalid unless fase
      where = case fase
              when :unstarted, :arrival, :laventon, :arc_phone then :prelude_beach
              when :practice, :practice_complete then :practice_field
              when :jubilife then :jubilife_seaside_gate
              when :wallflower then :wallflower
              when :quarters, :morning then :your_quarters
              else :galaxy_hall
              end
      return :invalid unless record["location"].to_s == where.to_s
      phone = record["arc_phone"]
      return :invalid unless phone == (phases.index(fase) >= phases.index(:arc_phone))
      balls, raw_targets = record.values_at("practice_balls", "practice_captures")
      return :invalid unless balls.is_a?(Integer) && balls.between?(0, 50) && raw_targets.is_a?(Array)
      targets = raw_targets.map { |v| STARTERS.find { |s| s.to_s == v.to_s } }
      return :invalid if targets.any?(&:nil?) || targets.uniq.size != targets.size || targets.size > 2
      escaped = STARTERS.find { |v| v.to_s == record["practice_escaped_once"].to_s }
      starter = STARTERS.find { |v| v.to_s == record["starter"].to_s }
      return :invalid if record["starter"] && !starter
      return :invalid if record["practice_escaped_once"] && !escaped
      if fase == :practice
        return :invalid if escaped && (targets.size != 2 || targets.include?(escaped))
      else
        return :invalid unless balls.zero? && targets.empty?
        after_practice = phases.index(fase) >= phases.index(:practice_complete)
        return :invalid unless after_practice == !escaped.nil?
      end
      return :invalid unless (fase == :starter_chosen) == !starter.nil?
      @phase, @region_location, @phone = fase, where, phone
      @balls, @caught, @broke_free, @starter = balls, targets, escaped, starter
      :restored
    end

    def advance(event)
      unless SEQUENCE[@phase] == event && PLAYBOOK.key?(event)
        raise ArgumentError, "event #{event.inspect} not allowed during #{@phase}"
      end
      @phase, @region_location = PLAYBOOK.fetch(event)
      @phone = true if event == :recover_arc_phone
      @balls = 50 if event == :begin_practice
      snapshot
    end

    # hit must be explicit; invalid requests do not consume a ball.
    def throw(species, hit:)
      raise ArgumentError, 'not in tutorial' unless @phase == :practice
      unless STARTERS.include?(species) && !@caught.include?(species)
        raise ArgumentError, 'invalid practice target'
      end
      raise ArgumentError, 'hit must be boolean' unless [true, false].include?(hit)
      raise ArgumentError, 'ask Laventon for more practice balls' if @balls.zero?

      @balls -= 1
      return :miss unless hit

      if @caught.length == 2 && @broke_free.nil?
        @broke_free = species
        return :escaped
      end

      @caught << species
      return :practice_catch unless @caught.length == 3

      @phase = :practice_complete
      @balls = 0
      @caught.clear
      :tutorial_complete
    end

    def ask_laventon_for_balls
      unless @phase == :practice && @balls.zero?
        raise ArgumentError, 'refill requires an active tutorial and zero loans'
      end
      @balls = 10
      snapshot
    end

    def choose_starter(species)
      unless @phase == :starter_choice && STARTERS.include?(species) && @starter.nil?
        raise ArgumentError, 'starter not selectable'
      end
      @starter = species
      @phase = :starter_chosen
      snapshot
    end
  end
end
