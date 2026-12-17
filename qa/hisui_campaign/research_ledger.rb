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
    end

    def observe(receipt)
      return :unverified unless receipt.is_a?(Hash) && receipt["region"] == "hisui" && @verify.call(receipt) == true
      species, task, kind, count = receipt.values_at("species", "task", "kind", "native_total")
      return :unverified unless count.is_a?(Integer) && count.positive?
      tiers = @observation_tiers.fetch([species, task, kind], EMPTY_TIERS)
      fresh = tiers.take_while { |key| key.last <= count }
                   .reject { |key| @submitted.include?(key) || @pending.include?(key) }
      @pending.merge(fresh)
      fresh.empty? ? :no_change : :recorded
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
      @pending, @submitted = fresh, completed
      true
    end

    private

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
