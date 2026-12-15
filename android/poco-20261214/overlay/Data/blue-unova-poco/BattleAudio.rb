# Battle soundtrack for the authenticated BW1 pilot only.
module BluePocoUnovaBattle
  TRACKS={:wild=>114,:wild_victory=>115,:trainer=>126,:trainer_victory=>127}.freeze
  def self.region?
    BluePocoUnovaOpening.ready? && $game_map && BluePocoUnovaOpening::IDS.include?($game_map.map_id)
  end
  def self.scoped(kind,prior)
    return prior unless region?
    # Respect deliberate silence without allowing random out-of-region tracks.
    return prior if prior.respond_to?(:name) && prior.name.to_s.empty?
    name="Blue_BW1_#{TRACKS.fetch(kind)}"
    return RPG::AudioFile.new("",0,100) unless File.file?("Audio/BGM/#{name}.ogg")
    name="../../Audio/BGM/"+name if kind==:wild_victory || kind==:trainer_victory
    RPG::AudioFile.new(name,90,100)
  end
  module Resolver
    private
    def pbGetWildBattleBGM(*args,**kw)
      BluePocoUnovaBattle.scoped(:wild,super)
    end
    def pbGetTrainerBattleBGM(*args,**kw)
      BluePocoUnovaBattle.scoped(:trainer,super)
    end
    def pbGetTrainerBattleBGMFromType(*args,**kw)
      BluePocoUnovaBattle.scoped(:trainer,super)
    end
    def pbGetWildVictoryBGM(*args,**kw)
      BluePocoUnovaBattle.scoped(:wild_victory,super)
    end
    def pbGetTrainerVictoryBGM(*args,**kw)
      BluePocoUnovaBattle.scoped(:trainer_victory,super)
    end
  end
  def self.install!
    return false unless BluePocoUnovaOpening.ready? && defined?(RPG::AudioFile) &&
      Resolver.private_instance_methods(false).all?{|m| Object.private_method_defined?(m)}
    Object.prepend(Resolver) unless Object.ancestors.include?(Resolver)
    true
  end
end
