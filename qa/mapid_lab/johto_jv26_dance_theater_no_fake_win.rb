# Detached proof of the literal boolean win assumption; no event interpreter.
require "tmpdir"
require File.expand_path(ARGV.fetch(0))
source = File.binread(ARGV.fetch(1))
old = 'return false unless TrainerBattle.start(DANCE_ROCKET_TYPE, "Rocket", 0) == true'
new = 'return false unless true.equal?(TrainerBattle.start(DANCE_ROCKET_TYPE, "Rocket", 0))'
raise "expected exact JV23 theater guard" unless source.scan(old).size == 1

# SHA pin validated below. Only this QA copy changes; no project or game file.
require "digest"
pinned = Digest::SHA1.hexdigest("blob #{source.bytesize}\0" + source)
raise "not the pinned project-owned handler" unless pinned == "61fca0b0882024a231372737fbc38c6e8c05c577"
eval(source.sub(old, new), TOPLEVEL_BINDING, "(in-memory candidate of pinned JV23)", 1)

class FakeVictory
  def ==(x); x.equal?(true); end
end
class World
  attr_accessor :blue_regions
end
module TrainerBattle
  class << self
    attr_accessor :value, :calls
  end
  self.calls = []
  def self.start(*args)
    raise "wrong opponent lookup" unless args == [:BLUE_JOHTO_DANCE_ROCKET, "Rocket", 0]
    self.calls << args
    value
  end
end
module GameData
  module Item
    def self.try_get(id)
      return nil unless id == :HM03
      Struct.new(:move, :field_use).new(:SURF, 4)
    end
  end
end
$received = []
def _INTL(str); str; end
def pbMessage(str); end
def pbReceiveItem(id); $received << id; true; end
def check(p); raise "detached contract disagreement" unless p; end

Dir.mktmpdir("jv26-disposable-proof-") do |scratch|
  Dir.chdir(scratch) do
    $PokemonGlobal = World.new
    f = {"ecruteak_visited"=>true}
    $PokemonGlobal.blue_regions={"version"=>1,"current"=>"JOHTO","johto_pilot"=>f}
    TrainerBattle.value = true
    check(!BlueJohtoEcruteak.dance_theater_rocket && TrainerBattle.calls.empty?)
    check(!BlueJohtoEcruteak.surf_reward && $received.empty?)
    # Bypass file I/O only in this isolated test object. A production marker
    # is never written and this class is discarded at process exit.
    def BlueJohtoEcruteak.marker?(_p, _v); true; end
    invalid=[nil,false,0,1,:won,"true",FakeVictory.new]
    invalid.each do |result|
      TrainerBattle.value=result
      check(!BlueJohtoEcruteak.dance_theater_rocket && !f.key?("dance_theater_rocket_defeated"))
      check(!BlueJohtoEcruteak.surf_reward && $received.empty?)
    end
    TrainerBattle.value=true
    check(BlueJohtoEcruteak.dance_theater_rocket && f["dance_theater_rocket_defeated"]==true)
    check(!BlueJohtoEcruteak.dance_theater_rocket && TrainerBattle.calls.size==invalid.size+1)
    check(BlueJohtoEcruteak.surf_reward && $received==[:HM03])
    check(!BlueJohtoEcruteak.surf_reward && $received==[:HM03] && Dir.children(".").empty?)
    puts "JOHTO_JV26_STRICT_WIN_ADAPTER_QA_OK fake_outcomes_rejected=#{invalid.size} positive=1 one_reward=1 marker_files=0"
  end
end
