# Authored Route 1 encounter tables and local event contract.
# Values are species shares conditional on an encounter; not a new per-step rate.
# These published Sword/Shield tables are backed by the independently pinned
# species/levels ledger. The native scheduler, repel and stock mode stay in charge.
module BlueGalarRoute1EncounterSource
  MAP_ID=7011
  HIDDEN=[[:SKWOVET,40,2,5],[:BLIPBUG,30,2,5],[:CATERPIE,15,2,5],
          [:GRUBBIN,10,2,5],[:HOOTHOOT,5,2,5]].map(&:freeze).freeze
  VISIBLE=[[:SKWOVET,50,3,6],[:ROOKIDEE,30,3,6],[:WOOLOO,15,3,6],[:NICKIT,5,3,6]].map(&:freeze).freeze
  def self.bind(art_sha:,grass:,owner:,ready:,authenticate:,terrain:)
    return nil unless art_sha.is_a?(String)&&art_sha.match?(/\A[a-f0-9]{64}\z/)&&grass.is_a?(Array)&&
      grass.length==42&&grass.uniq.length==42&&grass.all?{|xy|point?(xy)&&xy[0]<30&&xy[1]<26}&&
      [owner,ready,authenticate,terrain].all?{|v|v.is_a?(Proc)}
    Contract.new(art_sha.dup.freeze,grass.map{|xy|xy.dup.freeze}.freeze,
                 owner,ready,authenticate,terrain)
  end
  def self.point?(xy)
    xy.is_a?(Array)&&xy.length==2&&xy.all?{|v|v.is_a?(Integer)&&v>=0}
  end

  def self.pick(method,rng)
    row=case method
    when :hidden then HIDDEN
    when :visible then VISIBLE
    else return nil
    end
    return nil unless rng.respond_to?(:rand)
    ticket=rng.rand(100)
    return nil unless ticket.is_a?(Integer)&&ticket.between?(0,99)
    row.each do |species,weight,lo,hi|
      if ticket<weight
        span=hi-lo+1
        n=rng.rand(span)
        return nil unless n.is_a?(Integer)&&n.between?(0,span-1)
        return [species,lo+n].freeze
      end
      ticket-=weight
    end
    nil
  end

  class Contract
    def initialize(sha,grass,owner,ready,verify,terrain)
      @sha,@grass,@owner,@ready,@verify,@terrain=sha,grass,owner,ready,verify,terrain
      @hidden=nil
      @visible=nil
    end

    # Only consume a real adjacent committed step flagged by the stock
    # scheduler: handling turn-in-place or invoking the callback twice has no effect.
    def hidden_step(receipt,rng)
      old,new=receipt.is_a?(Hash) ? receipt.values_at(:from,:to) : [nil,nil]
      return nil unless BlueGalarRoute1EncounterSource.point?(old)&&BlueGalarRoute1EncounterSource.point?(new)&&
        (old[0]-new[0]).abs+(old[1]-new[1]).abs==1 && receipt[:stock_rate_selected]==true &&
        receipt[:stock_repel_allowed]==true && receipt[:native_step].is_a?(Integer) &&
        base?(:hidden_step,receipt,new) && at_player?(new)
      stamp=[$game_map,$player,receipt[:native_step]]
      if @hidden && @hidden[0].equal?(stamp[0]) && @hidden[1].equal?(stamp[1]) &&
          stamp[2]<=@hidden[2]
        return nil
      end
      @hidden=stamp.freeze
      BlueGalarRoute1EncounterSource.pick(:hidden,rng)
    end

    # Presentation is separate from hidden encounters and cannot start a fight.
    # The exact mounted scene binds this transient specimen to a visible actor.
    def visible_offer(receipt,rng)
      return nil unless receipt.is_a?(Hash)
      xy=receipt[:at]
      return nil if @visible || receipt[:stock_visible_candidate]!=true ||
        !receipt[:actor_id].is_a?(Integer) || receipt[:actor_id]<=0 || !base?(:visible_actor,receipt,xy)
      picked=BlueGalarRoute1EncounterSource.pick(:visible,rng)
      return nil unless picked
      @visible={map:$game_map,player:$player,at:xy.dup.freeze,
                actor:receipt[:actor_id],species:picked[0],level:picked[1]}.freeze
    end

    def visible_touch(ticket,receipt)
      return nil unless @visible && @visible.equal?(ticket) && ticket[:map].equal?($game_map) &&
        ticket[:player].equal?($player) && receipt.is_a?(Hash) &&
        receipt[:actor_id]==ticket[:actor] && base?(:visible_contact,receipt,ticket[:at])
      @visible=nil
      [ticket[:species],ticket[:level]].freeze
    end

    def clear_visible(ticket)
      return false unless @visible && @visible.equal?(ticket)
      @visible=nil
      true
    end

    private
    def at_player?(xy)
      $game_player && [$game_player.x,$game_player.y]==xy
    end

    def base?(action,receipt,xy)
      who=@owner.call
      who && $PokemonGlobal && $player && $game_map && $game_map.map_id==MAP_ID &&
        @grass.include?(xy) && @terrain.call($game_map,xy)==:TallGrass &&
        @ready.call($PokemonGlobal,$player,who)==true &&
        @verify.call(action,receipt,who,@sha,$game_map)==true
    end
  end
  private_constant :Contract
end
