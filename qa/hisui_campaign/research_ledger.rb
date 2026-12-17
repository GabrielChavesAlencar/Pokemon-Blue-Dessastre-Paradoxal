# frozen_string_literal: true
require "set"

module Hisui
  # Each (species/form, task, threshold) can contribute only once.
  # Tasks/threshold/points come from a reviewed Hisui-only research table.
  # Field observations enter only through the native receipt verifier.
  class ResearchLedger
    KINDS = %w[caught seen defeated used_move evolved observed].freeze
    ID = /\A[A-Za-z0-9_:-]{1,100}\z/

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
      @verify = verify_observation
      @pending, @submitted = Set.new, Set.new
    end

    def observe(receipt)
      return :unverified unless receipt.is_a?(Hash) && receipt["region"] == "hisui" && @verify.call(receipt) == true
      species, task, kind, count = receipt.values_at("species", "task", "kind", "native_total")
      return :unverified unless count.is_a?(Integer) && count.positive?
      matches = @rules.keys.select { |s, t, tier| s == species && t == task && tier <= count &&
                                                  @rules.fetch([s, t, tier]).first == kind }
      fresh = matches.reject { |key| @submitted.include?(key) || @pending.include?(key) }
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
      return false unless pending.is_a?(Array) && submitted.is_a?(Array) &&
                          pending.all? { |a| @rules.key?(a) } && submitted.all? { |a| @rules.key?(a) }
      fresh = pending.to_set
      completed = submitted.to_set
      return false unless fresh.size == pending.size && completed.size == submitted.size &&
                          (fresh & completed).empty?
      @pending, @submitted = fresh.map { |key| @rules.keys.find { |k| k == key } }.to_set,
                             completed.map { |key| @rules.keys.find { |k| k == key } }.to_set
      true
    end

    private

    def snapshot_keys(rows)
      rows.to_a.sort.map { |species, task, tier| [species.dup, task.dup, tier] }
    end

    def points(rows)
      rows.sum { |key| @rules.fetch(key).last }
    end
  end
end
