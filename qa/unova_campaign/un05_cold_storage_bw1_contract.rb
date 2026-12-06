# Local BW1 Cold Storage parties; ordering of equivalent recruit positions is authored.
module BlueUnovaColdStorageBW1
  WATCHOG=[:WATCHOG,23,0,:ILLUMINATE,%i[CRUNCH HYPNOSIS CONFUSERAY SUPERFANG].freeze].freeze
  PARTIES={
    sandile_guard:[[:SANDILE,23,0,:INTIMIDATE,%i[SANDTOMB ASSURANCE MUDSLAP EMBARGO].freeze].freeze,WATCHOG].freeze,
    trubbish_guard:[[:TRUBBISH,24,1,:STENCH,%i[DOUBLESLAP SLUDGE STOCKPILE SWALLOW].freeze].freeze].freeze,
    liepard_guard:[[:LIEPARD,24,1,:LIMBER,%i[FURYSWIPES PURSUIT TORMENT FAKEOUT].freeze].freeze].freeze,
    scraggy_guard:[WATCHOG,[:SCRAGGY,23,0,:SHEDSKIN,%i[HEADBUTT SWAGGER BRICKBREAK PAYBACK].freeze].freeze].freeze
  }.freeze
  def self.record(previous,name,region:,container_found:,victory:)
    return previous unless region==:UNOVA && container_found.equal?(true) && victory.equal?(true) &&
                           PARTIES.key?(name) && !previous.include?(name)
    previous+[name]
  end
  def self.clay_arrival?(player_wins,partner_report:)
    partner_report.equal?(true) && player_wins.sort==PARTIES.keys.sort
  end
end
