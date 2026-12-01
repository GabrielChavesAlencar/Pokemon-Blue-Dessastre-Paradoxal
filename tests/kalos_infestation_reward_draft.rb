# Predicate/one-time storage regression for the detached QA reward adapter.
# This test does not replace any code in the separate Game.exe proof.
require "tmpdir"
require_relative "../qa/kalos_r17_native/KalosInfestationRewardDraft"

module BlueKalosOpening
  def self.regional_state; @state; end
  def self.configure(state,flags); @state,@flags=state,flags; end
  def self.flags; @flags; end
end
module BlueRegions
  def self.local_achievements(state,region); state.fetch("awards").fetch(region,[]); end
end
module GameData
  module Item
    Entry=Struct.new(:move,:is_TM?)
    class << self; attr_accessor :entry; end
    def self.try_get(item)
      item==KalosInfestationRewardDraft::ITEM ? entry : nil
    end
  end
end
class KalosDraftPolicyTest
  prepend KalosInfestationRewardDraft
  attr_accessor :room
  attr_reader :received
  def initialize; @received=[]; end
  def infestation_reward(_flags); :original; end
  def pbReceiveItem(item)
    return false unless room
    @received << item
    true
  end
  def pbMessage(*); end
  def _INTL(message); message; end
end
def verify(ok)
  raise "Kalos draft policy failed" unless ok
end
Dir.mktmpdir do |temp|
  Dir.chdir(temp) do
    key=KalosInfestationRewardDraft::ITEM
    test=KalosDraftPolicyTest.new
    flags={"viola_defeated"=>true}
    BlueKalosOpening.configure({"current"=>"KALOS","awards"=>{"KALOS"=>["BUG"]}},flags)
    verify(test.infestation_reward(flags)==:original)
    Dir.mkdir("Data")
    File.write(KalosInfestationRewardDraft::READY_FILE,KalosInfestationRewardDraft::READY_VALUE)
    GameData::Item.entry=GameData::Item::Entry.new(:BULLDOZE,true)
    verify(test.infestation_reward(flags)==false)
    GameData::Item.entry=GameData::Item::Entry.new(:INFESTATION,true)
    verify(test.infestation_reward(flags.dup)==false)
    verify(test.infestation_reward(flags)==false && !flags.key?("viola_tm83_received"))
    test.room=true
    BlueKalosOpening.configure({"current"=>"KANTO","awards"=>{"KALOS"=>["BUG"]}},flags)
    verify(test.infestation_reward(flags)==false)
    BlueKalosOpening.configure({"current"=>"KALOS","awards"=>{}},flags)
    verify(test.infestation_reward(flags)==false)
    BlueKalosOpening.configure({"current"=>"KALOS","awards"=>{"KALOS"=>["BUG"]}},flags)
    verify(test.infestation_reward(flags)==true && flags["viola_tm83_received"]==true)
    verify(test.infestation_reward(flags)==false && test.received==[key])
  end
end
puts "KALOS_DRAFT_TM_POLICY:region/Bug/move/Bag guards, real IDs not loaded"
