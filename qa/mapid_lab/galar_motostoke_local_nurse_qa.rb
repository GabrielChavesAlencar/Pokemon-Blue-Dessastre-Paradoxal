# Test target only after the signed first-city map has a real local healer.
# Do not load in stock game or route unrelated blackouts here.
module BlueGalarMotostokeLocalNurse
  PINS={}.freeze
  CAP=[14,6].freeze
  STAND=[14,7,8].freeze
  SIGN="GALAR_MOTOSTOKE_LOCAL_NURSE"
  def self.enable!(pin:, map_id:, event_id:, attest:)
    raise ArgumentError,"unsigned center nurse recovery target" unless PINS[pin]==map_id &&
       map_id.is_a?(Integer)&&event_id.is_a?(Integer)&&event_id>0&&attest.is_a?(Proc)&&!@nurse
    @nurse=[map_id,event_id,attest].freeze
  end
  def self.heal(i)
    return false unless owned_contact?(i)
    m=$PokemonGlobal;p=$player
    team=p.party.dup
    return false unless pbConfirmMessage("Quer descansar sua equipe no Centro Pokémon?") &&
       owned_contact?(i) && m.equal?($PokemonGlobal) && p.equal?($player) &&
       team.length==p.party.length && team.zip(p.party).all?{|a,b|a.equal?(b)}
    p.heal_party
    pbSetPokemonCenter  # Real stock recovery data, not a forged warp.
    [m.pokecenterMapId,m.pokecenterX,m.pokecenterY,m.pokecenterDirection]==[@nurse[0],*STAND] &&
      team.all?{|mon|mon.hp==mon.totalhp}
  end
  def self.owned_contact?(i)
    return false unless @nurse && $PokemonGlobal && $player && $game_map && $game_map.map_id==@nurse[0] &&
       $game_player && [$game_player.x,$game_player.y,$game_player.direction]==STAND &&
       $game_system && i && i.equal?($game_system.map_interpreter) && i.running? &&
       $game_temp && !$game_temp.in_battle && !$game_temp.player_transferring &&
       @nurse[2].call($game_map)==true
    e=$game_map.events[@nurse[1]]
    e && e.map_id==@nurse[0] && e.name==SIGN && [e.x,e.y]==CAP && e.trigger==0 &&
      e.equal?(i.get_self) && e.list.equal?(i.instance_variable_get(:@list))
  end
  private_class_method :owned_contact?
end
