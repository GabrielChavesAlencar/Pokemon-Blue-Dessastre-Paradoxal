# J17.3: no register hook, assignment, item grant, warp, version prompt, unlock
# or guardian. These readers expose prerequisites for a future reviewed mount.
module BlueJohtoGuardianPrerequisites
  CANONICAL = {
    "HEARTGOLD" => [:RAINBOWWING, :CLEARBELL, "BELL_TOWER"].freeze,
    "SOULSILVER" => [:SILVERWING, :TIDALBELL, "WHIRL_ISLANDS"].freeze
  }.freeze
  SHA256 = /\A[a-f0-9]{64}\z/
  STEP_KEYS = %w[policy version theater_tier wing bell].freeze

  def self.context
    return nil unless defined?(BlueJohtoPilot) && BlueJohtoPilot.regional_state &&
                      defined?(BlueJohtoRadioFinale) && BlueJohtoRadioFinale.restored? &&
                      defined?(BlueJohtoDragonsDen) && BlueJohtoDragonsDen.earned_rising? &&
                      defined?(BlueJohtoKimonoChallenges) && BlueJohtoKimonoChallenges.complete?
    flags = BlueJohtoPilot.progress
    tier = BlueJohtoKimonoChallenges.completion_tier
    return nil unless flags.is_a?(Hash) && ["normal", "master"].include?(tier)
    [flags, tier]
  end

  def self.native(key)
    return nil unless CANONICAL.values.any? { |values| values[0, 2].include?(key) } &&
                      defined?(GameData::Item) && GameData::Item.respond_to?(:try_get)
    item = GameData::Item.try_get(key)
    return nil unless item && item.respond_to?(:id) && item.id == key &&
                      item.respond_to?(:is_key_item?) && item.is_key_item? &&
                      item.respond_to?(:price) && item.price == 0 &&
                      item.respond_to?(:sell_price) && item.sell_price == 0 &&
                      item.respond_to?(:field_use) && item.field_use == 0 &&
                      item.respond_to?(:battle_use) && item.battle_use == 0
    return nil if item.respond_to?(:move) && !item.move.nil?
    item
  end

  # Separate explicit policy and per-save authority. A legacy value in
  # johto_campaign_version alone is not proof that anyone chose it.
  def self.resolve(policy, selection)
    current = context
    return nil unless current && policy.is_a?(Hash) && selection.is_a?(Hash)
    return nil unless policy.keys.sort_by(&:to_s) == ["pairs", "sha256"] &&
                      policy["sha256"].is_a?(String) && SHA256.match?(policy["sha256"]) &&
                      policy["pairs"].is_a?(Hash) && !policy["pairs"].empty? &&
                      policy["pairs"].all? { |k, v| CANONICAL.key?(k) && CANONICAL[k] == v }
    return nil unless selection.keys.sort_by(&:to_s) == ["origin", "policy", "version"] &&
                      selection["origin"] == "explicit_johto_campaign_selection" &&
                      selection["policy"] == policy["sha256"]
    row = policy["pairs"][selection["version"]]
    return nil unless row && current[0]["johto_campaign_version"] == selection["version"]
    return nil unless native(row[0]) && native(row[1])
    # Descriptor only. No public callers or mounted selector in this lot.
    [policy["sha256"], selection["version"], current[1], *row].freeze
  end

  def self.receipt_matches?(resolved, receipt)
    return false unless resolved.is_a?(Array) && resolved.size == 6 && receipt.is_a?(Hash) &&
                        receipt.keys.all? { |k| STEP_KEYS.include?(k) }
    return false unless CANONICAL[resolved[1]] == resolved[3, 3] &&
                        receipt["policy"] == resolved[0] && receipt["version"] == resolved[1] &&
                        receipt["theater_tier"] == resolved[2]
    return false if receipt.key?("wing") && receipt["wing"] != resolved[3].to_s
    return false if receipt.key?("bell") && (receipt["bell"] != resolved[4].to_s || !receipt["wing"])
    true
  end

  def self.exact_pair_in_bag?(resolved, receipt)
    return false unless receipt_matches?(resolved, receipt) && receipt["wing"] && receipt["bell"]
    return false unless $bag && $bag.respond_to?(:quantity)
    [resolved[3], resolved[4]].all? { |id| native(id) && $bag.quantity(id) == 1 }
  end
end
