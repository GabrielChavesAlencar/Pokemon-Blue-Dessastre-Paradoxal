# A Galar-only recovery adapter for the currently authenticated first-Weald
# wild battle. Leave stock pbStartOver responsible for healing and transfer.
module BlueGalarWealdNativeRecovery
  extend self
  MID=7022
  HOME=[7021,7,7,2].freeze
  KEYS=[:pokecenterMapId,:pokecenterX,:pokecenterY,:pokecenterDirection].freeze

  def bind!(verified_home:)
    raise ArgumentError,"invalid/repeated authored Galar recovery preflight" if @verified_home || !verified_home.is_a?(Proc)
    @verified_home=verified_home
    PokemonGlobalMetadata.prepend(ExactStockCenterView)
    Object.prepend(ScopedStartOver)
  end

  def with_safe_home(interpreter,context)
    return :unsafe_home unless @verified_home && @verified_home.call==true && !@active &&
      contact?(interpreter,context)
    scope={interpreter:interpreter,identity:context,observed:false}
    @active=scope
    result=yield
    return :unsafe_home if [2,5].include?(result) && !scope[:observed]
    result
  ensure
    @active=nil if scope && @active.equal?(scope)
  end

  def contact?(interpreter,context)
    owner,meta,temp,starter,mon=*context
    return false unless owner.equal?($player) && meta.equal?($PokemonGlobal) && temp.equal?($game_temp) &&
      $game_map && $game_map.map_id==MID && $game_system.map_interpreter.equal?(interpreter) &&
      interpreter.running? && starter[:owner_id]==owner.id && starter[:personal_id]==mon.personalID &&
      mon.owner.id==owner.id && owner.party.include?(mon) &&
      BlueRegions.snapshot&.fetch("current",nil)=="GALAR" &&
      BlueGalarApprovedOpening.starter_receipt==starter
    front=interpreter.get_self
    return false unless front && front.trigger==1 && [$game_player.x,$game_player.y]==[front.x,front.y]
    BlueGalarWealdBattleRuntime::E.any?{|key,data|key!=:fog && front.id==data[0] && front.name==data[1] &&
                                                  [front.x,front.y]==data[2] && $game_map.events[front.id].equal?(front)}
  end

  def recovery_scope; @active; end
  def safe_home?; @verified_home && @verified_home.call==true; end
  def arrived?
    safe_home? && $game_map && [$game_map.map_id,$game_player.x,$game_player.y,$game_player.direction]==HOME &&
      BlueRegions.snapshot&.fetch("current",nil)=="GALAR"
  end

  def center_view(meta,index,caller_name)
    scope=@native_center_view
    return nil unless scope && caller_name=="pbStartOver" && scope[:identity][1].equal?(meta)
    HOME[index]
  end

  def expose_stock_center(scope)
    raise "nested scoped stock center view" if @native_center_view
    @native_center_view=scope
    yield
  ensure
    @native_center_view=nil if @native_center_view.equal?(scope)
  end

  # Only stock pbStartOver's own reads see the temporary exact destination;
  # no writes to PokemonGlobal, PlayerMetadata or the saved healing point.
  module ExactStockCenterView
    def pokecenterMapId
      BlueGalarWealdNativeRecovery.center_view(self,0,caller_locations(1,1).first.base_label) || super
    end
    def pokecenterX
      BlueGalarWealdNativeRecovery.center_view(self,1,caller_locations(1,1).first.base_label) || super
    end
    def pokecenterY
      BlueGalarWealdNativeRecovery.center_view(self,2,caller_locations(1,1).first.base_label) || super
    end
    def pokecenterDirection
      BlueGalarWealdNativeRecovery.center_view(self,3,caller_locations(1,1).first.base_label) || super
    end
  end

  module ScopedStartOver
    def pbStartOver(*args)
      bound=BlueGalarWealdNativeRecovery
      scope=bound.recovery_scope
      return super unless scope
      raise "unverified stock Galar blackout, refusing foreign fallback" unless !scope[:observed] && bound.safe_home? &&
        bound.contact?(scope[:interpreter],scope[:identity])
      owner,meta,temp,starter,mon=*scope[:identity]
      before=bound::KEYS.map{|key|meta.public_send(key)}
      starts=$stats.blacked_out_count
      output=bound.expose_stock_center(scope){super}
      raise "native blackout changed permanent last-center fields" unless
        before==bound::KEYS.map{|key|meta.public_send(key)}
      raise "stock Galar blackout did not reach its exact authenticated room" unless bound.arrived? &&
        owner.equal?($player) && meta.equal?($PokemonGlobal) && temp.equal?($game_temp) &&
        mon.owner.id==owner.id && mon.able? && BlueGalarApprovedOpening.starter_receipt==starter &&
        $stats.blacked_out_count==starts+1
      scope[:observed]=true
      output
    end
    private :pbStartOver
  end
end
