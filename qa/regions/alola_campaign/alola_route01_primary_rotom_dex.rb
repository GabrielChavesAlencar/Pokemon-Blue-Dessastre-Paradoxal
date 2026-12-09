# frozen_string_literal: true
require_relative "alola_route01_primary_lab_admission"

# USUM story checkpoint, not a new item, a party Rotom or a menu replacement.
# A future lab adapter must verify the actual Kukui event and ensure that the
# active player already owns a native Pokédex before it calls this policy.
module BlueAlolaPrimaryRotomDex
  ADMIT=BlueAlolaPrimaryLabAdmission
  KEY="alola:usum:route_01:rotom_dex"
  FIELD=:@blue_alola_rotom_dex

  def self.expected(journey:, victory:, reward:, inventory:, trainer_id:, native_dex:)
    return nil unless trainer_id.is_a?(Integer) && native_dex.equal?(true) &&
      journey.is_a?(Hash) && journey["trainer"]==trainer_id &&
      ADMIT.allowed?(journey:journey,victory:victory,reward:reward,inventory:inventory)
    {"key"=>KEY,"owner"=>victory["owner"],"edition"=>victory["edition"],
     "starter"=>victory["starter"],"trainer"=>trainer_id,"stage"=>"upgraded"}.freeze
  end

  def self.interact(kukui_owned:, current:, **state)
    want=expected(**state)
    return [:unavailable,current] unless want && kukui_owned.equal?(true)
    return [:already_upgraded,current] if current==want
    return [:invalid_prior,current] unless current.nil?
    [:upgraded,want]
  end

  def self.upgraded?(current:, **state)
    want=expected(**state)
    !want.nil? && current==want
  end
end
