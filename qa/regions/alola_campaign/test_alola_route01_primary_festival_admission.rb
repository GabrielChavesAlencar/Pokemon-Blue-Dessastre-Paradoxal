# frozen_string_literal: true
require_relative "alola_route01_primary_festival_admission"

a=BlueAlolaPrimaryFestivalAdmission
f=a::F
def yes(value, why)
  raise why unless value
end

cases=0
f::EDITIONS.product(f::PARTNER.keys).each do |edition,starter|
  common={"owner"=>"owned/#{edition}/#{starter}","edition"=>edition,"starter"=>starter}
  hau=common.merge("key"=>a::FIRST_HAU,"outcome"=>"win")
  report=common.merge("key"=>a::HANDOFF,"stage"=>"reported").freeze
  reopened=Marshal.load(Marshal.dump(report))
  inventory={f::STONE=>1,POKEBALL:5}
  fields={journey:common,hau:hau,report:reopened,presented_report:reopened,inventory:inventory}
  gate=a.build(**fields)
  yes(gate && gate.stage==:reported && gate.roster[0][0,2]==[:PICHU,6], "valid persisted report did not admit festival")

  early=reopened.merge("stage"=>"received")
  wrong_owner=reopened.merge("owner"=>"foreign")
  stale_journey=common.merge("edition"=>(f::EDITIONS-[edition])[0])
  [
    {presented_report:report},
    {report:early,presented_report:early},
    {report:wrong_owner,presented_report:wrong_owner},
    {hau:hau.merge("outcome"=>"loss")},
    {hau:hau.merge("key"=>f::MATCH)},
    {hau:hau.merge("starter"=>(f::PARTNER.keys-[starter])[0])},
    {journey:stale_journey},
    {inventory:{POKEBALL:5}},
    {inventory:inventory.merge(f::STONE=>2)},
    {inventory:inventory.merge(f::RING=>1)}
  ].each { |wrong| yes(!a.build(**fields.merge(wrong)), "unauthorized festival admission") }
  yes(inventory=={f::STONE=>1,POKEBALL:5} && reopened==report, "admission changed inventory or report")
  cases+=1
end
puts "ALOLA_PRIMARY_FESTIVAL_ADMISSION_SOURCE_OK cases=#{cases} rejects=#{cases*10} installed=false"
