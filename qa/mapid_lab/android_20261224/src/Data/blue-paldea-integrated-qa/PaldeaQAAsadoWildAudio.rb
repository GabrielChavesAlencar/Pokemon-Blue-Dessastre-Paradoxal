# Clone-only: native field battle cue for the Asado Desert.
# Bind only after the supplied original West Province battle cue is identified and converted.
module PaldeaQAAsadoWildAudio
  MAP=8034
  NAME="Blue_Paldea_Asado_Wild"
  PATH="Audio/BGM/#{NAME}.ogg"
  class << self
    def bind!(sha)
      return false unless BlueKalosAndroidBoot.owned?
      return false unless sha.is_a?(String) && /\A[0-9a-f]{64}\z/.match?(sha)
      return @sha==sha if @sha
      bytes=PaldeaAndroidDisposableProfile.verify!(PATH,sha,BlueMapIDKalosStartSeal.crypto,20_000_000)
      return false unless bytes.start_with?("OggS")
      @sha=sha.freeze
      Object.prepend(BattleAudio) unless Object.ancestors.include?(BattleAudio)
      true
    end
    def eligible?(party)
      @sha && BlueKalosAndroidBoot.owned? && $game_map&.map_id==MAP &&
        PaldeaIntegrated.approved?(MAP) && $PokemonGlobal &&
        !$PokemonGlobal.nextBattleBGM &&
        party.is_a?(Array) && !party.empty? &&
        !Thread.current[:paldea_titan_local] && !Thread.current[:paldea_zero_target] &&
        !(defined?(PaldeaQATitanAudio) && PaldeaQATitanAudio.respond_to?(:scope) && PaldeaQATitanAudio.scope)
    end
  end
  module BattleAudio
    private
    def pbGetWildBattleBGM(party,*args,**kw)
      return super unless PaldeaQAAsadoWildAudio.eligible?(party)
      Paldea02.note("ASADO_WILD_AUDIO map=8034 #{NAME}")
      pbStringToAudioFile(NAME)
    end
  end
end

