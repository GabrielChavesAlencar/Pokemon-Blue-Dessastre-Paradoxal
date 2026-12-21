# Authored media can be admitted here once the project has an exact cue-to-event
# record. Missing rows never resolve to other tracks.
module PaldeaRecursosFinais
  # Row keys: [edition, phase, use]. Values: [relative project path, SHA-256].
  # Example uses for :professor are :battle, :victory, :portrait and :walk.
  # :protocol additionally owns the distinct final guardian battle cue.
  ROWS = {}.freeze

  def self.bind!(crypto)
    return false unless BlueKalosAndroidBoot.owned? && crypto.respond_to?(:sha256)
    @crypto = crypto
    true
  end

  def self.file(edition, phase, use)
    spec = ROWS[[edition, phase, use]]
    return nil unless spec && @crypto
    path, pin = spec
    bytes = PaldeaAndroidDisposableProfile.verify!(path, pin, @crypto, 32_000_000)
    case use
    when :battle, :victory
      return nil unless path.start_with?("Audio/BGM/") && bytes.start_with?("OggS")
    when :portrait, :walk
      folder = use == :portrait ? "Graphics/Trainers/" : "Graphics/Characters/"
      return nil unless path.start_with?(folder) && bytes.start_with?("\x89PNG\r\n\x1a\n".b)
    else
      return nil
    end
    path
  rescue StandardError
    nil
  end

  def self.bundle(edition, phase)
    return nil unless PaldeaAreaZeroFinale::EDITIONS.key?(edition) &&
      PaldeaIntegrated.approved?(8056) && $game_map&.map_id == 8056
    battle = file(edition, phase, :battle)
    victory = file(edition, phase, :victory)
    # Existing NativeBridge resolves the two dedicated, named portrait paths.
    type = PaldeaAreaZeroFinale::NativeBridge::KITS.fetch(edition).fetch(:type)
    face = file(edition, :professor, :portrait)
    walk = file(edition, :professor, :walk)
    return nil unless battle && (phase == :protocol || victory) &&
      face == "Graphics/Trainers/#{type}.png" && walk == "Graphics/Characters/trainer_#{type}.png"
    [File.basename(battle), victory && File.basename(victory)]
  end

  CONTEXT = :paldea_verified_zero_lab
  def self.owner?(type)
    active = Thread.current[CONTEXT]
    active && active[:type] == type && $game_map.equal?(active[:map]) &&
      $PokemonGlobal.equal?(active[:world]) &&
      PaldeaAreaZeroFinale.owned?(active[:phase], active[:id], active[:event], $game_map, $game_player)
  end

  def self.use(phase, id, event)
    return :locked if Thread.current[CONTEXT] || !$PokemonGlobal || !$game_temp ||
      $game_temp.in_battle || $game_temp.player_transferring ||
      BattleCreationHelperMethods.skip_battle?
    return :wrong_event unless PaldeaAreaZeroFinale.owned?(phase,id,event,$game_map,$game_player)
    edition = PaldeaAreaZeroFinale.opening_edition($PokemonGlobal)
    return :locked unless PaldeaAreaZeroStoryGate.lab_allowed?($PokemonGlobal)
    if phase == :protocol
      return :locked unless PaldeaAreaZeroStoryGate.guardian_allowed?($PokemonGlobal, edition)
    end
    cues = bundle(edition, phase)
    return :media_sealed unless cues
    type = PaldeaAreaZeroFinale::NativeBridge::KITS.fetch(edition).fetch(:type)
    begin
      Thread.current[CONTEXT] = {phase:phase, type:type, id:id, event:event,
        map:$game_map, world:$PokemonGlobal}.freeze
      PaldeaIntegrated.with_audio(cues) { yield }
    ensure
      Thread.current[CONTEXT] = nil
    end
  end
end
