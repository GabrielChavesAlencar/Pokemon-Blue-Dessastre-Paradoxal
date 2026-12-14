# First Galar badge chain, source only. The exact stadium pages, battle hooks,
# regulated route doors, money, bag and installers are mounted separately.
module BlueGalarFirstThreeGyms
  KEY=:@blue_galar_first_three_badges_v1
  ORDER=[:milo,:nessa,:kabu].freeze
  TRAINERS={
    milo:[:BLUE_GALAR_MILO,"Milo",0],
    nessa:[:BLUE_GALAR_NESSA,"Nessa",0],
    kabu:[:BLUE_GALAR_KABU,"Kabu",0]
  }.transform_values(&:freeze).freeze
  TEAMS={
    milo:[[:GOSSIFLEUR,19,0],[:ELDEGOSS,20,0]],
    nessa:[[:GOLDEEN,22,0],[:ARROKUDA,23,0],[:DREDNAW,24,0]],
    kabu:[[:NINETALES,25,0],[:ARCANINE,25,0],[:CENTISKORCH,27,0]]
  }.transform_values{|team|team.map(&:freeze).freeze}.freeze
  BADGES={milo: :GALAR_GRASS_BADGE,nessa: :GALAR_WATER_BADGE,kabu: :GALAR_FIRE_BADGE}.freeze
  REWARDS={milo: :BLUE_GALAR_TM10_MAGICAL_LEAF,nessa: :BLUE_GALAR_TM36_WHIRLPOOL,
           kabu: :BLUE_GALAR_TM38_WILL_O_WISP}.freeze
  KABU_ACTORS={litwick: :LITWICK,vulpix: :VULPIX,sizzlipede: :SIZZLIPEDE}.freeze

  def self.attach(owner:,prereq:,witness:)
    return nil unless [owner,prereq,witness].all?{|v|v.is_a?(Proc)}
    Controller.new(owner,prereq,witness)
  end

  class Controller
    def initialize(owner,prereq,witness)
      @owner,@prereq,@witness=owner,prereq,witness
    end

    def badge?(gym)
      id=current
      row=id && state(id)
      ORDER.include?(gym) && row && row[:badges].include?(gym)
    end

    def mission?(gym)
      id=current
      row=id&&state(id)
      ORDER.include?(gym)&&row&&row[:missions].include?(gym)
    end

    def won?(gym)
      id=current
      row=id&&state(id)
      ORDER.include?(gym)&&row&&row[:wins].include?(gym)
    end

    # Mission completion and genuine leader victory are different receipts.
    def reward?(gym)
      id=current
      row=id&&state(id)
      ORDER.include?(gym)&&row&&row[:tms].include?(gym)
    end

    # A stock loss does not consume a completed mission or award a badge.
    def observe(kind,gym,proof)
      id=current
      row=id && state(id)
      idx=ORDER.index(gym)
      return false unless row && idx && proof.is_a?(Hash) &&
        id[2,2]==proof.values_at(:owner,:starter) &&
        row[:badges].first(idx)==ORDER.first(idx) &&
        @prereq.call(gym,id)==true && @witness.call(kind,gym,proof,id)==true &&
        current==id && state(id)==row
      case kind
      when :mission
        return false if row[:missions].include?(gym) || proof[:complete]!=true || !metric?(gym,proof)
        update(id,row,missions:(row[:missions]+[gym]).freeze)
      when :battle
        return false unless row[:missions].include?(gym) && !row[:wins].include?(gym) &&
          proof[:result]==1 && proof[:trainer]==TRAINERS.fetch(gym) && proof[:roster]==TEAMS.fetch(gym)
        update(id,row,wins:(row[:wins]+[gym]).freeze)
      when :badge
        return false unless row[:wins].include?(gym) && !row[:badges].include?(gym) &&
          proof[:received]==BADGES.fetch(gym)
        update(id,row,badges:(row[:badges]+[gym]).freeze)
      when :tm_reward
        return false unless row[:badges].include?(gym) && !row[:tms].include?(gym) &&
          proof[:received]==REWARDS.fetch(gym)
        update(id,row,tms:(row[:tms]+[gym]).sort.freeze)
      else
        false
      end
    end

    private
    def current
      id=@owner.call
      return nil unless id.is_a?(Array)&&id.size==4 && id[0] && id[1] &&
        $PokemonGlobal.equal?(id[0])&&$player.equal?(id[1])&&$player.id==id[2]&&id[3].is_a?(Integer)
      id
    end

    def state(id)
      seed={schema:1,owner:id[2],starter:id[3],missions:[].freeze,wins:[].freeze,badges:[].freeze,tms:[].freeze}.freeze
      return seed unless id[0].instance_variable_defined?(KEY)
      row=id[0].instance_variable_get(KEY)
      return nil unless row.is_a?(Hash) && row.keys.sort==seed.keys.sort &&
        row.values_at(:schema,:owner,:starter)==seed.values_at(:schema,:owner,:starter)
      a,b,c,d=row.values_at(:missions,:wins,:badges,:tms)
      return nil unless [a,b,c,d].all?{|l|l.is_a?(Array)&&l.uniq==l&&(l-ORDER).empty?} &&
        [a,b,c].all?{|l|ORDER.first(l.length)==l} && (b-a).empty? && (c-b).empty? && (d-c).empty?
      row
    end

    def update(id,base,**change)
      return false unless current==id && state(id)==base
      id[0].instance_variable_set(KEY,base.merge(change).freeze)
      true
    end

    def metric?(gym,proof)
      case gym
      when :milo
        passes=proof[:passes]
        return false unless passes.is_a?(Array)&&passes.length==4
        canonical=passes.first
        canonical.is_a?(Array) && canonical.length==20 && canonical.uniq.length==20 &&
          canonical.all?{|id|id.is_a?(Integer)&&id>0} &&
          passes.all?{|group|group.is_a?(Array)&&group.all?{|id|id.is_a?(Integer)}&&group.sort==canonical.sort}
      when :nessa
        proof[:lighthouse_contact]==true && proof[:exact_circuit_solved]==true
      when :kabu
        steps=proof[:captures_and_player_knockouts]
        return false unless steps.is_a?(Array) && steps.length.between?(3,5)
        valid=steps.all?{|row|row.is_a?(Array) && row.length==4 && KABU_ACTORS.key?(row[0]) &&
            KABU_ACTORS.fetch(row[0])==row[1] && [:captured,:player_ko].include?(row[2])}
        valid && steps.map{|row|row[3]}==(1..steps.length).to_a &&
          steps[0...-1].sum{|row|row[2]==:captured ? 2 : 1}<5 &&
          steps.sum{|row|row[2]==:captured ? 2 : 1}>=5
      else
        false
      end
    end
  end
  private_constant :Controller
end
