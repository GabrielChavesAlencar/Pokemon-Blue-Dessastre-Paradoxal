# frozen_string_literal: true
require_relative "alola_route01_primary_rotom_dex"

dex=BlueAlolaPrimaryRotomDex
lab=dex::ADMIT
f=lab::F
cases=0
rejected=0
f::EDITIONS.product(f::PARTNER.keys).each do |edition,starter|
  journey={"owner"=>"player/#{edition}/#{starter}","edition"=>edition,"trainer"=>37}.freeze
  win={"owner"=>journey["owner"],"edition"=>edition,"starter"=>starter,"key"=>f::MATCH,"stage"=>"won"}.freeze
  reward=win.merge("stage"=>"ring_delivered").freeze
  bag={lab::Z_POWER_RING=>1,POKEBALL:5}.freeze
  state={journey:journey,victory:win,reward:reward,inventory:bag,trainer_id:37,native_dex:true}.freeze
  raise "pre-upgrade checkpoint" if dex.upgraded?(current:nil,**state)
  result,receipt=dex.interact(kukui_owned:true,current:nil,**state)
  raise "valid Kukui upgrade not recorded" unless result==:upgraded && receipt["key"]==dex::KEY
  loaded=Marshal.load(Marshal.dump(receipt))
  result,same=dex.interact(kukui_owned:true,current:loaded,**state)
  raise "repeated upgrade changed checkpoint" unless result==:already_upgraded && same.equal?(loaded) &&
    dex.upgraded?(current:loaded,**state)
  other=loaded.merge("trainer"=>38)
  result,same=dex.interact(kukui_owned:true,current:other,**state)
  raise "foreign checkpoint overwritten" unless result==:invalid_prior && same.equal?(other) &&
    !dex.upgraded?(current:other,**state)
  [
    [{},false],
    [{trainer_id:38},true],
    [{native_dex:false},true],
    [{native_dex:1},true],
    [{victory:nil},true],
    [{reward:reward.merge("edition"=>"SUN")},true],
    [{inventory:{ZRING:1}},true],
    [{inventory:{lab::Z_POWER_RING=>2}},true],
    [{journey:journey.merge("owner"=>"different-save")},true]
  ].each do |change,owned|
    result,no_receipt=dex.interact(kukui_owned:owned,current:nil,**state.merge(change))
    raise "unauthorized upgrade" unless result==:unavailable && no_receipt.nil?
    rejected+=1
  end
  cases+=1
end
puts "ALOLA_PRIMARY_ROTOM_DEX_SOURCE_OK cases=#{cases} rejects=#{rejected} native_lab_actor=false school_open=false"
