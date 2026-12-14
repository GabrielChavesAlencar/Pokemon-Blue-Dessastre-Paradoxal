# Galar Mine 2 and the second Motostoke visit. Separate from the first
# Budew Drop stay before the opening ceremony. No synthetic battles or warps.
# https://marriland.com/sword-shield/walkthrough/fire-badge/galar-mine-no-2/
# https://marriland.com/sword-shield/walkthrough/fire-badge/motostoke-2nd-visit/
module BlueGalarMine2Story
  KEY=:@blue_galar_mine2_second_visit_v1
  FIXED={hulbury:7004,mine:7027,outskirts:7028,motostoke:7002}.freeze
  BEDE=[[:SOLOSIS,:base,21],[:GOTHITA,:base,22],[:HATENNA,:base,23],[:PONYTA,:galarian,22]].map(&:freeze).freeze
  YELL=[
    [[:LINOONE,:galarian,22],[:PANCHAM,:base,21]],
    [[:THIEVUL,:base,21],[:LIEPARD,:base,22]]
  ].map{|r|r.map(&:freeze).freeze}.freeze
  HOP_STARTERS={GROOKEY: :DRIZZILE,SCORBUNNY: :THWACKEY,SOBBLE: :RABOOT}.freeze
  def self.hop_party(starter)
    s=HOP_STARTERS[starter]
    s&&[[:WOOLOO,22],[:CORVISQUIRE,21],[s,24]].map(&:freeze).freeze
  end
  MARNIE=[[:CROAGUNK,:base,24],[:SCRAGGY,:base,24],[:MORPEKO,:full_belly,26]].map(&:freeze).freeze
  ORDER=[
    [:entered,:mine,:native_arrival],
    [:bede,:mine,:real_trainer_win],
    [:yell,:mine,:real_double_win],
    [:kabu,:mine,:completed_scene],
    [:outskirts,:outskirts,:native_arrival],
    [:motostoke,:motostoke,:native_arrival],
    [:marnie,:hotel,:real_trainer_win],
    [:second_rest,:hotel,:native_sleep],
    [:morning,:hotel,:completed_scene]
  ].map(&:freeze).freeze
  def self.bind(owner:,roles:,water_badge:,verify:,initial_species:)
    return nil unless [owner,water_badge,verify,initial_species].all?{|f|f.is_a?(Proc)}&&
      roles.is_a?(Hash)&&roles.keys.sort==(FIXED.keys+[:hotel]).sort&&
      FIXED.all?{|k,v| roles[k]==v}&&roles[:hotel].is_a?(Integer)&&
      roles[:hotel].between?(7000,7999)&&roles.values.uniq.size==roles.size
    Story.new(owner,roles.dup.freeze,water_badge,verify,initial_species)
  end

  class Story
    def initialize(owner,roles,badge,verify,initial)
      @owner,@roles,@badge,@verify,@initial=owner,roles,badge,verify,initial
    end
    def next_event
      own=identity
      r=own&&read(own)
      r&&ORDER[r[:next]]&.first
    end
    def travel_permitted?(route,r)
      o=identity
      row=o&&read(o)
      return false unless row
      keys={
        hulbury_to_mine:[:hulbury,:mine,0],mine_to_hulbury:[:mine,:hulbury,1],
        mine_to_outskirts:[:mine,:outskirts,4],outskirts_to_mine:[:outskirts,:mine,5],
        outskirts_to_motostoke:[:outskirts,:motostoke,5],
        motostoke_to_outskirts:[:motostoke,:outskirts,6]
      }
      entry=keys[route]
      return false unless entry
      from,to,min=entry
      row[:next]>=min && signed?(route,from,r,o) && r[:to]==@roles[to]&&
        r[:native_contact]==true&&r[:kind]==:physical_door
    end
    def observe(key,r)
      own=identity
      row=own&&read(own)
      expected=row&&ORDER[row[:next]]
      return false unless expected&&key==expected[0]&&signed?(key,expected[1],r,own)&&
        r[:kind]==expected[2]&&specific?(key,r,own)&&identity==own&&read(own)==row
      own[0].instance_variable_set(KEY,row.merge(next:row[:next]+1).freeze)
      true
    end
    def kabu_mission_open?
      own=identity
      row=own&&read(own)
      !!(row&&row[:next]==ORDER.size)
    end
    private
    def specific?(key,r,own)
      case key
      when :entered then r[:from]==@roles[:hulbury]&&r[:via]==:hulbury_to_mine&&r[:arrival_checked]==true
      when :bede then r[:opponent]==:mine2_bede&&r[:roster]==BEDE&&r[:result]==1&&r[:real_battle]==true
      when :yell then r[:opponents]==[:mine2_yell_a,:mine2_yell_b]&&r[:foes]==YELL&&r[:result]==1&&
        r[:ally]==:hop&&r[:battle_size]==[2,2]&&r[:ally_slots_distinct]==true&&
        r[:ally_party_owner]!=own[2]&&r[:ally_party_owner].is_a?(Integer)&&
        exact_hop?(r,own)
      when :kabu then r[:speaker]==:kabu&&r[:contact]==:mine2_south_training&&r[:completed]==true
      when :outskirts then r[:from]==@roles[:mine]&&r[:via]==:mine_to_outskirts&&r[:arrival_checked]==true
      when :motostoke then r[:from]==@roles[:outskirts]&&r[:via]==:outskirts_to_motostoke&&r[:arrival_checked]==true
      when :marnie then r[:opponent]==:second_budew_marnie&&r[:roster]==MARNIE&&r[:real_battle]==true&&r[:result]==1
      when :second_rest then r[:visit]==:after_mine2&&r[:real_heal]==true&&r[:first_ceremony_stay]==false
      when :morning then r[:speaker]==:marnie&&r[:visit]==:after_mine2&&r[:kabu_card_registered]==true&&
        r[:burn_heals_offered]==2&&r[:completed]==true
      else false
      end
    end
    def exact_hop?(r,own)
      initial=@initial.call(own)
      expected=BlueGalarMine2Story.hop_party(initial)
      !!(expected&&r[:player_initial_species]==initial&&r[:ally_party]==expected&&
        r[:ally_species]==expected.map(&:first))
    end
    def signed?(key,role,r,o)
      r.is_a?(Hash)&&$game_map&&r[:map]==@roles[role]&&$game_map.map_id==r[:map]&&
        r.values_at(:owner,:starter)==o[2,2]&&@verify.call(key,r,o,@roles)==true
    end
    def identity
      o=@owner.call
      return nil unless $PokemonGlobal&&$player&&o.is_a?(Array)&&o.size==4&&
        o[0].equal?($PokemonGlobal)&&o[1].equal?($player)&&o[2]==$player.id&&o[3].is_a?(Integer)&&
        @badge.call(o)==true
      o.dup.freeze
    end
    def read(o)
      base={schema:1,owner:o[2],starter:o[3],next:0}.freeze
      return base unless o[0].instance_variable_defined?(KEY)
      r=o[0].instance_variable_get(KEY)
      return nil unless r.is_a?(Hash)&&r.keys.sort==base.keys.sort&&
        r.values_at(:schema,:owner,:starter)==base.values_at(:schema,:owner,:starter)&&
        r[:next].is_a?(Integer)&&r[:next].between?(0,ORDER.size)
      r
    end
  end
  private_constant :Story
end
