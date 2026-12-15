require "ostruct"
require "minitest/autorun"
module PaldeaIndigoUnderdepths
  module P
    def self.champion?(g,b); g.member && b==:disk; end
  end
  def self.barrier_open?(k,g); k==:paradox && g.paradox; end
end
BLUE_PALDEA_E09_SWIM={water:[[325,43],[325,42],[326,42]],
  approaches:[[[325,44],[325,43]],[[327,42],[326,42]]]}.freeze
require_relative "paldea_indigo_e09_swim"
S=PaldeaIndigoE09Swim
class TestE09SwimContract < Minitest::Test
  def test_signed_facets_require_exact_facing_and_both_progress_receipts
    grid=Class.new(Hash) { def [](x,y,z); super([x,y,z]); end }.new(0)
    m=OpenStruct.new(map_id:8057,data:grid)
    def m.valid?(x,y); x.between?(0,600) && y.between?(0,60); end
    BLUE_PALDEA_E09_SWIM[:water].each {|x,y| m.data[[x,y,0]]=387}
    m.data[[328,42,0]]=387
    g=OpenStruct.new(member:true,paradox:true)
    h=OpenStruct.new(x:325,y:44,direction:8)
    args={global:g,bag: :disk,earned:true,free:true}
    assert S.allowed?(m,h,[325,43],**args)
    refute S.allowed?(m,h,[325,42],**args)
    refute S.controlled?(m,[328,42])
    refute S.allowed?(m,h,[325,43],**args.merge(earned:false))
    refute S.allowed?(m,h,[325,43],**args.merge(free:false))
    refute S.allowed?(m,h,[325,43],**args.merge(bag:nil))
    g.paradox=false
    refute S.allowed?(m,h,[325,43],**args)
    g.paradox=true
    h.direction=6
    refute S.allowed?(m,h,[325,43],**args)
    h=OpenStruct.new(x:327,y:42,direction:4)
    assert S.allowed?(m,h,[326,42],**args)
    m.map_id=8083
    refute S.allowed?(m,h,[326,42],**args)
  end
end
