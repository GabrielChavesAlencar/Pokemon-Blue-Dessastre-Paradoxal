# Verified first-three gym badge/MT contacts. No trainer, event or save is
# installed on require. The caller owns the signed arena/desk and badge ledger.
module BlueGalarFirstGymRewardDesk
  MOVES={milo: :MAGICALLEAF,nessa: :WHIRLPOOL,kabu: :WILLOWISP}.freeze
  def self.bind(owner:,badges:,signed_contact:,bag:,catalog:)
    return nil unless defined?(BlueGalarFirstThreeGyms)&&
      [owner,signed_contact,bag,catalog].all?{|p|p.is_a?(Proc)}&&
      badges.respond_to?(:badge?)&&badges.respond_to?(:reward?)&&badges.respond_to?(:observe)
    Desk.new(owner,badges,signed_contact,bag,catalog)
  end
  class Desk
    def initialize(owner,badges,contact,bag,catalog)
      @owner,@badges,@contact,@bag,@catalog=owner,badges,contact,bag,catalog
    end
    def claim!(gym,i)
      return :busy if @ticket
      who=current
      return :closed unless who&&valid?(gym,i,who)&&@badges.badge?(gym)==true
      return :already_claimed if @badges.reward?(gym)==true
      item=BlueGalarFirstThreeGyms::REWARDS.fetch(gym)
      machine=@catalog.call(item)
      return :closed unless machine&&[machine.id,machine.move,machine.field_use,machine.consumable]==[item,MOVES.fetch(gym),3,false]
      # Decades' generic TM36 is not Galar's Whirlpool. Never teach/wrap it.
      if gym==:nessa
        other=@catalog.call(:TM36)
        return :closed unless other&&[other.id,other.move,other.field_use]==[:TM36,:SLUDGEBOMB,5]
      end
      b=@bag.call(who)
      return :retry unless b&&[:quantity,:add_all,:remove_all].all?{|f|b.respond_to?(f)}
      base=b.quantity(item)
      return :retry unless base.is_a?(Integer)&&base>=0
      proof={owner:who[2],starter:who[3],received:item,map:$game_map.map_id,stamp:Object.new}.freeze
      @ticket=[gym,proof,who,i].freeze
      inserted=base.zero?
      if inserted
        accepted=b.add_all(item,1)
        quantity=b.quantity(item)
        if accepted!=true||quantity!=1
          undo(b,item,base)
          return :retry
        end
      end
      unless valid?(gym,i,who)&&@badges.observe(:tm_reward,gym,proof)==true
        undo(b,item,base) if inserted
        return :retry
      end
      inserted ? :granted : :already_owned
    ensure
      @ticket=nil if proof&&@ticket&&@ticket[1].equal?(proof)
    end
    def witness?(kind,gym,proof,id)
      c=@ticket
      !!(kind==:tm_reward&&c&&c[0]==gym&&c[1].equal?(proof)&&c[2]==id&&valid?(gym,c[3],id))
    end
    private
    def current
      o=@owner.call
      return nil unless o.is_a?(Array)&&o.size==4&&o[0]&&o[1]&&o[0].equal?($PokemonGlobal)&&o[1].equal?($player)&&
        $player.id==o[2]&&o[3].is_a?(Integer)
      o.dup.freeze
    end
    def valid?(gym,i,who)
      MOVES.key?(gym)&&i&&$game_system&&$game_map&&$game_system.map_interpreter.equal?(i)&&i.running?&&
        current==who&&@contact.call(gym,i,who)==true&&current==who
    end
    def undo(b,item,base)
      d=b.quantity(item)-base
      b.remove_all(item,d) if d>0
      raise "the rejected gym reward did not restore the bag" unless b.quantity(item)==base
    end
  end
  private_constant :Desk
end
