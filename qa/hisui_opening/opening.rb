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
