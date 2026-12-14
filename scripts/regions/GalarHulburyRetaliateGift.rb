# Galar's reusable Sonia gift, deliberately separate from stock TM79/Dark Pulse.
module BlueGalarHulburyRetaliateGift
  ITEM=:BLUE_GALAR_TM79_RETALIATE
  KEY=:@blue_galar_hulbury_retaliate_gift_v1
  def self.bind(owner:,ready:,verify_contact:,bag:,catalog:)
    return nil unless [owner,ready,verify_contact,bag,catalog].all?{|p|p.is_a?(Proc)}
    Reward.new(owner,ready,verify_contact,bag,catalog)
  end
  class Reward
    def initialize(owner,ready,verify,bag,catalog)
      @owner,@ready,@verify,@bag,@catalog=owner,ready,verify,bag,catalog
    end
    def claim!(receipt)
      return :busy if @giving
      who=live
      return :closed unless who&&receipt.is_a?(Hash)&&receipt.frozen?&&$game_map&&
        receipt.values_at(:map,:role,:owner,:starter)==[$game_map.map_id,:captains_table,who[2],who[3]]&&
        still_valid?(receipt,who)&&exact_machine?
      mark={schema:1,owner:who[2],starter:who[3],reward:ITEM}.freeze
      meta=who.first
      if meta.instance_variable_defined?(KEY)
        return meta.instance_variable_get(KEY)==mark ? :already_claimed : :closed
      end
      bag=@bag.call(who)
      return :retry unless bag&&[:quantity,:add_all,:remove_all].all?{|m|bag.respond_to?(m)}
      token=Object.new
      @giving=token
      base=bag.quantity(ITEM)
      return :retry unless base.is_a?(Integer)&&base>=0
      if base>0
        return :retry unless still_valid?(receipt,who)
        meta.instance_variable_set(KEY,mark)
        return :already_owned
      end
      accepted=bag.add_all(ITEM,1)
      added=bag.quantity(ITEM)-base
      if accepted!=true||added!=1||!still_valid?(receipt,who)||meta.instance_variable_defined?(KEY)
        bag.remove_all(ITEM,added) if added>0
        raise "failed Retaliate gift changed bag contents" unless bag.quantity(ITEM)==base
        return :retry
      end
      meta.instance_variable_set(KEY,mark)
      :granted
    ensure
      @giving=nil if token&&@giving.equal?(token)
    end
    private
    def live
      who=@owner.call
      return nil unless who.is_a?(Array)&&who.size==4&&who[0]&&who[1]&&who[0].equal?($PokemonGlobal)&&
        who[1].equal?($player)&&who[2].is_a?(Integer)&&who[2]==$player.id&&who[3].is_a?(Integer)
      who.dup.freeze
    end
    def still_valid?(receipt,who)
      live==who&&@ready.call(who)==true&&@verify.call(receipt,who)==true&&live==who
    end
    def exact_machine?
      a=@catalog.call(ITEM)
      b=@catalog.call(:TM79)
      a&&b&&[a.id,a.move,a.field_use,a.consumable]==[ITEM,:RETALIATE,3,false]&&
        [b.id,b.move,b.field_use]==[:TM79,:DARKPULSE,5]&&a.pocket==b.pocket
    end
  end
  private_constant :Reward
end
