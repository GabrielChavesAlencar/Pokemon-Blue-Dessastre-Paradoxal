# Hosted Windows probe only. The normal facing-action handler owns the transfer.
require_relative "alola_seam_iki_diagnose"

module AlolaSeawardNative
  BASELINE = "MAPID_ALOLA_SEAWARD_BASELINE_OK"
  PASS = "MAPID_ALOLA_SEAWARD_ACTION_ROUNDTRIP_OK"
  MEADOW = [6036,1,16].freeze
  CAVE = [6037,25,1].freeze

  def self.need(ok,message)
    raise "Seaward: #{message}" unless ok
  end

  class Witness
    def initialize(scene)
      @scene,@factory=scene,$map_factory
    end

    def position
      [$game_map.map_id,$game_player.x,$game_player.y]
    end

    def still?
      $scene.equal?(@scene) && $map_factory.equal?(@factory) && !$game_player.through &&
        !$game_temp.player_transferring && !pbMapInterpreter.running? &&
        !$game_player.moving? && !$game_player.jumping? &&
        !$game_map.events.values.any?(&:starting)
    end

    def settle(at)
      deadline=System.uptime+12
      stable=0
      loop do
        Graphics.update
        Input.update
        @scene.update
        stable=(position==at && still?) ? stable+1 : 0
        return if stable==3
        AlolaSeawardNative.need(System.uptime<deadline,"expected #{at.inspect}, got #{position.inspect}")
      end
    end

    def blocked_step(at,direction)
      AlolaSeawardNative.need(position==at && still? &&
        !$game_player.passable?(at[1],at[2],direction),"wall missing before attempted step")
      $game_player.move_generic(direction,true)
      settle(at)
    end

    def action(from,to,event_xy,turn,arrival_direction)
      AlolaSeawardNative.need(position==from && still? && $game_map.events.keys==[901],
        "invalid departure or extra events")
      e=$game_map.events.fetch(901)
      AlolaSeawardNative.need([e.x,e.y]==event_xy && e.trigger==0 && !e.through,
        "wrong live action or collided tile")
      $game_player.public_send(turn)
      AlolaSeawardNative.need($game_player.check_event_trigger_there([0]) && e.starting,
        "engine refused the Action at the wall")
      settle(to)
      AlolaSeawardNative.need($game_player.direction==arrival_direction,"arrival facing changed")
    end

    def run
      settle(MEADOW)
      $game_player.turn_right
      AlolaSeawardNative.need(!$game_player.check_event_trigger_there([0]),
        "Action facing away unexpectedly triggered")
      settle(MEADOW)
      blocked_step(MEADOW,4)
      action(MEADOW,CAVE,[0,16],:turn_left,2)
      AlolaSeawardNative.need(!File.exist?("Data/Map6038.rxdata") &&
        !$game_player.passable?(12,24,2) && $game_map.events.values.none? { |e| [e.x,e.y]==[12,25] },
        "lower cave must remain blocked")
      blocked_step(CAVE,8)
      action(CAVE,MEADOW,[25,0],:turn_up,6)
    end
  end

  def self.run
    nonce=ENV.fetch("BLUE_ALOLA_SEAWARD_NONCE")
    profile=File.realpath(ENV.fetch("BLUE_ALOLA_SEAWARD_PROFILE"))
    saves=File.realpath(File.join(profile,"saves"))
    need(nonce.match?(/\A[0-9a-f]{24}\z/) && File.dirname(saves).downcase==profile.downcase &&
      Dir.empty?(saves),"not an empty disposable profile")
    SaveData.send(:remove_const,:SAVE_DIR)
    SaveData.const_set(:SAVE_DIR,saves.freeze)
    SaveData.initialize_bootup_values
    Game.start_new
    need($data_system.start_map_id==278 && $game_map.map_id==278 &&
      !GameData::Species.try_get(:BULBASAUR).nil?,"compiled Kanto baseline missing")
    phase=ENV.fetch("BLUE_ALOLA_SEAWARD_PHASE")
    if phase=="baseline"
      need([6036,6037,6038].none? { |id| File.exist?("Data/Map#{id}.rxdata") } &&
         Dir.empty?(saves),"neighbor existed at baseline")
      File.binwrite("Data/blue-alola-seaward-baseline.txt",[nonce,BASELINE,278].join(","))
      return
    end
    need(phase=="route" && File.exist?("Data/Map6036.rxdata") && File.exist?("Data/Map6037.rxdata") &&
      !File.exist?("Data/Map6038.rxdata"),"not the two-map test")
    meadow=load_data("Data/Map6036.rxdata")
    cave=load_data("Data/Map6037.rxdata")
    need(meadow.tileset_id==load_data("Data/Map276.rxdata").tileset_id &&
      cave.tileset_id==load_data("Data/Map306.rxdata").tileset_id &&
      [meadow.width,meadow.height,cave.width,cave.height]==[42,30,34,26],"wrong terrain or palettes")
    $map_factory.setup(6036)
    $game_player.moveto(1,16) # disposable initial position; no later teleport from the probe
    old_scene=$scene
    $scene=Scene_Map.new
    begin
      $scene.send(:createSpritesets)
      Graphics.transition(0)
      AlolaIkiSeamSaveBoundary.install!
      fence=AlolaIkiSeamSaveBoundary::Fence.new(saves)
      AlolaIkiSeamSaveBoundary.with(fence) { Witness.new($scene).run }
      need(Dir.empty?(saves),"unexpected save files")
      File.binwrite("Data/blue-alola-seaward-pass.txt",[nonce,PASS,2,2,1,1,0].join(","))
      puts PASS
    ensure
      $scene.send(:disposeSpritesets) if $scene.respond_to?(:disposeSpritesets,true)
      $scene=old_scene
    end
  end
end
