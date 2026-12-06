module BlueUnovaCasteliaContract
  PATH=%i[gym_intro prime_pier plasma_gate_battle hideout_munna_return iris_yache].freeze
  RAID=[[:SANDILE,17,0,:INTIMIDATE,%i[SANDATTACK TORMENT SANDTOMB ASSURANCE].freeze].freeze,
        [:SANDILE,17,0,:INTIMIDATE,%i[SANDATTACK TORMENT SANDTOMB ASSURANCE].freeze].freeze].freeze
  BURGH=[
    [:WHIRLIPEDE,21,0,:POISONPOINT,%i[POISONTAIL STRUGGLEBUG PURSUIT SCREECH].freeze].freeze,
    [:DWEBBLE,21,0,:STURDY,%i[SMACKDOWN STRUGGLEBUG FEINTATTACK SANDATTACK].freeze].freeze,
    [:LEAVANNY,23,0,:SWARM,%i[RAZORLEAF STRUGGLEBUG STRINGSHOT PROTECT].freeze].freeze
  ].freeze
  SEWADDLE=%i[TACKLE STRINGSHOT BUGBITE RAZORLEAF].freeze
  VENIPEDE=%i[SCREECH PURSUIT PROTECT POISONTAIL].freeze
  HARLEQUINS={
    jack: [[:SEWADDLE,20,:SWARM,SEWADDLE].freeze,[:VENIPEDE,20,:POISONPOINT,VENIPEDE].freeze].freeze,
    kerry: [[:SEWADDLE,20,:SWARM,%i[RAZORLEAF BUGBITE STRINGSHOT TACKLE].freeze].freeze,
            [:DWEBBLE,20,:STURDY,%i[FURYCUTTER ROCKBLAST FEINTATTACK ROCKPOLISH].freeze].freeze].freeze,
    rick: [[:SEWADDLE,21,:SWARM,SEWADDLE].freeze].freeze,
    louis: [[:VENIPEDE,20,:POISONPOINT,VENIPEDE].freeze,[:SEWADDLE,20,:SWARM,SEWADDLE].freeze].freeze
  }.freeze
  REWARDS={iris: :YACHEBERRY,hideout_floor: :SMOKEBALL,burgh_badge:"INSECT".freeze,
           bw1_tm_label: "TM76".freeze,burgh_move: :STRUGGLEBUG}.freeze
  def self.story_step(cursor,action,region:,restitution:,succeeded:)
    raise ArgumentError,"invalid story cursor" unless cursor.is_a?(Integer) && (0..PATH.size).cover?(cursor)
    return cursor unless region==:UNOVA && restitution.equal?(true) && succeeded.equal?(true) &&
                         cursor<PATH.size && PATH[cursor]==action
    cursor+1
  end
  def self.gym_access?(cursor)
    cursor==PATH.size
  end
  def self.press(bits,index,side,cursor:,region:)
    return bits unless region==:UNOVA && gym_access?(cursor) &&
                       index.is_a?(Integer) && (0...6).cover?(index) && [:left,:right].include?(side)
    bits | (1 << (2*index+(side==:right ? 1 : 0)))
  end
  def self.gates_open(bits)
    (0...6).select { |index| ((bits >> (2*index)) & 3)==3 }
  end
end
