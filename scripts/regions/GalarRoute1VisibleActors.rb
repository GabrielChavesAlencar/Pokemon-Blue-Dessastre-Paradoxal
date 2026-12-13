# Route 1 visible actor layer. Keeps sprite callbacks and visible Pokémon
# distinct from the five story pages and stock Land/Repel scheduler.
module BlueGalarRoute1VisibleActors
  MAP=7011

  def self.bind(authored:,owner:,spawn_gate:,publish:,erase:,battle:)
    return nil unless authored&&[owner,spawn_gate,publish,erase,battle].all?{|cb|cb.is_a?(Proc)}
    Layer.new(authored,owner,spawn_gate,publish,erase,battle)
  end

  class Layer
    def initialize(authored,owner,spawn_gate,publish,erase,battle)
      @source,@owner,@spawn_gate,@publish,@erase,@battle=authored,owner,spawn_gate,publish,erase,battle
    end

    def tick(receipt,rng)
      scope=current
      if @actor && (!scope||@actor[:scope]!=scope)
        release(@actor)
        return false
      end
      return false unless scope && !@actor && receipt.is_a?(Hash) &&
        receipt[:event_set_preserved]==true &&
        @spawn_gate.call(:stock_equivalent_spawn,receipt,scope)==true
      signed=receipt.merge(stock_visible_candidate:true).freeze
      token=@source.visible_offer(signed,rng)
      return false unless token
      native=@publish.call(token,scope)
      unless native && current==scope && @spawn_gate.call(:actor_really_visible,native,token)==true
        @source.clear_visible(token)
        @erase.call(native,scope) if native
        return false
      end
      @actor={scope:scope,token:token,native:native}.freeze
      true
    end

    def contact(receipt)
      row=@actor
      scope=current
      return false unless row && scope && scope==row[:scope] &&
        receipt.is_a?(Hash)&&receipt[:native_actor].equal?(row[:native])&&
        [$game_player.x,$game_player.y]==row[:token][:at] &&
        @spawn_gate.call(:natural_contact,receipt,row)==true &&
        @spawn_gate.call(:stock_visible_repel_ok,receipt,row)==true
      chosen=@source.visible_touch(row[:token],receipt)
      return false unless chosen && release(row,clear_source:false)
      return false unless current==scope
      # The host starts the ordinary native WildBattle with the verified
      # actor encounter; this layer cannot catch or add a species.
      @battle.call(chosen,scope,receipt)==true
    end

    def leave
      @actor ? release(@actor) : true
    end

    private
    def current
      who=@owner.call
      return nil unless who.is_a?(Array)&&who.size==4&&who[0]&&who[1]&&
        who[0].equal?($PokemonGlobal)&&who[1].equal?($player)&&who[2]==$player.id&&
        $game_map&&$game_map.map_id==MAP&&$game_player
      [*who,$game_map,$game_player].freeze
    end
    def release(row,clear_source:true)
      return false unless @actor.equal?(row)
      # Never stash the runtime actor in Game_Map.events, a save or a story
      # registry. Only this pinned scene's visual host may remove its own actor.
      return false unless @erase.call(row[:native],row[:scope])==true
      @actor=nil
      @source.clear_visible(row[:token]) if clear_source
      true
    end
  end
  private_constant :Layer
end
