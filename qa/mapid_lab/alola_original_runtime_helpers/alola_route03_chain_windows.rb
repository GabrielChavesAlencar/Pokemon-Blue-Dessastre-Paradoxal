# Hosted Windows probe only. The normal facing-action handler owns the transfer.
require_relative "alola_seam_iki_diagnose"

module AlolaRoute03MeadowNative
  BASELINE = "MAPID_ALOLA_ROUTE03_BASELINE_OK"
  PASS = "MAPID_ALOLA_ROUTE03_CHAIN_ACTION_NATIVE_OK"
  ROUTE = [6012,35,1].freeze
  MEADOW_ENTRY = [6036,40,14].freeze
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
        AlolaRoute03MeadowNative.need(System.uptime<deadline,"expected #{at.inspect}, got #{position.inspect}")
      end
    end

    def blocked_step(at,direction)
      AlolaRoute03MeadowNative.need(position==at && still? &&
        !$game_player.passable?(at[1],at[2],direction),"wall missing before attempted step")
      $game_player.move_generic(direction,true)
      settle(at)
    end

    def action(from,to,event_id,event_xy,turn,arrival_direction)
      exact={6012=>[902],6036=>[901,902],6037=>[901]}.fetch(from[0])
      AlolaRoute03MeadowNative.need(position==from && still? && $game_map.events.keys.sort==exact,
        "invalid departure or extra events")
      e=$game_map.events.fetch(event_id)
      AlolaRoute03MeadowNative.need([e.x,e.y]==event_xy && e.trigger==0 && !e.through,
        "wrong live action or collided tile")
      $game_player.public_send(turn)
      AlolaRoute03MeadowNative.need($game_player.check_event_trigger_there([0]) && e.starting,
        "engine refused the Action at the wall")
      settle(to)
      AlolaRoute03MeadowNative.need($game_player.direction==arrival_direction,"arrival facing changed")
    end

    def walk(dir,to)
      before=position
      AlolaRoute03MeadowNative.need(still? && $game_player.passable?(before[1],before[2],dir),
        "ordinary tile refused before #{to.inspect}")
      $game_player.move_generic(dir,true)
      settle(to)
    end

    def between_meadow(x,y)
      # Coordinates follow the pinned designer corridor, not a teleport.
      target = [x,y]
      90.times do
        mid,cx,cy=position
        AlolaRoute03MeadowNative.need(mid==6036,"no shortcut out of meadow")
        return if [cx,cy]==target
        # Direction sequence is supplied by the exact precomputed BFS witness.
        key=[cx,cy,x,y].join(",")
        dir=@itinerary.fetch(key)
        dx,dy={2=>[0,1],4=>[-1,0],6=>[1,0],8=>[0,-1]}.fetch(dir)
        walk(dir,[mid,cx+dx,cy+dy])
      end
      raise "pinned meadow route didn't terminate"
    end

    def run
      @itinerary={}
      File.readlines("Data/blue-alola-route03-itinerary.txt",chomp:true).each do |line|
        match=/\A([0-9]{1,2},[0-9]{1,2},[0-9]{1,2},[0-9]{1,2})=([2468])\z/.match(line)
        AlolaRoute03MeadowNative.need(match && !@itinerary.key?(match[1]),"bad or duplicate route directive")
        @itinerary[match[1]]=Integer(match[2],10)
      end
      AlolaRoute03MeadowNative.need(@itinerary.length.between?(78,178),"unexpected route directive count")
      settle([6012,35,2])
      walk(8,ROUTE)
      $game_player.turn_right
      AlolaRoute03MeadowNative.need(!$game_player.check_event_trigger_there([0]),"wrong facing activated gate")
      settle(ROUTE)
      blocked_step(ROUTE,8)
      action(ROUTE,MEADOW_ENTRY,902,[35,0],:turn_up,4)
      between_meadow(1,16)
      blocked_step(MEADOW,4)
      action(MEADOW,CAVE,901,[0,16],:turn_left,2)
      AlolaRoute03MeadowNative.need(!File.exist?("Data/Map6038.rxdata") &&
        !$game_player.passable?(12,24,2) && $game_map.events.values.none? { |e| [e.x,e.y]==[12,25] },
        "lower cave must remain blocked")
      blocked_step(CAVE,8)
      action(CAVE,MEADOW,901,[25,0],:turn_up,6)
      between_meadow(40,14)
      blocked_step(MEADOW_ENTRY,6)
      action(MEADOW_ENTRY,ROUTE,902,[41,14],:turn_right,2)
      [ [1,14,4], [35,27,2] ].each do |x,y,dir|
        AlolaRoute03MeadowNative.need(!$game_player.passable?(x,y,dir),
          "Route 2 or bridge cap no longer closed")
      end
    end

  end

  def self.run
    nonce=ENV.fetch("BLUE_ALOLA_ROUTE03_NONCE")
    profile=File.realpath(ENV.fetch("BLUE_ALOLA_ROUTE03_PROFILE"))
    saves=File.realpath(File.join(profile,"saves"))
    need(nonce.match?(/\A[0-9a-f]{24}\z/) && File.dirname(saves).downcase==profile.downcase &&
      Dir.empty?(saves),"not an empty disposable profile")
    SaveData.send(:remove_const,:SAVE_DIR)
    SaveData.const_set(:SAVE_DIR,saves.freeze)
    SaveData.initialize_bootup_values
    Game.start_new
    need($game_map.map_id==$data_system.start_map_id && !$game_player.through &&
      !GameData::Species.try_get(:BULBASAUR).nil?,"compiled regional baseline missing")
    phase=ENV.fetch("BLUE_ALOLA_ROUTE03_PHASE")
    if phase=="baseline"
      need([6012,6036,6037,6038].none? { |id| File.exist?("Data/Map#{id}.rxdata") } &&
         Dir.empty?(saves),"neighbor existed at baseline")
      File.binwrite("Data/blue-alola-route03-baseline.txt",[nonce,BASELINE,278].join(","))
      return
    end
    need(phase=="route" && File.exist?("Data/Map6012.rxdata") && File.exist?("Data/Map6036.rxdata") && File.exist?("Data/Map6037.rxdata") &&
      !File.exist?("Data/Map6038.rxdata"),"not the three-map test")
    meadow=load_data("Data/Map6036.rxdata")
    cave=load_data("Data/Map6037.rxdata")
    need(meadow.tileset_id==load_data("Data/Map276.rxdata").tileset_id &&
      cave.tileset_id==load_data("Data/Map306.rxdata").tileset_id &&
      [meadow.width,meadow.height,cave.width,cave.height]==[42,30,34,26],"wrong terrain or palettes")
    $map_factory.setup(6012)
    $game_player.moveto(35,2) # disposable initial position; no later teleport from the probe
    old_scene=$scene
    $scene=Scene_Map.new
    begin
      $scene.send(:createSpritesets)
      Graphics.transition(0)
      AlolaIkiSeamSaveBoundary.install!
      fence=AlolaIkiSeamSaveBoundary::Fence.new(saves)
      AlolaIkiSeamSaveBoundary.with(fence) { Witness.new($scene).run }
      need(Dir.empty?(saves),"unexpected save files")
      File.binwrite("Data/blue-alola-route03-pass.txt",[nonce,PASS,4,4,1,3,0].join(","))
      puts PASS
    ensure
      $scene.send(:disposeSpritesets) if $scene.respond_to?(:disposeSpritesets,true)
      $scene=old_scene
    end
  end
end
