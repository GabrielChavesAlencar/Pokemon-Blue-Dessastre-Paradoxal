# frozen_string_literal: true

require_relative "alola_starter_delivery"

class FailingCampaign
  attr_accessor :fail_next

  def instance_variable_set(key, value)
    super
    if fail_next && key == AlolaStarterDelivery::RECEIPT_IVAR
      self.fail_next = false
      raise IOError, "simulated receipt failure after assignment"
    end
  end
end

def equal(expected, got)
  raise "Expected #{expected.inspect}, got #{got.inspect}" unless expected == got
end

CONTEXT = {
  :owner => "discardable-slot-a/player-a/journey-a", :edition => "ULTRA_MOON",
  :entry => :new_game, :region => :alola, :map_id => 6010,
  :event => :route_01_starter_choice, :capacity => 6
}.freeze
STARTER = ->(species, level) { [species, level] }
impossible = ->(*) { raise "builder should never run" }
resident = [:ZUBAT, 12]
party = [resident]
campaign = FailingCampaign.new
give = ->(choice, builder = STARTER, ctx = CONTEXT) {
  AlolaStarterDelivery.give(:campaign => campaign, :party => party, :context => ctx,
    :choice => choice, :build => builder)
}
equal(:cancelled, give.call(nil, impossible))
equal(:visitor, give.call("ROWLET", impossible, CONTEXT.merge(:entry => :regional_visit)))
equal(:creation_failed, give.call("ROWLET", ->(*) { nil }))
equal(:delivery_failed, give.call("ROWLET", ->(*) { raise IOError, "factory failed" }))
equal([resident], party)
equal(false, campaign.instance_variable_defined?(AlolaStarterDelivery::RECEIPT_IVAR))
campaign.fail_next = true
equal(:delivery_failed, give.call("POPPLIO"))
equal([resident], party)
equal(true, party.first.equal?(resident))
equal(false, campaign.instance_variable_defined?(AlolaStarterDelivery::RECEIPT_IVAR))
equal(:granted, give.call("POPPLIO"))
equal([resident, [:POPPLIO, 5]], party)
campaign, party = Marshal.load(Marshal.dump([campaign, party]))
equal(:already_granted, give.call("LITTEN", impossible))
equal([resident, [:POPPLIO, 5]], party)
party.pop
equal(:already_granted, give.call("LITTEN", impossible)) # boxed starter remains recorded
puts "ALOLA_AL01B_STARTER_PARTY_RECEIPT_ROLLBACK_OK native=false installed=false saves_written=0"
