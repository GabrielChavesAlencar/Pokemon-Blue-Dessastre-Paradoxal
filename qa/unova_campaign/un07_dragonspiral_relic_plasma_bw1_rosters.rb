# Published BW1 pre-League battle tables. Optional vs mandatory and positions are separate.
module BlueUnovaUN07PlasmaBW1
  MOVES={
    watch:%i[SUPERFANG AFTERYOU PSYCHUP HYPERFANG], cat34:%i[FAKEOUT HONECLAWS ASSURANCE SLASH],
    cat33:%i[TORMENT FAKEOUT HONECLAWS ASSURANCE], scrag34:%i[PAYBACK CHIPAWAY HIGHJUMPKICK SCARYFACE],
    scrag32:%i[BRICKBREAK PAYBACK CHIPAWAY HIGHJUMPKICK], krok:%i[EMBARGO SWAGGER CRUNCH DIG],
    krok36:%i[SWAGGER CRUNCH DIG SCARYFACE], trash33:%i[STOCKPILE SWALLOW TAKEDOWN SLUDGEBOMB],
    trash34:%i[SWALLOW TAKEDOWN SLUDGEBOMB CLEARSMOG],
    garbo:%i[SWALLOW BODYSLAM SLUDGEBOMB CLEARSMOG]
  }.transform_values(&:freeze).freeze

  def self.row(species,level,gender,ability,sequence)
    [species,level,gender,ability,nil,MOVES.fetch(sequence)].freeze
  end
  def self.watch(l); row(:WATCHOG,l,0,:ILLUMINATE,:watch); end
  def self.cat(l,m=:cat34); row(:LIEPARD,l,1,:LIMBER,m); end
  def self.scrag(l,m=:scrag34); row(:SCRAGGY,l,0,:SHEDSKIN,m); end
  def self.krok(l,m=:krok); row(:KROKOROK,l,0,:INTIMIDATE,m); end
  def self.trash(l,m=:trash34); row(:TRUBBISH,l,1,:STENCH,m); end

  TOWER={
    f4_watch:[watch(34)],f4_cat:[cat(34)],f4_scrag:[scrag(34)],
    f4_two_cats:[cat(33,:cat33),cat(33,:cat33)],f4_three:[watch(32),krok(32),scrag(32,:scrag32)],
    f6_watch_krok:[watch(33),krok(33)],f6_krok:[krok(34)],
    f6_trash_cat:[trash(33,:trash33),cat(33,:cat33)],f6_watch:[watch(34)]
  }.transform_values(&:freeze).freeze

  RELIC={
    b1_three:[watch(34),krok(34),krok(34)],b2_pair:[scrag(35),watch(35)],
    b2_garbo:[row(:GARBODOR,36,1,:STENCH,:garbo)],
    b3_krok:[krok(36,:krok36)],b3_three:[cat(34),trash(34),trash(34)],
    b4_watch_scrag:[watch(35),scrag(35)],b4_trash_cat:[trash(35),cat(35)]
  }.transform_values(&:freeze).freeze
end

if ENV["BLUE_QA_UN07_PLASMA"]=="1"
  require "json"
  t=BlueUnovaUN07PlasmaBW1
  raise "wrong early Plasma counts" unless t::TOWER.size==9 && t::RELIC.size==7 &&
    t::TOWER.values.sum(&:length)==14 && t::RELIC.values.sum(&:length)==14
  raise "unexpected item, move count, or postgame level" unless [t::TOWER,t::RELIC].flat_map(&:values).flatten(1).all? {
    |row| row[1].between?(32,36) && row[4].nil? && row[5].size==4
  }
  puts "UNOVA_UN07_DRAGONSPIRAL_RELIC_PLASMA_BW1_ROSTERS_SOURCE_ONLY "+JSON.generate({
    tower:t::TOWER,relic:t::RELIC,optional_vs_mandatory_confirmed:false,
    engine_tested:false,encounters_mounted:0,published:false})
end
