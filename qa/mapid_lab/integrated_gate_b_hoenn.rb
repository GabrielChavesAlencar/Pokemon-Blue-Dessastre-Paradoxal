# Prove the reviewed Route 124 link without altering regional travel or saves.
module BlueMapIDIntegratedHoenn
  def self.need(ok,text); raise text unless ok; end
  def self.position; [$game_map.map_id,$game_player.x,$game_player.y]; end
  def self.dive(mon)
    need(mon && mon.hasMove?(:DIVE) && pbCanUseHiddenMove?(mon,:DIVE,false),"stock Dive eligibility refused")
    need(pbUseHiddenMove(mon,:DIVE),"native Dive callback refused")
  end
  def self.run
    original=GameData::MapMetadata::DATA.dup
    need(!original.key?(2002) && !original.key?(2003) &&
         original.values.none? { |record| record.dive_map_id==2003 },"existing Dive destination would collide")
    Compiler.send(:compile_map_metadata,"Data/blue-mapid-ib04-hoenn-metadata.txt")
    compiled=GameData::MapMetadata::DATA.dup
    need(compiled.keys.sort==[2002,2003] && compiled.fetch(2002).dive_map_id==2003 &&
         compiled.fetch(2003).dive_map_id.nil?,"native compiler read a different Dive link")
    GameData::MapMetadata::DATA.replace(original.merge(compiled))
    GameData::MapMetadata.save
    GameData::MapMetadata.load
    need(GameData::MapMetadata::DATA.keys.sort==(original.keys+[2002,2003]).sort &&
         original.all? { |id,rec| Marshal.dump(GameData::MapMetadata.get(id))==Marshal.dump(rec) },
         "prior native map metadata changed")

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
