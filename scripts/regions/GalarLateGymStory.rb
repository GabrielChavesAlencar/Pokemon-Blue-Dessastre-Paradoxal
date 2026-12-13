# Circhester, Spikemuth and Raihan signed mission progression.
# No battle is called from this ledger and no global settings are modified.
module BlueGalarLateGymStory
  KEY=:@blue_galar_late_gym_story_v1
  ORDER=[:circhester,:piers,:raihan].freeze
  EDITION={sword: :gordie,shield: :melony}.freeze
  VENUE={circhester:7008,piers:7009,raihan:7005}.freeze
  TRACK={
    gordie:[:BLUE_GALAR_GORDIE,"Gordie",0,:GALAR_ROCK_BADGE,:BLUE_GALAR_TM48_ROCK_TOMB],
    melony:[:BLUE_GALAR_MELONY,"Melony",0,:GALAR_ICE_BADGE,:BLUE_GALAR_TM27_ICY_WIND],
    piers:[:BLUE_GALAR_PIERS,"Piers",0,:GALAR_DARK_BADGE,:BLUE_GALAR_TM85_SNARL],
    raihan:[:BLUE_GALAR_RAIHAN,"Raihan",0,:GALAR_DRAGON_BADGE,:BLUE_GALAR_TM99_BREAKING_SWIPE]
  }.transform_values(&:freeze).freeze
  TEAMS={
    gordie:[[:BARBARACLE,40,0],[:SHUCKLE,40,0],[:STONJOURNER,41,0],[:COALOSSAL,42,0]],
    melony:[[:FROSMOTH,40,0],[:DARMANITAN,40,2],[:EISCUE,41,0],[:LAPRAS,42,0]],
    piers:[[:SCRAFTY,44,0],[:MALAMAR,45,0],[:SKUNTANK,45,0],[:OBSTAGOON,46,0]],
    raihan:[[:GIGALITH,46,0],[:FLYGON,47,0],[:SANDACONDA,46,0],[:DURALUDON,48,0]]
  }.transform_values{|row|row.map(&:freeze).freeze}.freeze

  def self.bind(owner:,edition:,opal_badge:,marnie_win:,witness:)
    return nil unless EDITION.key?(edition) && [owner,opal_badge,marnie_win,witness].all?{|m|m.is_a?(Proc)}
    Story.new(owner,edition,opal_badge,marnie_win,witness)
  end

  class Story
    def initialize(owner,edition,opal,marnie,witness)
      @owner,@edition,@opal,@marnie,@witness=owner,edition,opal,marnie,witness
    end
    def observe(kind,gym,receipt)
      who=current
      row=who && read(who)
      i=ORDER.index(gym)
      return false unless row && i && row[:badges].first(i)==ORDER.first(i) &&
        (gym!=:piers||@marnie.call(who[0])==true) &&
        receipt.is_a?(Hash) && receipt.values_at(:owner,:starter)==who[2,2] &&
        receipt[:venue]==VENUE.fetch(gym) && @witness.call(kind,gym,receipt,who)==true &&
        current==who && read(who)==row
      actor=gym==:circhester ? EDITION.fetch(@edition) : gym
      type,name,variant,badge,tm=TRACK.fetch(actor)
      case kind
      when :mission
        return false if row[:missions].include?(gym) || !mission?(gym,receipt)
        write(who,row,missions:(row[:missions]+[gym]).freeze)
      when :leader
        return false unless row[:missions].include?(gym) && !row[:won].include?(gym) &&
          receipt[:real_battle]==true && receipt[:result]==1 && receipt[:trainer]==[type,name,variant] &&
          receipt[:roster]==TEAMS.fetch(actor) &&
          (gym!=:piers||receipt[:no_dynamax_both_sides]==true) &&
          (gym!=:raihan||receipt[:real_double]==true)
        write(who,row,won:(row[:won]+[gym]).freeze)
      when :badge
        return false unless row[:won].include?(gym) && !row[:badges].include?(gym) && receipt[:awarded]==badge
        write(who,row,badges:(row[:badges]+[gym]).freeze)
      when :post_circhester_dinner
        return false unless gym==:circhester && row[:badges].include?(:circhester) &&
          row[:after_circhester]==0 && receipt[:sonia_and_hop_scene]==true
        write(who,row,after_circhester:1)
      when :post_circhester_hop
        return false unless gym==:circhester && row[:after_circhester]==1 && receipt[:hero_bath_hop]==true &&
          receipt[:real_battle]==true && receipt[:result]==1
        write(who,row,after_circhester:2)
      when :tm
        return false unless row[:badges].include?(gym) && !row[:tms].include?(gym) && receipt[:awarded]==tm
        write(who,row,tms:(row[:tms]+[gym]).sort.freeze)
      else
        false
      end
    end
    def battle_rules(gym,receipt)
      who=current
      row=who && read(who)
      return nil unless row && ORDER.include?(gym) && row[:missions].include?(gym) &&
        !row[:won].include?(gym) && receipt.is_a?(Hash) && receipt.values_at(:owner,:starter)==who[2,2] &&
        receipt[:venue]==VENUE.fetch(gym) && @witness.call(:accept_battle,gym,receipt,who)==true
      return ["noDynamax",:All].freeze if gym==:piers
      return ["2v2"].freeze if gym==:raihan
      [].freeze
    end
    def circhester_done?
      who=current
      row=who && read(who)
      row && row[:after_circhester]==2
    end
    def final_route_allowed?
      who=current
      who && read(who)&.fetch(:badges)==ORDER
    end
    private
    def current
      who=@owner.call
      return nil unless who.is_a?(Array)&&who.length==4&&who[0]&&who[1]&&
        who[0].equal?($PokemonGlobal)&&who[1].equal?($player)&&$player.id==who[2]&&
        who[3].is_a?(Integer)&&@opal.call(who[0])==true
      who
    end
    def read(who)
      base={schema:1,owner:who[2],starter:who[3],edition:@edition,missions:[].freeze,won:[].freeze,
            badges:[].freeze,tms:[].freeze,after_circhester:0}.freeze
      return base unless who[0].instance_variable_defined?(KEY)
      row=who[0].instance_variable_get(KEY)
      return nil unless row.is_a?(Hash)&&row.keys.sort==base.keys.sort &&
        row.values_at(:schema,:owner,:starter,:edition)==base.values_at(:schema,:owner,:starter,:edition)
      a,b,c,d=row.values_at(:missions,:won,:badges,:tms)
      return nil unless [a,b,c,d].all?{|ar|ar.is_a?(Array)&&ar==ar.uniq&&(ar-ORDER).empty?} &&
        [a,b,c].all?{|ar|ar==ORDER.first(ar.length)}&&(b-a).empty?&&(c-b).empty?&&(d-c).empty? &&
        [0,1,2].include?(row[:after_circhester]) && (row[:after_circhester]==0 || c.include?(:circhester))
      row
    end
    def write(who,row,**delta)
      return false unless current==who && read(who)==row
      who[0].instance_variable_set(KEY,row.merge(delta).freeze)
      true
    end
    def mission?(gym,row)
      case gym
      when :circhester
        row[:native_trap_room_variant]==@edition && row[:real_courses]==[1,2,3]
      when :piers
        row[:native_blockers_cleared]==true && row[:side_entrance_witness]==true
      when :raihan
        row[:vault_three_real_duos]==[:sebastian,:camilla,:aria]
      else
        false
      end
    end
  end
  private_constant :Story
end
