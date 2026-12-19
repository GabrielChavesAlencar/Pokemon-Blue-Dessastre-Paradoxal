# frozen_string_literal: true
require "set"

module Hisui
  # Each (species/form, task, threshold) can contribute only once.
  # Tasks/threshold/points come from a reviewed Hisui-only research table.
  # Field observations enter only through the native receipt verifier.
  class ResearchLedger
    KINDS = %w[caught seen defeated used_move evolved observed].freeze
    ID = /\A[A-Za-z0-9_:-]{1,100}\z/
    EMPTY_TIERS = [].freeze
    OBSERVATION_FIELDS = %w[region map_id event_id place species task kind native_total proof].freeze

    def initialize(tasks:, verify_observation:)
      @rules = {}
      tasks.each do |row|
        species, task, kind, tier, points = row.values_at("species", "task", "kind", "tier", "points")
        key = [species, task, tier]
        unless species.is_a?(String) && species.match?(ID) && task.is_a?(String) && task.match?(ID) &&
               KINDS.include?(kind) && tier.is_a?(Integer) && tier.between?(1, 999) &&
               points.is_a?(Integer) && points.between?(1, 1000) && !@rules.key?(key)
          raise ArgumentError, "invalid Hisui task"
        end
        # Ledger keys also live in sets; own their strings so later caller
        # mutations cannot invalidate a recorded hash key.
        @rules[[species.dup.freeze, task.dup.freeze, tier].freeze] = [kind.dup.freeze, points].freeze
      end
      # Compile once: action callbacks look up one species/form and task,
      # while snapshot reloads reuse owned immutable keys by direct lookup.
      @rules.freeze
      @canonical_keys = @rules.keys.to_h { |key| [key, key] }.freeze
      @observation_tiers = @rules.keys.group_by do |key|
        species, task, = key
        [species, task, @rules.fetch(key).first].freeze
      end.transform_values { |keys| keys.sort_by(&:last).freeze }.freeze
      @verify = verify_observation
      @pending, @submitted = Set.new, Set.new
      @observing = false
    end

    def observe(receipt)
      return :unverified if @observing
      return :unverified unless receipt.is_a?(Hash) && receipt["region"] == "hisui"
      claims = receipt.values_at(*OBSERVATION_FIELDS).map { |value| value.is_a?(String) ? value.dup.freeze : value }.freeze
      species, task, kind, count = claims.values_at(4, 5, 6, 7)
      return :unverified unless count.is_a?(Integer) && count.positive?
      pending, submitted = @pending, @submitted
      @observing = true
      begin
        return :unverified unless @verify.call(receipt) == true && receipt.values_at(*OBSERVATION_FIELDS) == claims &&
                                  @pending.equal?(pending) && @submitted.equal?(submitted)
        tiers = @observation_tiers.fetch([species, task, kind], EMPTY_TIERS)
        fresh = tiers.take_while { |key| key.last <= count }
                     .reject { |key| @submitted.include?(key) || @pending.include?(key) }
        @pending.merge(fresh)
        fresh.empty? ? :no_change : :recorded
      ensure
        @observing = false
      end
    end

    def submit
      gained = points(@pending)
      @submitted.merge(@pending)
      @pending.clear
      {gained: gained, total: submitted_points}.freeze
    end

    def submitted_points
      points(@submitted)
    end

    def snapshot
      {"schema" => 1, "pending" => snapshot_keys(@pending),
       "submitted" => snapshot_keys(@submitted)}
    end

    def restore(data)
      return false unless data.is_a?(Hash) && data["schema"] == 1
      pending, submitted = data.values_at("pending", "submitted")
      return false unless pending.is_a?(Array) && submitted.is_a?(Array)
      fresh = canonical_set(pending)
      completed = canonical_set(submitted)
      return false unless fresh && completed && (fresh & completed).empty?
      # Observation always earns every threshold up to the native count.
      # Reload must reject a later milestone without its earlier milestones.
      return false unless complete_prefixes?(completed) && complete_prefixes?(completed | fresh)
      @pending, @submitted = fresh, completed
      true
    end

    private

    def complete_prefixes?(recorded)
      @observation_tiers.values.all? do |keys|
        length = keys.count { |key| recorded.include?(key) }
        keys.first(length).all? { |key| recorded.include?(key) }
      end
    end

    def canonical_set(rows)
      rows.each_with_object(Set.new) do |row, result|
        key = @canonical_keys[row]
        return nil unless key && result.add?(key)
      end
    end

    def snapshot_keys(rows)
      rows.to_a.sort.map { |species, task, tier| [species.dup, task.dup, tier] }
    end

    def points(rows)
      rows.sum { |key| @rules.fetch(key).last }
    end
  end
end
