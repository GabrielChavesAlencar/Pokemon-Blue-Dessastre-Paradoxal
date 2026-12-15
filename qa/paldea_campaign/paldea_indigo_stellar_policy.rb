# Rules for the 2D RPG Maker adaptation of the Indigo Disk finale.
module PaldeaIndigoStellarPolicy
  SHIELD=27
  TAIL=19
  REQUIRED_HITS=2
  PHASES=[
    {type: :NORMAL,ally: :carmine,health:SHIELD,threshold:nil}.freeze,
    {type: :PSYCHIC,ally:nil,health:SHIELD,threshold:nil}.freeze,
    {type: :WATER,ally: :kieran,health:SHIELD+TAIL,threshold:TAIL}.freeze
  ].freeze

  def self.plan(parts)
    return nil unless parts==PHASES.map { |s| [s[:type],s[:ally],SHIELD] }
    PHASES
  end

  def self.hp_segments(maximum)
    raise ArgumentError,"Invalid max HP" unless maximum.is_a?(Integer) && maximum>=100
    shield=(maximum*SHIELD/100.0).round
    tail=(maximum*TAIL/100.0).round
    [shield,shield,maximum-shield*2,tail].freeze
  end

  def self.run(parts,still_here:,party_able:,phase:)
    rows=plan(parts)
    return nil unless rows
    rows.each_with_index do |row,i|
      return nil unless still_here.call && party_able.call
      outcome=phase.call(i,row)
      return nil unless still_here.call
      return 2 if [2,5].include?(outcome)
      return nil unless outcome==1
    end
    1
  end

  def self.hit(before,qualifies)
    return before unless qualifies && before<REQUIRED_HITS
    before+1
  end

  def self.shield_factor(terastallized)
    terastallized ? 0.75 : 0.25
  end

  # Selection is a guaranteed post-victory capture, but the bag and collection
  # are native and no receipt may be issued without a successful storage write.
  def self.catch_with_ball(bag,ball,pokemon,ball_valid:,store:,recorded:)
    return nil unless ball && ball_valid.call(ball) && bag.quantity(ball)>=1
    return nil unless bag.remove(ball,1)
    pokemon.poke_ball=ball
    begin
      if store.call(pokemon)==true && recorded.call(pokemon)
        return pokemon.personalID
      end
    ensure
      bag.add(ball,1) unless recorded.call(pokemon)
    end
    nil
  end
end
