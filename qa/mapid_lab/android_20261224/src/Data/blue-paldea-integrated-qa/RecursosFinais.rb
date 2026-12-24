# Authored media can be admitted here once the project has an exact cue-to-event
# record. Missing rows never resolve to other tracks.
module PaldeaRecursosFinais
  # Row keys: [edition, phase, use]. Values: [relative project path, SHA-256].
  # Example uses for :professor are :battle, :victory, :portrait and :walk.
  # :protocol additionally owns the distinct final guardian battle cue.
  # 4-14 and 4-15: exact supplied originals, verified before staging.
  # 4-17 is the distinct intro cue and will never be used as the battle cue.
  ROWS = {
    [ :Scarlet, :professor, :battle ].freeze => ["Audio/BGM/Blue_Paldea_SV2024_4_14.ogg", "8d596540ac513f55bff37eaeed0a4399460f783eb0a6c82a26ff3676c0624354"].freeze,
    [ :Scarlet, :professor, :victory ].freeze => ["Audio/BGM/Blue_Paldea_SV2024_4_15.ogg", "85424d7b597e178587d4b52b7b1742dca55f41aa82982b4cda3da0633fb82a30"].freeze,
    [ :Violet, :professor, :battle ].freeze => ["Audio/BGM/Blue_Paldea_SV2024_4_14.ogg", "8d596540ac513f55bff37eaeed0a4399460f783eb0a6c82a26ff3676c0624354"].freeze,
    [ :Violet, :professor, :victory ].freeze => ["Audio/BGM/Blue_Paldea_SV2024_4_15.ogg", "85424d7b597e178587d4b52b7b1742dca55f41aa82982b4cda3da0633fb82a30"].freeze,
    [ :Scarlet, :professor, :portrait ].freeze => ["Graphics/Trainers/PALDEA_QA_ZERO_SADA.png", "f169e4d217e900bb477d50e94ae4074f679719e14fca0f41810ef0d9dd4ba7e6"].freeze,
    [ :Scarlet, :professor, :walk ].freeze => ["Graphics/Characters/trainer_PALDEA_QA_ZERO_SADA.png", "d42247788cabc18a170d5be781a3208f3ead50a5ff4192d9b5f16f19313c04f5"].freeze,
    [ :Scarlet, :protocol, :battle ].freeze => ["Audio/BGM/Blue_Paldea_SV2024_4_19.ogg", "c5233e1a6a46af8cb8d24151cacce211d5eb3138ae4c3acd992d39af9edbac8a"].freeze,
    [ :Violet, :professor, :portrait ].freeze => ["Graphics/Trainers/PALDEA_QA_ZERO_TURO.png", "9770ab8c524dd559482b4af37e59bd26693855ecbc36821734ed77d1aba95979"].freeze,
    [ :Violet, :professor, :walk ].freeze => ["Graphics/Characters/trainer_PALDEA_QA_ZERO_TURO.png", "faed52b3c2e331c9393fa3fc137a6421ffea71fb0327ca995a153aa63d74a3e7"].freeze,
    [ :Violet, :protocol, :battle ].freeze => ["Audio/BGM/Blue_Paldea_SV2024_4_19.ogg", "c5233e1a6a46af8cb8d24151cacce211d5eb3138ae4c3acd992d39af9edbac8a"].freeze,
  }.freeze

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
