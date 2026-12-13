require_relative "../scripts/regions/GalarRegionalTaxi"
# Deliberately no scene installation or stock coordinates in this fixture.
taxi=BlueGalarRegionalTaxi
def c(ok)
  raise "Dormant taxi source fixture failed" unless ok
end
c(!taxi.active)
c(!taxi.configure!(cohort:"d"*64,stops:{},owner:nil,entitlement:nil,
                    source_contact:nil,verify_visit:nil,verify_map:nil))
c(!taxi.active)
c(taxi::MAP.values.sort==[7001,7002])
c(taxi::PAIR.values.sort==[[:motostoke,:wedgehurst],[:wedgehurst,:motostoke]])
puts "MAPID_GALAR_G02_SIGNED_TAXI_SOURCE_ONLY_OK native=false installer=false"
