# Integrated proof of the opening's audited doors and guarded field assignment.
module BlueMapIDIntegratedUnova
  W = BlueMapIDUnovaWalk

  def self.cross(scene, door)
    result = W.cross(scene, door)
    ip = pbMapInterpreter
    deadline = System.uptime + 3
    while ip.running?
      ip.update
      Graphics.update
      $game_screen.update
      W.require!(!$game_temp.player_transferring && System.uptime < deadline,
                 "compiled Unova door did not finish its normal fade")
    end
    W.require!(W.position == result.fetch("to") && $game_player.direction == 2,
               "Unova door changed its arrival or facing after compile")
    result
  end

  def self.trace(message)
    File.open("Data/blue-mapid-ib04-unova-trace.txt","a") { |f| f.puts(message); f.flush }
  end

  def self.run
    trace("load story")
    load "Data/blue-mapid-ur03-story.rb"
    config = load_data("Data/blue-mapid-ur03-config.dat")
    W.require!(config.fetch("map_ids").values.sort == (4000..4006).to_a,
               "unexpected Unova fixture IDs")
    existing=GameData::Encounter::DATA.dup
    W.require!(!existing.key?(:"4004_0"),"Unova opening would overwrite stock encounters")
    trace("compile exact route encounters")
    Compiler.send(:compile_encounters,"Data/blue-mapid-ib04-unova-encounters.txt")
    new_data=GameData::Encounter::DATA.dup
    W.require!(new_data.keys==[:"4004_0"] && GameData::Encounter.get(4004,0),
               "Unova encounter compiler used the wrong scope")
    GameData::Encounter::DATA.replace(existing.merge(new_data))
    GameData::Encounter.save
    W.require!(existing.all? { |k,v| GameData::Encounter::DATA.fetch(k) == v },
               "another region's encounters changed")

    trace("prepare anonymous probe after Hoenn")
    # This is a geometry and event probe, not a title-menu test or a regional
    # trip. Reuse the owned scratch character without entering another intro.
    $scene.dispose if $scene.respond_to?(:dispose)
    W.require!($PokemonGlobal.blue_unova_opening_qa.nil?,"probe already has Unova story progress")
    $player.party.clear
    $PokemonGlobal.surfing=false
    $PokemonGlobal.diving=false
    pbUpdateVehicle
    $game_system.encounter_disabled = true
    choices=[]
    original_message=Object.instance_method(:pbMessage)
    Object.send(:define_method,:pbMessage) do |_message,commands=nil,*_args|
      next unless commands.is_a?(Array)
      raise "unexpected question in the Unova opening QA" if choices.empty?
      choices.shift
    end
    Object.send(:private,:pbMessage)
    map,x,y = config.fetch("spawn")
    trace("create opening scene at #{map}:#{x},#{y}")
    $map_factory.setup(map)
    $game_player.moveto(x,y)
    scene = Scene_Map.new
    $scene=scene
    scene.createSpritesets
    Graphics.transition(0)

    edges=config.fetch("doors").to_h { |d| [d.values_at("source","destination"),d] }
    journey=config.fetch("journey")
    W.require!(edges.size==12 && journey.first==map && journey.last==map &&
               journey.each_cons(2).to_a.uniq.size==12,"wrong native opening itinerary")
    fieldwork=config.fetch("fieldwork")
    visited=[map]
    blocked=false
    wild=nil
    report=nil
    journey.each_cons(2) do |source,destination|
      trace("walk #{source}->#{destination}")
      cross(scene,edges.fetch([source,destination]))
      visited << destination
      if !blocked && destination==4002
        gate=edges.fetch([4002,4004])
        W.start_door(gate)
        W.finish_interaction(gate.fetch("event"))
        W.require!($game_map.map_id==4002 && !BlueUnovaOpeningStory.checked_in?,
                   "Nuvema route opened without a partner")
        blocked=true
      end
      W.verify_check_in(fieldwork.fetch("check_in"),choices) if destination==4003
      if destination==4004 && wild.nil?
        wild=W.verify_encounter(config.fetch("encounters"))
        W.act(fieldwork.fetch("read_gauge"))
      end
      report=W.verify_report(fieldwork.fetch("deliver_report")) if destination==4006
    end
    W.require!(W.position[0]==map && visited.uniq.sort==(4000..4006).to_a &&
               blocked && wild && report && BlueUnovaOpeningStory.progress.fetch("reported"),
               "Unova opening or field assignment incomplete")
    [12,7,1,1]
  ensure
    scene.dispose if scene
    if original_message
      Object.send(:define_method,:pbMessage,original_message)
      Object.send(:private,:pbMessage)
    end
  end
end
