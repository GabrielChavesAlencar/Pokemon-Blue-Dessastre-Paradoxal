# frozen_string_literal: true
require_relative "campaign"

module Hisui
  # Resolves exact art and battle identities inside a single audited QA build.
  # A logical alias never implies sprite reuse across different character variants.
  class BlueActorBindings
    TOKEN = /\A[A-Za-z0-9_][A-Za-z0-9_ -]*\z/
    TYPE = /\A[A-Z][A-Z0-9_]*\z/
    SHA = /\A[0-9a-f]{64}\z/

    def initialize(demands:, approved_assets:, fights:, installed_root:, baseline_sha256:, protagonist:)
      @demands, @fights = demands, fights
      @assets = approved_assets
      @root, @baseline, @protagonist = installed_root, baseline_sha256, protagonist
    end

    def demand(alias_key)
      identity = @demands.fetch("actor_aliases")[alias_key.to_s]
      identity && identity_key(identity)
    end

    def overworld(alias_key)
      identity = demand(alias_key)
      identity && graphic(@assets.dig(identity, "overworld"), "Graphics/Characters", identity)
    end

    # A rival binding must choose the opposite protagonist's role, name and art.
    def trainer(fight_key)
      fight = @fights[fight_key.to_s]
      return nil unless fight.is_a?(Hash) && fight["kind"] == "trainer"
      key = @demands.fetch("fight_actors")[fight_key.to_s]
      identity = key && identity_key(key)
      return nil unless identity && defined?(GameData::TrainerType)
      row = @assets.dig(identity, "battle")
      return nil unless row.is_a?(Hash) && row["trainer_type"].to_s.match?(TYPE)
      type = row.fetch("trainer_type").to_sym
      actual = GameData::TrainerType.get(type)
      return nil unless actual && actual.id == type
      front = graphic(row["front"], "Graphics/Trainers", identity)
      # Essentials resolves the default trainer front directly by the type ID.
      return nil unless front == type.to_s
      name = key == "rei_akari" ? identity.capitalize : fight["trainer"]
      name.is_a?(String) && !name.empty? ? {type: type, name: name}.freeze : nil
    rescue ArgumentError, KeyError
      nil
    end

    private

    def identity_key(identity)
      return identity unless identity == "rei_akari"
      {"rei" => "akari", "akari" => "rei"}[@protagonist]
    end

    def graphic(row, folder, identity)
      return nil unless row.is_a?(Hash) && row["identity"] == identity && row["approved"] == true &&
                        row["baseline_sha256"] == @baseline && @baseline.to_s.match?(SHA) &&
                        row["sha256"].to_s.match?(SHA) && row["stem"].to_s.match?(TOKEN) &&
                        row["source"].is_a?(String) && !row["source"].strip.empty?
      dir = File.realpath(File.join(@root, folder))
      root = File.realpath(@root)
      return nil unless dir == File.join(root, folder)
      path = File.join(dir, row.fetch("stem") + ".png")
      return nil unless File.realpath(path) == path && File.file?(path)
      return nil unless Digest::SHA256.file(path).hexdigest == row["sha256"]
      row.fetch("stem")
    rescue SystemCallError, ArgumentError
      nil
    end
  end
end
