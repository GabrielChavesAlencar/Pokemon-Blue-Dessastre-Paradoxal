# The authored Land table uses Essentials v21.1's stock trigger chance.
# Built roles supply exact map and same-owner checks. This source starts
# nothing, overrides no shared provider and installs no observer on load.
module BlueGalarRoute1EncounterNativeBinding
  MAP=7011

  def self.configure!(pin:,verify_map:,owner_ready:,visible:nil)
    return false if @binding || !pin.is_a?(String)||!pin.match?(/\A[a-f0-9]{64}\z/)||
      ![verify_map,owner_ready].all?{|v|v.is_a?(Proc)}||!defined?(GameData::Encounter)||
      !defined?(BlueGalarRoute1EncounterSource) ||
      (visible && ![:step,:populate,:clear!].all?{|fn|visible.respond_to?(fn)})
    data=GameData::Encounter.get(MAP,0)
    return false unless table_matches?(data)
    @binding={pin:pin.dup.freeze,verify:verify_map,ready:owner_ready,visible:visible}.freeze
    true
  end

  def self.install!
    return false if !@binding || @mounted
    return false unless Object.private_method_defined?(:pbOnStepTaken) &&
       Object.private_method_defined?(:pbBattleOnStepTaken) && Object.private_method_defined?(:pbEncounter) &&
       defined?(Game_Player) && Game_Player.method_defined?(:update_event_triggering)
    return false if @binding[:visible] && !defined?(EventHandlers)
    if @binding[:visible]
      EventHandlers.add(:on_enter_map,:blue_galar_route1_visible_clear,proc{|old|
        v=@binding[:visible]
        v.respond_to?(:map_entered) ? v.map_entered(old) : v.clear!
      })
      EventHandlers.add(:on_map_or_spriteset_change,:blue_galar_route1_visible_reset,
        proc{|*_| @binding[:visible].clear!})
    end
    Object.prepend(StockStepGate)
    Game_Player.prepend(TurnWitness)
    @mounted=true
  end

  def self.table_matches?(data)
    return false unless data && data.map==MAP && data.version==0 &&
      data.types.keys==[:Land] && data.step_chances.keys==[:Land] &&
      data.step_chances[:Land]==GameData::EncounterType.get(:Land).trigger_chance
    expect=BlueGalarRoute1EncounterSource::HIDDEN.map{|species,weight,low,high|[weight,species,low,high]}
    data.types[:Land].sort==expect.sort
  end

  def self.route_active?
    b=@binding
    b && $game_map && $game_map.map_id==MAP && b[:verify].call($game_map,b[:pin])==true
  end

  def self.open_completed_update(player)
    return nil if @completed || !route_active? || !player.equal?($game_player) || !$PokemonGlobal ||
      !$game_temp || !$player || player.instance_variable_get(:@moved_this_frame)!=true ||
      player.instance_variable_get(:@bumping)==true || player.moving? || player.jumping? ||
      $PokemonGlobal.forced_movement? || player.move_route_forcing
    @completed={actor:player,map:$game_map,trainer:$player,meta:$PokemonGlobal,claimed:false,
      position:[player.x,player.y].freeze}
  end

  def self.close_completed_update(scope)
    @completed=nil if scope && @completed.equal?(scope)
  end

  def self.begin_step(actor,triggered)
    complete=@completed
    return nil if @frame || !complete || complete[:claimed] || triggered!=false ||
      !actor.equal?(complete[:actor]) || !actor.equal?($game_player) || !complete[:map].equal?($game_map) ||
      !complete[:trainer].equal?($player) || !complete[:meta].equal?($PokemonGlobal) ||
      [actor.x,actor.y]!=complete[:position]
    complete[:claimed]=true
    return nil unless route_active? && $game_player && $PokemonGlobal && $player && !$game_player.move_route_forcing
    a=[$game_player.instance_variable_get(:@move_initial_x),$game_player.instance_variable_get(:@move_initial_y)]
    b=[$game_player.x,$game_player.y]
    return nil unless a.all?{|n|n.is_a?(Integer)} && b.all?{|n|n.is_a?(Integer)} &&
      (a[0]-b[0]).abs+(a[1]-b[1]).abs==1
    ticket={map:$game_map,meta:$PokemonGlobal,actor:$game_player,trainer:$player,
            origin:a.freeze,position:b.freeze,used:false}
    @frame=ticket
    ticket
  end

  def self.close_step(ticket)
    @frame=nil if ticket && @frame.equal?(ticket)
  end

  def self.stock_step_allowed?
    f=@frame
    return false unless f && !turning? && !f[:used] && f[:map].equal?($game_map) && f[:meta].equal?($PokemonGlobal) &&
      f[:actor].equal?($game_player) && f[:trainer].equal?($player) &&
      [$game_player.x,$game_player.y]==f[:position] &&
      @binding[:ready].call(f[:meta],f[:trainer],f[:position])==true
    version=$PokemonGlobal.encounter_version
    return false unless version.is_a?(Integer)&&table_matches?(GameData::Encounter.get(MAP,version))
    tag=$game_map.terrain_tag(*f[:position])
    return false unless tag&&tag.id==:TallGrass&&tag.id_number==10&&tag.land_wild_encounters==true
    f[:used]=true
    true
  end

  def self.managed_map?
    @binding && $game_map && $game_map.map_id==MAP
  end

  def self.visible_frame(repel)
    f=@frame
    return nil unless @binding[:visible] && f && f[:used] && [true,false].include?(repel)
    {map:f[:map],actor:f[:actor],trainer:f[:trainer],meta:f[:meta],
      from:f[:origin],to:f[:position],repel:repel}.freeze
  end

  def self.visible
    @binding[:visible]
  end

  def self.turning?
    (@turn_depth||0)>0
  end
  def self.push_turn
    @turn_depth=(@turn_depth||0)+1
  end
  def self.pop_turn
    @turn_depth-=1
  end
  module TurnWitness
    # Galar must not trust the top-level step method called on its own.
    def update_event_triggering(*args,&block)
      watched=BlueGalarRoute1EncounterNativeBinding.open_completed_update(self)
      super
    ensure
      BlueGalarRoute1EncounterNativeBinding.close_completed_update(watched) if watched
    end

    def turn_generic(*args,&block)
      BlueGalarRoute1EncounterNativeBinding.push_turn
      super
    ensure
      BlueGalarRoute1EncounterNativeBinding.pop_turn
    end
  end

  module StockStepGate
    def pbOnStepTaken(*args,&block)
      ticket=BlueGalarRoute1EncounterNativeBinding.begin_step(self,args[0])
      super
    ensure
      BlueGalarRoute1EncounterNativeBinding.close_step(ticket) if ticket
    end

    def pbBattleOnStepTaken(*args,&block)
      binding=BlueGalarRoute1EncounterNativeBinding
      return super unless binding.managed_map?
      return unless binding.route_active? && binding.stock_step_allowed?
      frame=binding.visible_frame(args[0])
      return if frame && binding.visible.step(frame)==true
      # Never roll twice: the ordinary engine owns the one hidden step.
      result=super
      binding.visible.populate(frame) if frame && $game_temp && !$game_temp.encounter_triggered
      result
    end

    def pbEncounter(*args,&block)
      # Explicit field/script calls on this map are not stock walk chances.
      # The separate visible contact has its own one-shot witness.
      return false if BlueGalarRoute1EncounterNativeBinding.managed_map?
      super
    end

    private :pbOnStepTaken, :pbBattleOnStepTaken, :pbEncounter
  end
end
