# Mount point for real-step Route 1 visible encounters. The final build
# supplies the signed ownership/story and stock-approved spawn candidate policy.
module BlueGalarRoute1VisibleRuntime
  def self.bind(source:,owner:,spawn_policy:,sheet_for:,rng:)
    return nil unless source && [owner,spawn_policy,sheet_for].all?{|fn|fn.is_a?(Proc)} &&
      rng.respond_to?(:rand)
    rt=Runtime.new(owner,spawn_policy,rng)
    visual=BlueGalarRoute1SpriteHost.bind(scene_for:->(map){
      $scene.spriteset(map.map_id) if $scene.is_a?(Scene_Map)
    },sheet_for:sheet_for)
    return nil unless visual
    battle=BlueGalarRoute1VisibleBattle.bind(step_for:->(r){rt.step_for(r)})
    layer=BlueGalarRoute1VisibleActors.bind(authored:source,owner:owner,
      spawn_gate:->(phase,a,b){rt.gate(phase,a,b)},
      publish:->(r,s){visual.publish(r,s)},erase:->(a,s){visual.erase(a,s)},
      battle:->(r,s,p){battle.battle(r,s,p)})
    return nil unless layer && battle
    rt.compose(layer,visual,battle)
    rt
  end

  class Runtime
    def initialize(owner,policy,rng)
      @owner,@policy,@rng=owner,policy,rng
    end
    def compose(layer,visual,battle)
      @layer,@visual,@battle=layer,visual,battle
    end
    def step_for(receipt)
      @step if @contact && @contact.equal?(receipt)
    end

    def step(s)
      return false if @step || !s.is_a?(Hash)||!s.frozen?||!s[:map].equal?($game_map)
      sid=@owner.call
      return false unless sid.is_a?(Array)&&sid[0].equal?(s[:meta])&&sid[1].equal?(s[:trainer])&&
        sid[1].equal?($player)&&sid[2]==$player.id&&s[:actor].equal?($game_player)
      @step=s
      @handled=false
      armed=true
      if @visible && !@visual.visible?(@visible[:native])
        clear!
      end
      if @visible && @visible[:at]==s[:to]
        @contact={actor_id:@visible[:id],native_actor:@visible[:native]}.freeze
        # A stock-denied encounter does not suppress the separate hidden
        # engine path. A consumed visible battle does suppress it for this step only.
        if @layer.contact(@contact)
          @visible=nil
          @handled=true
        end
      end
      @handled
    ensure
      if armed
        @contact=nil
        @step=nil
      end
    end

    # Invoked after the normal hidden path, never against a fresh battle or a
    # turn; policy comes from the signed installer composition. No new rate.
    def populate(s)
      return false if @step || @visible || !$game_temp || $game_temp.encounter_triggered ||
        $game_temp.in_battle || !$scene.is_a?(Scene_Map) ||
        !s[:map].equal?($game_map) || !s[:actor].equal?($game_player) ||
        !s[:trainer].equal?($player) || !s[:meta].equal?($PokemonGlobal)
      choice=@policy.call(:propose,s)
      return false unless choice.is_a?(Hash)&&choice.frozen?&&
        choice[:at]!=s[:to]&&BlueGalarRoute1EncounterSource.point?(choice[:at])&&
        choice[:actor_id].is_a?(Integer)&&choice[:actor_id]>0
      @request=choice
      @step=s
      armed=true
      @layer.tick(choice,@rng)
    ensure
      if armed
        @request=nil
        @step=nil
      end
    end

    def gate(phase,a,b)
      return false unless @step
      case phase
      when :stock_equivalent_spawn
        @request && a.equal?(@request) && @policy.call(:authenticate,@step,a)==true
      when :actor_really_visible
        return false unless @request && @visual.visible?(a) && a[:at]==@request[:at] &&
          b[:actor]==@request[:actor_id]&&@policy.call(:placed,@step,@request)==true
        @visible={native:a,at:a[:at],id:b[:actor]}.freeze
        true
      when :natural_contact
        @contact && a.equal?(@contact) && @visible && @visible[:native].equal?(b[:native]) &&
          @visual.visible?(b[:native]) && @step[:to]==b[:token][:at]
      when :stock_visible_repel_ok
        @contact && a.equal?(@contact) && @battle.prepare(a,b)
      else false
      end
    end

    # Source receipts may be produced only while this runtime is executing
    # its own verified offer or contact; remote/UI callers have no receipt path.
    def authentic_source_receipt?(phase,receipt)
      return false unless @step && receipt.is_a?(Hash)
      case phase
      when :visible_actor
        @request && receipt==@request.merge(stock_visible_candidate:true)
      when :visible_contact
        @contact && receipt.equal?(@contact)
      else false
      end
    end

    def map_entered(old_map_id)
      clear!
      @policy.call(:map_entered) if $game_map && $game_map.map_id==7011 && old_map_id!=7011
    end

    def clear!
      return false unless @layer && @layer.leave
      @visible=nil
      true
    end
  end
  private_constant :Runtime
end
