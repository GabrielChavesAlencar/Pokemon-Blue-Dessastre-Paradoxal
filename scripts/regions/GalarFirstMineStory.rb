# First Galar Mine story and a scoped reusable Escape Rope. Left dormant
# until the signed route/mine maps and native transfer witness are registered.
module BlueGalarFirstMineStory
  KEY=:@blue_galar_first_mine_v1
  ROUTE3=7013
  MINE=7026
  ROUTE4=7014
  MINE_ENTRY=[MINE,32,43,8].freeze
  ESCAPE_RETURN=[ROUTE3,19,1,2].freeze
  NORTH_ARRIVAL=[ROUTE4,35,34,8].freeze
  BEDE=[:BLUE_GALAR_MINE_BEDE,"Bede",0].freeze
  TEAM=[[:SOLOSIS,13,0],[:GOTHITA,15,0],[:HATENNA,16,0]].map(&:freeze).freeze
  ROPE_IDS=[:ESCAPEROPE,:BLUE_GALAR_ESCAPE_ROPE].freeze
  ROLES=[:route3_sonia,:first_mine_entry,:first_mine_bede,:first_mine_north,:escape_rope].freeze

  def self.configure!(pins:,rope_item:,verify:,starter:,hop_won:,travel:)
    given=[:route3,:mine,:route4].sort
    raise ArgumentError,"unverified first Galar Mine source" unless !@stage &&
      pins.is_a?(Hash) && pins.keys.sort==given &&
      pins.values.all?{|x|x.is_a?(String) && x.match?(/\A[a-f0-9]{64}\z/)} &&
      ROPE_IDS.include?(rope_item) && [verify,starter,hop_won,travel].all?{|x|x.is_a?(Proc)}
    @stage=Story.new(pins,rope_item,verify,starter,hop_won,travel)
  end

  def self.active
    @stage
  end

  class Story
    def initialize(pins,item,verify,starter,hop,travel)
      @pins=pins.transform_values{|x|x.dup.freeze}.freeze
      @item,@verify,@starter,@hop,@travel=item,verify,starter,hop,travel
    end

    # Factory scene and party heal are independent from reusable Rope delivery.
    # This roadside actor does not alter the stock Pokémon Center checkpoint.
    def sonia(receipt)
      return false if @sonia_busy
      entered=false
      owner=identity
      return false unless owner && exact?(:route3_sonia,receipt,owner)
      initial=read(owner)
      return false unless initial
      @sonia_busy=true
      entered=true
      if !initial[:sonia_healed]
        team=owner[1].party.dup.freeze
        return false if team.empty?
        pbMessage("Sonia: Está vendo aquela usina? A energia que ela produz abastece Galar.")
        return false unless identity==owner && read(owner)==initial && exact?(:route3_sonia,receipt,owner) &&
          same_team?(team,owner[1].party)
        team.each(&:heal)
        return false unless identity==owner && same_team?(team,owner[1].party) &&
          write(owner,initial,sonia_healed:true)
      end
      row=read(owner)
      return false unless row && row[:sonia_healed] && exact?(:route3_sonia,receipt,owner)
      return true if row[:rope]
      bag=$bag
      return true unless bag && GameData::Item.try_get(@item)
      return write(owner,row,rope:true) if bag.has?(@item)
      return true unless bag.add(@item)
      done=bag.equal?($bag) && identity==owner && exact?(:route3_sonia,receipt,owner) &&
        read(owner)==row && write(owner,row,rope:true)
      bag.remove(@item) unless done
      true
    ensure
      @sonia_busy=false if entered
    end

    def route3_owner
      who=identity
      who if who && $game_map && $game_map.map_id==ROUTE3 && read(who)
    end

    def same_team?(left,right)
      left.length==right.length && left.zip(right).all?{|a,b|a.equal?(b)}
    end

    # The host calls this only after the genuine normal entry transfer, not
    # when a failed Action or menu entry was merely announced.
    def record_mine_entry(receipt)
      who=identity
      return false unless who && exact?(:first_mine_entry,receipt,who) && receipt[:arrival]==MINE_ENTRY
      row=read(who)
      return false unless row
      return true if row[:mine_entered]
      write(who,row,mine_entered:true)
    end

    def record_bede(receipt)
      who=identity
      return false unless who && exact?(:first_mine_bede,receipt,who) &&
        receipt[:stock_result]==1 && receipt[:trainer]==BEDE && receipt[:roster]==TEAM &&
        receipt[:from_native_battle]==true
      row=read(who)
      return false unless row && row[:mine_entered] && !row[:bede]
      write(who,row,bede:true)
    end

    def north_allowed?(receipt)
      who=identity
      who && exact?(:first_mine_north,receipt,who) && receipt[:target]==NORTH_ARRIVAL &&
        read(who)&.fetch(:bede)==true
    end

    # Delegates to a signed native receiver. Never writes a global escape point
    # or sets player coordinates. Consumption is prohibited for this Galar gift.
    def rope_available?
      who=identity
      who&&$game_map&&$game_map.map_id==MINE&&$bag&&$bag.has?(@item)&&
        read(who)&.values_at(:rope,:mine_entered)==[true,true]
    end
    def use_rope(receipt)
      who=identity
      return false unless who && $game_map && $game_map.map_id==MINE && $bag && $bag.has?(@item) &&
        read(who)&.values_at(:rope,:mine_entered)==[true,true] && exact?(:escape_rope,receipt,who)
      @travel.call(receipt,ESCAPE_RETURN,who,@pins)==true
    end

    private
    def identity
      return nil unless $PokemonGlobal && $player && @hop.call($PokemonGlobal)==true
      raw=@starter.call($PokemonGlobal)
      return nil unless raw.is_a?(Hash) && raw[:owner_id]==$player.id && raw[:personal_id].is_a?(Integer)
      [$PokemonGlobal,$player,raw[:owner_id],raw[:personal_id]].freeze
    end

    def exact?(role,receipt,who)
      ROLES.include?(role) && receipt.is_a?(Hash) && receipt[:owner]==who[2] &&
        receipt[:starter]==who[3] && @verify.call(role,receipt,who,@pins)==true
    end

    def read(who)
      base={schema:1,owner:who[2],starter:who[3],sonia_healed:false,rope:false,mine_entered:false,bede:false}.freeze
      return base unless who[0].instance_variable_defined?(KEY)
      row=who[0].instance_variable_get(KEY)
      return nil unless row.is_a?(Hash) && row.keys.sort==base.keys.sort &&
        row.values_at(:schema,:owner,:starter)==base.values_at(:schema,:owner,:starter) &&
        [:sonia_healed,:rope,:mine_entered,:bede].all?{|k|row[k]==true||row[k]==false} &&
        (!row[:bede]||row[:mine_entered]) && (!row[:rope]||row[:sonia_healed])
      row
    end

    def write(who,row,**delta)
      return false unless identity==who && read(who)==row
      who[0].instance_variable_set(KEY,row.merge(delta).freeze)
      true
    end
  end
  private_constant :Story
end
