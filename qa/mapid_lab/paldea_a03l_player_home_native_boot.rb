# Only the disposable hosted renderer can reach this file from Main.
module PaldeaA03lHomeBoot
  TARGETS=[8000,8027].freeze
  def self.run
    profile=File.realpath(ENV.fetch("BLUE_PALDEA_A04N_NEMONA_FIGHT_PROFILE"))
    nonce=ENV.fetch("BLUE_PALDEA_A04N_NEMONA_FIGHT_NONCE")
    saves=File.realpath(File.join(profile,"saves"))
    valid=ENV["GITHUB_REF"]==PaldeaA03lHomeNative::BRANCH &&
      ENV["GITHUB_REPOSITORY"]=="GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal" &&
      ENV["GITHUB_ACTIONS"]=="true" && ENV["RUNNER_ENVIRONMENT"]=="github-hosted" &&
      ENV["BLUE_PALDEA_HOME_8027_QA"]=="1" && ENV["BLUE_PALDEA_A04N_NEMONA_FIGHT_MODE"]=="home" &&
      File.basename(profile).casecmp?(PaldeaA03lHomeNative::PROFILE) &&
      File.dirname(saves).casecmp?(profile) && Dir.empty?(saves) && nonce.match?(/\A[0-9a-f]{24}\z/)
    raise "A03l renderer profile is not disposable" unless valid
    index=load_data("Data/MapInfos.rxdata")
    raise "A03l exact home maps are absent" unless index.size==387 &&
      index.fetch(8000).name=="Cabo Poco" && index.fetch(8027).name=="Casa do jogador"
    SaveData.send(:remove_const,:SAVE_DIR)
    SaveData.const_set(:SAVE_DIR,saves.freeze)
    SaveData.initialize_bootup_values
    Game.start_new   # stock scratch initialization, never a Paldea profile handoff
    $DEBUG=false
    $game_system.encounter_disabled=true
    original_owner=Marshal.dump($PokemonGlobal.blue_regions)
    # Only the observation start uses MapFactory. The four tested crossings
    # after this seed must be actual Player Touch / interpreter command 201.
    $map_factory.setup(8027)
    $game_player.moveto(9,6)
    raise "physical QA seed changed the native owner" unless Marshal.dump($PokemonGlobal.blue_regions)==original_owner
    old_scene=$scene
    $scene=Scene_Map.new
    begin
      $scene.send(:createSpritesets)
      Graphics.transition(0)
      PaldeaA03lHomeNative.prove(profile,nonce)
    ensure
      $scene.send(:disposeSpritesets) if $scene.respond_to?(:disposeSpritesets,true)
      $scene=old_scene
    end
  end
end
