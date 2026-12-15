# Original Sword/Shield Route 8 pickups. Read-only until native placement is sealed.
# Reference: https://bulbapedia.bulbagarden.net/wiki/Galar_Route_8#Items
# Retail play-through: https://www.youtube.com/watch?v=BRWtsgzgO-E
module BlueGalarRoute8Items
  MAP = 7018
  MACHINES = {
    BLUE_GALAR_TM43_BRICK_BREAK: [43,:BRICKBREAK,:TM43,:VOLTSWITCH].freeze,
    BLUE_GALAR_TM96_SMART_STRIKE: [96,:SMARTSTRIKE,:TM96,:STRENGTH].freeze
  }.freeze
  # Region, discovery, inventory key, original quantity, identifying landmark.
  PICKUPS = {
    southeast_ledge: [:scrub,:visible,:SHINYSTONE,1,:southeast_ledge],
    eastern_stairs: [:scrub,:hidden,:XDEFENSE,3,:top_of_first_stairs],
    trainer_tips_ledge: [:scrub,:visible,:BLUE_GALAR_TM96_SMART_STRIKE,1,:ledge_north_of_trainer_tips],
    ladder_lane: [:scrub,:visible,:HYPERPOTION,3,:between_east_ladders],
    mid_ramps: [:scrub,:hidden,:ELIXIR,1,:between_two_mid_ramps],
    above_mid_ramp: [:scrub,:visible,:LUXURYBALL,3,:middle_ramp_ledge],
    below_falinks: [:scrub,:hidden,:PIXIEPLATE,1,:alcove_below_first_falinks_hole],
    west_indent: [:scrub,:visible,:MAXREVIVE,1,:west_indent],
    northwestern_rock: [:scrub,:hidden,:BIGNUGGET,1,:before_northwest_rock],
    northeastern_alcove: [:scrub,:visible,:KINGSROCK,1,:northeast_alcove],
    between_falinks: [:scrub,:hidden,:NUGGET,1,:between_northeast_falinks_holes],
    northwest_lane: [:scrub,:visible,:BLUE_GALAR_TM43_BRICK_BREAK,1,:northwest_narrow_lane],
    campsite_path: [:scrub,:visible,:TERRAINEXTENDER,1,:path_east_of_camp],
    west_snow_grass: [:frost,:hidden,:STARPIECE,2,:western_patch_of_snow_grass]
  }.transform_values(&:freeze).freeze
  def self.lookup(map:, zone:, approach:, key:)
    return nil unless map==MAP
    q=PICKUPS[key]
    return nil unless q&&q[0]==zone&&q[1]==approach
    {inventory_key:q[2],quantity:q[3],landmark:q[4],position:nil,active:false}.freeze
  end
end
