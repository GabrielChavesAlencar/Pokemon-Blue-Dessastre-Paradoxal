# Inventory of available B1F BW1 teams; not a required-victory list or a floor script.
module BlueUnovaChargestonePlasmaInventory
  TEAMS={
    mixed_men:[[:SANDILE,26,0,nil],[:SCRAGGY,26,0,nil],[:WATCHOG,26,0,nil]],
    lone_scraggy:[[:SCRAGGY,28,0,nil]],
    pair_women:[[:TRUBBISH,27,1,nil],[:LIEPARD,27,1,nil]],
    trubbish_trio:[[:TRUBBISH,26,1,nil],[:TRUBBISH,26,1,nil],[:TRUBBISH,26,1,nil]],
    watchog_lead:[[:WATCHOG,27,0,nil],[:SANDILE,27,0,nil]],
    lone_liepard:[[:LIEPARD,28,1,nil]],
    sandile_lead:[[:SANDILE,27,0,nil],[:WATCHOG,27,0,nil]]
  }.transform_values { |party| party.map(&:freeze).freeze }.freeze
end
