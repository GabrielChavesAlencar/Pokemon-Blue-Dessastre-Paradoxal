# Detached decision support for Johto's combined HG/SS campaign. Never mounts or runs an event.
require "digest"
require "json"

module BlueJohtoMascotPair
  REGION = "JOHTO".freeze
  SOURCE = {
    "HOOH" => %w[HEARTGOLD RAINBOWWING CLEARBELL BELL_TOWER_ROOF].freeze,
    "LUGIA" => %w[SOULSILVER SILVERWING TIDALBELL WHIRL_ISLANDS_CHAMBER].freeze
  }.freeze
  OUTCOMES = %w[caught defeated].freeze
  SHA = /\A[0-9a-f]{64}\z/

  # JSON must not let a later duplicate overwrite an independently reviewed role.
  class Unique < Hash
    def []=(key, value)
      raise JSON::ParserError, "duplicate reviewed key" if key?(key)
      super
    end
  end

  def self.exact?(row, keys)
    row.is_a?(Hash) && row.size == keys.size && keys.all? { |key| row.key?(key) }
  end

  def self.sha?(value)
    value.instance_of?(String) && SHA.match?(value)
  end

  def self.point?(value)
    value.instance_of?(Array) && value.size == 4 &&
      value.all? { |n| n.instance_of?(Integer) } &&
      (1000..1999).cover?(value[0]) && value[1] >= 0 && value[2] >= 0 && [2, 4, 6, 8].include?(value[3])
  end

  # approved_sha256 is an independently trusted policy value, never derived
  # from the proposed file by the integrator. No approved value exists here.
  def self.read_review(reviewed_bytes, approved_sha256)
    return nil unless reviewed_bytes.instance_of?(String) && sha?(approved_sha256) &&
                      Digest::SHA256.hexdigest(reviewed_bytes) == approved_sha256
    row = JSON.parse(reviewed_bytes, object_class: Unique)
    return nil unless exact?(row, %w[schema region mode shared_return rooms]) &&
                      row["schema"] == "johto-mascot-pair-v1" && row["region"] == REGION &&
                      row["mode"] == "EXPLICIT_CHOICE_NO_MIGRATION_DEFAULT" &&
                      point?(row["shared_return"]) && exact?(row["rooms"], SOURCE.keys)

    rooms = row["rooms"]
    return nil unless SOURCE.all? do |mon, (_edition, _wing, _bell, role)|
      link = rooms[mon]
      exact?(link, %w[role target return_to native_review_sha256]) &&
        link["role"] == role && point?(link["target"]) && point?(link["return_to"]) &&
        link["return_to"] == row["shared_return"] &&
        link["target"][0] != row["shared_return"][0] && sha?(link["native_review_sha256"])
    end
    return nil if rooms.values.map { |link| link["target"][0] }.uniq.size != SOURCE.size
    return nil if rooms.values.map { |link| link["native_review_sha256"] }.uniq.size != SOURCE.size

    row
  rescue JSON::ParserError, EncodingError
    nil
  end

  # Callers will need real, verified ports: in particular a sealed regional
  # league completion receipt tied to this exact adventure and not merely
  # the winner's sprite, an in-memory Lance flag, or a Hall from another game.
  def self.proof?(row, kind, adventure_key, guardian: nil)
    fields = %w[region kind adventure_key committed]
    fields << "guardian" if guardian
    exact?(row, fields) && (!guardian || row["guardian"] == guardian) &&
      row["region"] == REGION && row["kind"] == kind &&
      row["adventure_key"] == adventure_key && row["committed"].equal?(true)
  end

  # This proposal is never a warp, battle start/catch, save read/write, award,
  # or permission to derive coordinates. 'eligible' is solely a policy result.
  def self.plan(reviewed_bytes:, approved_sha256:, adventure_key:, region:, selection:,
                species:, arrival:, kimono_ritual: nil, local_league: nil, bag_keys: [],
                outcomes: {}, active_battle: nil)
    return :sealed_no_native_review unless (review = read_review(reviewed_bytes, approved_sha256))
    return :wrong_adventure unless sha?(adventure_key) && region == REGION
    return :selection_undefined unless SOURCE.key?(selection)
    return :unsupported_species unless SOURCE.key?(species)
    return :wrong_return unless point?(arrival) && review["shared_return"] == arrival
    return :invalid_progress unless outcomes.is_a?(Hash) &&
      outcomes.all? { |mon, value| SOURCE.key?(mon) && OUTCOMES.include?(value) } &&
      bag_keys.instance_of?(Array) && bag_keys.all? { |key| key.instance_of?(String) }
    return :busy unless active_battle.nil?
    return :already_resolved if outcomes.key?(species)

    row = review["rooms"][species]
    wing, bell = SOURCE[species][1, 2]
    if species == selection
      return :campaign_not_certified unless proof?(kimono_ritual, "J17_KIMONO_AND_RITUAL", adventure_key, guardian: species)
      return :required_keys_missing unless bag_keys.include?(wing) && bag_keys.include?(bell)
    else
      return :johto_league_not_certified unless proof?(local_league, "J20_DURABLE_JOHTO_LEAGUE", adventure_key)
      return :required_keys_missing unless bag_keys.include?(wing)
    end
    {status: :eligible, species: species.dup.freeze, role: row["role"].freeze,
     target: row["target"].freeze, return_to: row["return_to"].freeze}.freeze
  end
end
