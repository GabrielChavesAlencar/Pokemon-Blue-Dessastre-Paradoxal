# Deliberately not called on load. This is a disposable-profile activation
# contract, never a direct production installer or an alternate hash bypass.
module PaldeaKofuDetachedActivation
  ROOT = "Data/blue-paldea-opening/".freeze
  PORTS = %w[
    MapIDKlawf MapIDPaldeaTitan MapIDLegends MapIDLegendsActions MapIDAsado
    MapIDWestOne PaldeaWestTerrain KofuExactDuel MapIDKofuAndroid KofuAndroidPort
    PaldeaAndroidWestHabitat MapIDPaldeaFieldEncounter MapIDStarSegin PaldeaSeginPort
  ].freeze
  HEX = /\A[a-f0-9]{64}\z/
  NEW_MAPS = [8006, 8007, 8018, 8034, 8058].freeze
  def self.activate!(crypto:, pins:, approved_copy:)
    return false unless approved_copy.equal?(true) && !@attempted
    return false unless crypto.respond_to?(:sha256) && pins.is_a?(Hash)
    return false unless NEW_MAPS.all? { |id| BluePocoPaldeaNative.active?(id) }
    return false unless defined?(EventHandlers) && defined?(GameData::Item) &&
                        defined?(PokemonEncounters) && defined?(Battle)
    # Verify every file before loading the first extension module.
    paths = PORTS.map do |name|
      path = ROOT + name + ".rb"
      digest = pins[path]
      return false unless digest.is_a?(String) && HEX.match?(digest) &&
        File.file?(path) && !File.symlink?(path) && (1..200_000).cover?(File.size(path)) &&
        crypto.sha256(File.binread(path)) == digest
      path
    end
    @attempted = true
    upgrades={"Data/blue-paldea-integrated-qa/MapIDLegends.rb"=>"aa6d407ee1ff740e09b26816fb23198b421d55d01795cc795ddfd6ee1e394d6a","Data/blue-paldea-integrated-qa/MapIDStarSegin.rb"=>"08720bd113847be0b4cd421fcb52dda20ecd5334fe5f1dfc011675195f621522","Data/blue-paldea-integrated-qa/KofuExactDuel.rb"=>"e20b7632842a63855a7dc41189bc1ecfd99dc16fabb2eff3022ebb82f0f29fd0"}
    paths.each do |path|
      alternate="Data/blue-paldea-integrated-qa/"+File.basename(path)
      if upgrades.key?(alternate)
        PaldeaAndroidDisposableProfile.verify!(alternate,upgrades.fetch(alternate),crypto)
        load alternate
      else
        load path
      end
    end
    return false unless PaldeaKofuAndroidPort.mount!(approved_copy: true)
    return false unless PaldeaAndroidWestHabitat.install!(crypto,approved_copy: true)
    return false unless PaldeaSeginPort.mount!
    true
  rescue StandardError, ScriptError => error
    warn "Kofu detached activation failed: #{error.class}: #{error.message}"
    false
  end
end
