# frozen_string_literal: true
# Windows MapID Lab only. Pure provider: no hook, global access, file writing or spawn.
require "digest"
require "json"

module BlueMapIDLabRegionalStart
  SHA256 = /\A[0-9a-f]{64}\z/
  REVISION = /\A[0-9a-f]{40}\z/
  # Coordinates are native TRAVEL arrival/agent evidence from the exact lab.
  # They are NOT the original game introductions or New Game proof.
  POINTS = {
    "JOHTO" => {"role" => "NEW_BARK_OUTSIDE", "starter_roster" => %w[CHIKORITA CYNDAQUIL TOTODILE].freeze, "name" => "BlueLab_johto_New Bark Town".freeze,
                "size" => [22,48].freeze, "arrival" => [1002,13,35,2].freeze, "agent" => [1002,13,36,8].freeze}.freeze,
    "HOENN" => {"role" => "LITTLEROOT_OUTSIDE", "starter_roster" => %w[TREECKO TORCHIC MUDKIP].freeze, "name" => "BlueLab_hoenn_Littleroot Town".freeze,
                "size" => [20,20].freeze, "arrival" => [2000,10,10,2].freeze, "agent" => [2000,10,11,8].freeze}.freeze,
    "SINNOH" => {"role" => "TWINLEAF_OUTSIDE", "starter_roster" => %w[TURTWIG CHIMCHAR PIPLUP].freeze, "name" => "Twinleaf Town".freeze,
                 "size" => [36,36].freeze, "arrival" => [3002,18,18,2].freeze, "agent" => [3002,18,19,8].freeze}.freeze
  }.freeze
  MODE = "MAPID_LAB_COLD_NEW_GAME_OUTDOOR".freeze
  WITNESSES = %w[
    from_title_new_game cold_empty_slot avatar_visible_and_walked initial_and_current_correct
    bag_does_not_inherit_foreign_keys no_foreign_party_or_badges local_starter_claimed_once
    local_exit_walked regional_agent_return_and_no_softlock
    disposable_continue_same_adventure system_start_restored
    no_legacy_or_player_save_edits
  ].map(&:freeze).freeze

  class UniqueKeys < Hash
    def []=(key, value)
      raise JSON::ParserError, "duplicate key" if key?(key)
      super
    end
  end

  def self.exact?(obj, keys)
    obj.is_a?(Hash) && obj.size == keys.size && keys.all? { |key| obj.key?(key) }
  end

  def self.digest?(value, regex)
    value.instance_of?(String) && regex.match?(value)
  end

  def self.candidate(region)
    return nil unless region.instance_of?(String)
    POINTS[region]
  end

  # Future integrators must inject 'runtime' from already certified installed
  # compiled media, and expected proof SHA from a separately trusted manifest.
  # Never compute the expected SHA from the candidate bytes supplied here.
  def self.approved_spawn(region, reviewed_bytes: nil, approved_sha256: nil, runtime: nil)
    c = candidate(region)
    return nil unless c && reviewed_bytes.instance_of?(String) && reviewed_bytes.bytesize <= 8192 &&
                      digest?(approved_sha256, SHA256) && Digest::SHA256.hexdigest(reviewed_bytes) == approved_sha256
    return nil unless exact?(runtime, %w[revision lab_id compiled_map_sha256 catalog_sha256 apply_pending open_trigger_clear out_and_back_walkable]) &&
      runtime["lab_id"] == "BlueMapIDLabWindows-v1" && digest?(runtime["revision"], REVISION) &&
      %w[compiled_map_sha256 catalog_sha256].all? { |key| digest?(runtime[key], SHA256) } &&
      runtime["apply_pending"].equal?(false) && runtime["open_trigger_clear"].equal?(true) &&
      runtime["out_and_back_walkable"].equal?(true)

    v = JSON.parse(reviewed_bytes, object_class: UniqueKeys)
    return nil unless exact?(v, %w[mode region revision compiled_map_sha256 catalog_sha256 role name size arrival agent starter_roster witnesses]) &&
      v["mode"] == MODE && v["region"] == region &&
      %w[revision compiled_map_sha256 catalog_sha256].all? { |key| v[key] == runtime[key] } &&
      %w[role name size arrival agent starter_roster].all? { |key| v[key].eql?(c[key]) } &&
      exact?(v["witnesses"], WITNESSES) && WITNESSES.all? { |key| v["witnesses"][key].equal?(true) }
    c["arrival"]
  rescue JSON::ParserError, EncodingError
    nil
  end

  def self.available?(region, **proof)
    !approved_spawn(region, **proof).nil?
  end
end
