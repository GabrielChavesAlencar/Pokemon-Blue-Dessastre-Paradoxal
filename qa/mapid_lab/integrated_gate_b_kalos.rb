# Windows QA only: mount exactly the audited door layer after compilation.
module BlueMapIDIntegratedKalos
  W = BlueMapIDKalosWalk
  OVERLAY = "Data/blue-mapid-ib04k-overlay"

  def self.trace(message)
    File.open("Data/blue-mapid-ib04-unova-trace.txt", "a") { |f| f.puts("Kalos: #{message}"); f.flush }
  end

  def self.run
    trace("mount event-only QA overlay")
    ids = (5000..5010).to_a
    cfg = load_data("#{OVERLAY}/config.dat")
    W.require!(cfg.fetch("ids") == ids, "wrong Kalos opening IDs")
    original_index = File.binread("Data/MapInfos.rxdata")
    original_palette = File.binread("Data/Tilesets.rxdata")
    ids.each do |id|
      name = "Map#{id}.rxdata"
      target = "Data/#{name}"
      W.require!(load_data(target).events.empty?, "Kalos map already has events: #{id}")
      File.binwrite(target, File.binread("#{OVERLAY}/#{name}"))
    end
    W.require!(File.binread("Data/MapInfos.rxdata") == original_index &&
               File.binread("Data/Tilesets.rxdata") == original_palette, "Kalos rewrote shared tables")
    edges = cfg.fetch("doors").to_h { |door| [door.values_at("source", "destination"), door] }
    journey = cfg.fetch("journey")
    W.require!(edges.size == 20 && journey.size == 21 && journey.uniq.sort == ids &&
               journey.first == 5000 && journey.last == 5000, "wrong Kalos route")
    $PokemonGlobal.surfing = false
    $PokemonGlobal.diving = false
    pbUpdateVehicle
    $game_system.encounter_disabled = true
    first, x, y = cfg.fetch("spawn")
    $map_factory.setup(first)
    $game_player.moveto(x, y)
    scene = Scene_Map.new
    $scene = scene
    scene.createSpritesets
    Graphics.transition(0)
    W.require!(W.position == [first,x,y] && !$game_player.through && !$DEBUG, "Kalos QA start drift")
    journey.each_cons(2) do |from, to|
      trace("walk #{from}->#{to}")
      door = edges.fetch([from,to])
      result = W.cross(scene, door)
      W.require!(result.fetch("steps") > 0 && $game_player.direction == door.fetch("direction") &&
                 !pbMapInterpreter.running?, "wrong Kalos walk or arrival direction")
    end
    W.require!(W.position[0] == first, "Kalos did not return to opening map")
    trace("20 native transitions completed")
    [20,11,first]
  ensure
    scene.dispose if scene
  end
end
