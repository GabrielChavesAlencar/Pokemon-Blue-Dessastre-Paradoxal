# Exact scoped soundtrack defaults for the POCO JoiPlay overlay.
module BluePocoOriginalAudio
  ROOT="BlueMapIDOriginal20261214/"
  def self.audio(key)
    return nil unless key && FILES.key?(key)
    name=ROOT+key+".ogg"
    path="Audio/BGM/"+name
    return nil unless File.file?(path)&&!File.symlink?(path)&&File.size(path)==FILES.fetch(key)&&BlueMusic.valid_track?(name)
    RPG::AudioFile.new(name,75,100)
  rescue SystemCallError
    nil
  end
  module MapDefaults
    def apply_map(game_map)
      result=super
      return result unless game_map
      id=game_map.map_id
      key=BluePocoOriginalAudio::FIELD[id]
      return result unless key && !BlueMusic.entry("map",id)
      map=game_map.instance_variable_get(:@map)
      cue=BluePocoOriginalAudio.audio(key)
      if map && cue
        map.bgm=cue
        map.autoplay_bgm=true
      end
      result
    end
  end
  module WildAudio
    private
    def pbGetWildBattleBGM(*args,**kw)
      pair=$game_map && BluePocoOriginalAudio::WILD[$game_map.map_id]
      return super unless pair
      scripted=$PokemonGlobal && $PokemonGlobal.nextBattleBGM
      return scripted.clone if scripted
      return super if BlueMusic.entry("global","wild")&.[](1)=="mute"
      BluePocoOriginalAudio.audio(pair[0]) || super
    end
    def pbGetWildVictoryBGM(*args,**kw)
      pair=$game_map && BluePocoOriginalAudio::WILD[$game_map.map_id]
      return super unless pair
      scripted=$PokemonGlobal && $PokemonGlobal.nextBattleVictoryBGM
      return scripted.clone if scripted
      return super if BlueMusic.entry("global","wildVictory")&.[](1)=="mute"
      cue=BluePocoOriginalAudio.audio(pair[1])
      return super unless cue
      cue.name="../../Audio/BGM/"+cue.name
      cue
    end
  end
  def self.install!
    return false unless defined?(BlueMusic)&&BlueMusic.respond_to?(:apply_map)&&BlueMusic.respond_to?(:valid_track?)&&
      defined?(RPG::AudioFile)&&Object.private_method_defined?(:pbGetWildBattleBGM)&&
      Object.private_method_defined?(:pbGetWildVictoryBGM)&&const_defined?(:FIELD,false)&&
      const_defined?(:WILD,false)&&const_defined?(:FILES,false)
    BlueMusic.singleton_class.prepend(MapDefaults) unless BlueMusic.singleton_class.ancestors.include?(MapDefaults)
    Object.prepend(WildAudio) unless Object.ancestors.include?(WildAudio)
    true
  end
end
