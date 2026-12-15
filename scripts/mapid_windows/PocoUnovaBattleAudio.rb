# Battle cue policy for the authenticated seven-map BW1 Windows preview.
# Do not register this plugin if the accompanying map/audio preflight failed.
module BlueWindowsUnovaBattleAudio
  MAPS = (4000..4006).freeze
  TRACKS = { wild: 114, wild_victory: 115, trainer: 126, trainer_victory: 127 }.freeze

  def self.scoped(kind, prior)
    return prior unless defined?($game_map) && $game_map && MAPS.include?($game_map.map_id)
    return prior if (prior.respond_to?(:name) && prior.name.to_s.empty?) ||
                    (prior.is_a?(String) && prior.empty?)
    name = format("Blue_BW1_%03d", TRACKS.fetch(kind))
    # Unova must not silently fall back to a battle track from another region.
    return RPG::AudioFile.new("", 0, 100) unless File.file?("Audio/BGM/#{name}.ogg")
    name = "../../Audio/BGM/" + name if [:wild_victory, :trainer_victory].include?(kind)
    RPG::AudioFile.new(name, 90, 100)
  end

  module Resolver
    private

    def pbGetWildBattleBGM(*args, **kwargs)
      BlueWindowsUnovaBattleAudio.scoped(:wild, super)
    end

    def pbGetTrainerBattleBGM(*args, **kwargs)
      BlueWindowsUnovaBattleAudio.scoped(:trainer, super)
    end

    def pbGetTrainerBattleBGMFromType(*args, **kwargs)
      BlueWindowsUnovaBattleAudio.scoped(:trainer, super)
    end

    def pbGetWildVictoryBGM(*args, **kwargs)
      BlueWindowsUnovaBattleAudio.scoped(:wild_victory, super)
    end

    def pbGetTrainerVictoryBGM(*args, **kwargs)
      BlueWindowsUnovaBattleAudio.scoped(:trainer_victory, super)
    end
  end

  def self.install!
    return if Object.ancestors.include?(Resolver)
    methods = Resolver.private_instance_methods(false)
    if defined?(RPG::AudioFile) && methods.all? { |name| Object.private_method_defined?(name) }
      Object.prepend(Resolver)
    end
  end
end

BlueWindowsUnovaBattleAudio.install!
