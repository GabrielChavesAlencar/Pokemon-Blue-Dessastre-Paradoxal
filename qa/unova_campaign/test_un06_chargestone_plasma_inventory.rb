require_relative "un06_chargestone_plasma_inventory"
m=BlueUnovaChargestonePlasmaInventory
parties=m::TEAMS.values
raise "wrong BW1 Plasma teams" unless parties.map(&:size)==[3,1,2,3,2,1,2] &&
  parties.flatten(1).all? { |s,lv,g,item| s.is_a?(Symbol) && [26,27,28].include?(lv) &&
    [0,1].include?(g) && item.nil? }
raise "distinct orders of the two pairs were collapsed" unless
  m::TEAMS[:watchog_lead].reverse==m::TEAMS[:sandile_lead]
puts "UNOVA_UN06_CHARGESTONE_B1F_PLASMA_INVENTORY_SOURCE_ONLY available_teams=7 pokemon_slots=14 required_order_verified=false nature_moves_abilities_verified=false native_tested=false"
