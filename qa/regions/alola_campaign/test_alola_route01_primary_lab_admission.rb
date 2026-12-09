# frozen_string_literal: true
require_relative "alola_route01_primary_lab_admission"

lab=BlueAlolaPrimaryLabAdmission
f=lab::F
cases=0
f::EDITIONS.product(f::PARTNER.keys).each do |edition,starter|
  journey={"owner"=>"player/#{edition}/#{starter}","edition"=>edition}
  win=journey.merge("starter"=>starter,"key"=>f::MATCH,"stage"=>"won")
  reward=win.merge("stage"=>"ring_delivered")
  inputs={journey:journey,victory:win,reward:reward,inventory:{lab::Z_POWER_RING=>1, POKEBALL:5}}
  raise "owned festival and ring did not authorize admission" unless lab.allowed?(**inputs)
  [
    {victory:nil},
    {victory:win.merge("key"=>"alola:usum:route_01:first_hau")},
    {victory:win.merge("stage"=>"lost")},
    {reward:nil},
    {reward:reward.merge("owner"=>"other-player")},
    {journey:journey.merge("edition"=>(f::EDITIONS-[edition]).first)},
    {inventory:{ZRING:1}},
    {inventory:{lab::Z_POWER_RING=>2}},
    {inventory:{lab::Z_POWER_RING=>1,f::STONE=>1}}
  ].each do |wrong|
    raise "the lab accepted unauthorized admission" if lab.allowed?(**inputs.merge(wrong))
  end
  cases+=1
end
puts "ALOLA_PRIMARY_LAB_ADMISSION_SOURCE_OK cases=#{cases} rejects=#{cases*9} transfers=0"
