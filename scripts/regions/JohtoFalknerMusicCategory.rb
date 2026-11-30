# Inert J21 classification. No loader, hook, map, configuration or audio.
#
# A future authorized local caller must obtain the actual compiled
# GameData::Trainer#id from the exact existing Falkner dispatch before the
# engine converts the record into a battle opponent. NPCTrainer preserves
# type/version but its name can be localized and its id is not that PBS key.
# The caller supplies and retains a fresh Object.new as the per-battle
# identity. Do not reconstruct it later from map number, display name,
# staged bundle or a badge flag. Nothing is registered or stored globally.
module BlueJohtoFalknerMusicCategory
  TYPE = :BLUE_JOHTO_FALKNER
  NAME = "Falkner".freeze
  EVENT_KEY = "JH_VIOLET_FALKNER".freeze
  GYM_CATEGORY = "gym".freeze
  Context = Struct.new(:battle_identity, :version)
  private_constant :Context

  def self.capture(region:, source_event:, requested_key:, compiled_key:, battle_identity:)
    return nil unless region.instance_of?(String) && region == "JOHTO" &&
                      source_event.instance_of?(String) && source_event == EVENT_KEY &&
                      battle_identity.instance_of?(Object)
    return nil unless falkner_key?(requested_key) && falkner_key?(compiled_key) &&
                      requested_key == compiled_key
    Context.new(battle_identity, compiled_key[2]).freeze
  end

  # Opponents are supplied only as the actual battle NPCTrainer type/version
  # pairs (one in the existing Falkner event). Use the same battle identity
  # at entry and at the native trainer-success branch. Result 1 is the
  # trainer win in the project's pinned Essentials 21.1; a caller must not
  # provide it for an unobserved win, badge, or early readiness signal.
  def self.category(phase:, context:, battle_identity:, opponents:, native_decision: nil)
    return nil unless context.instance_of?(Context) && context.frozen? &&
                      context.battle_identity.equal?(battle_identity)
    return nil unless opponents.instance_of?(Array) && opponents.length == 1
    foe = opponents[0]
    return nil unless foe.instance_of?(Array) && foe.length == 2 && foe[0].equal?(TYPE) &&
                      foe[1].instance_of?(Integer) && foe[1] == context.version
    return GYM_CATEGORY if phase.equal?(:battle_start) && native_decision.nil?
    return GYM_CATEGORY if phase.equal?(:trainer_victory) &&
                           native_decision.instance_of?(Integer) && native_decision == 1
    nil
  end

  def self.falkner_key?(key)
    key.instance_of?(Array) && key.length == 3 && key[0].equal?(TYPE) &&
      key[1].instance_of?(String) && key[1] == NAME && key[2].instance_of?(Integer) &&
      (key[2] == 0 || key[2] == 1)
  end
  private_class_method :falkner_key?
end
