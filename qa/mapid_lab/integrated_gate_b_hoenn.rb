# Prove the reviewed Route 124 link without altering regional travel or saves.
module BlueMapIDIntegratedHoenn
  def self.need(ok,text); raise text unless ok; end
  def self.position; [$game_map.map_id,$game_player.x,$game_player.y]; end
  def self.dive(mon)
    need(mon && mon.hasMove?(:DIVE) && pbCanUseHiddenMove?(mon,:DIVE,false),"stock Dive eligibility refused")
    need(pbUseHiddenMove(mon,:DIVE),"native Dive callback refused")
  end
  def self.run
    need(BlueMapIDCompileGeography.compile_hoenn("Data/blue-mapid-ib04-hoenn-metadata.txt")==2,
         "runtime compiler did not add two Hoenn map records")
    prove_roundtrip
  end

  def self.prove_roundtrip
    xy=[10,3] # First certified source coordinate in HR03.
    $map_factory.setup(2002)
    $game_player.moveto(*xy)
    need(position==[2002,*xy] && $game_player.terrain_tag.can_dive &&
         !$PokemonGlobal.diving && !$PokemonGlobal.surfing,"expected original deep-water origin")
    $player.badges.replace(Array.new(16,true))
    mon=Pokemon.new(:WAILMER,40)
    mon.learn_move(:DIVE)
    $player.party.replace([mon])
    $PokemonGlobal.surfing=true
    pbUpdateVehicle
    scene=Scene_Map.new
    $scene=scene
    scene.createSpritesets
    Graphics.transition(0)
    dive(mon)
    need(position==[2003,*xy] && $PokemonGlobal.diving && !$PokemonGlobal.surfing,
         "Dive did not reach the verified underwater map")
    dive(mon)
    need(position==[2002,*xy] && !$PokemonGlobal.diving && $PokemonGlobal.surfing,
         "Dive did not resurface at the verified coordinate")
    [2002,2003,2002,*xy]
  end
end
