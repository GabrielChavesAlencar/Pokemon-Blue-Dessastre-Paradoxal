require_relative "un06_chargestone_plasma_inventory"
m=BlueUnovaChargestonePlasmaInventory
parties=m::TEAMS.values
raise "wrong BW1 groups" unless parties.map(&:size)==[3,1,2,3,2,1,2] &&
  parties.flatten(1).all? { |s,l,g,a,k,ms| s.is_a?(Symbol) && [26,27,28].include?(l) &&
    [0,1].include?(g) && a.is_a?(Symbol) && k.nil? && ms.uniq.size==4 }
raise "two distinct orders were collapsed" unless m::TEAMS[:watchog_lead].reverse==m::TEAMS[:sandile_lead]
puts "UNOVA_UN06_CHARGESTONE_B1F_PLASMA_INVENTORY_SOURCE_ONLY available_teams=7 pokemon_slots=14 required_order_verified=false moves_and_abilities_referenced=true native_tested=false"
