# frozen_string_literal: true
require_relative "alola_primary_v01_route2_ambush_native"
require_relative "alola_primary_v01_route2_beach"

module AlolaPrimaryV01Route2BeachProbe
  X=BlueAlolaV01Route2Beach
  A=BlueAlolaFirstHauPrimary
  H=AlolaPrimaryV01HauProbe
  N=AlolaHomeNative
  Y=AlolaPrimaryV01SchoolyardProbe
  R=[6011,1,19].freeze
  B=[6035,44,40].freeze
  C=[6011,15,11].freeze
  SOUTH=[[1,19],[23,28],[15,16],[15,24],[15,11]].freeze
  NORTH=[[23,7],[34,3],[37,8],[38,3]].freeze
  STEPS={2=>[0,1],4=>[-1,0],6=>[1,0],8=>[0,-1]}.freeze
  TRACE="Data/alola-primary-v01-route2-beach-trace.txt"
  MARK="ALOLA_PRIMARY_V01_CRAB_BEACH_NATIVE_ROUNDTRIP_OK"
  COLD="ALOLA_PRIMARY_V01_CRAB_BEACH_REOPEN_OK"

  def self.trace(s)
    File.open(TRACE,"ab") { |f| f.puts(s) }
  end
  def self.walk(leg)
    File.readlines("Data/alola-primary-v01-route2-beach-#{leg}.csv",chomp:true).each do |row|
      direction,id,x,y=row.split(",").map { |v| Integer(v) }
      N.step(direction,[id,x,y])
    end
  end

  # Dry static passability is conservative. Record native directional reach
  # with the actual active event. Never write a save during this census.
  def self.cut_census
    ox,oy=A.position[1..2]
    facing=$game_player.direction
    map=$game_map
    A.need(map.map_id==6011 && [$game_map.width,$game_map.height]==[40,36],"wrong map for Crabrawler census")
    start=[ox,oy]
    seen={start=>nil}
    queue=[start]
    scan=0
    while scan<queue.length
      x,y=queue[scan]
      scan+=1
      A.need(scan<=map.width*map.height,"invalid Crabrawler reach")
      $game_player.moveto(x,y)
      STEPS.each do |dir,(dx,dy)|
        a,b=x+dx,y+dy
        pt=[a,b]
        next if a<0 || b<0 || a>=map.width || b>=map.height || seen.key?(pt)
        next unless $game_player.passable?(x,y,dir)
        seen[pt]=[x,y]
        queue<<pt
      end
    end
    allowed=SOUTH.select { |pt| seen.key?(pt) }
    blocked=NORTH.reject { |pt| seen.key?(pt) }
    trace("native cut: reached=#{seen.size}, south=#{allowed.inspect}, north blocked=#{blocked.inspect}")
    if blocked!=NORTH
      pt=(NORTH-blocked).first
      route=[]
      while pt
        route<<pt
        pt=seen[pt]
      end
      trace("native bypass #{route.reverse.inspect}")
    end
    A.need(allowed==SOUTH && blocked==NORTH && !seen.key?([16,11]),
      "Crabrawler does not really cut the northward path or blocks a south route")
  ensure
    if map && $game_map.equal?(map) && ox && oy
      $game_player.moveto(ox,oy)
      $game_player.turn_generic(facing)
    end
  end

  def self.denied_crab
    A.need(A.position==C && $game_map.events.keys.sort==[1,20,21] &&
      !$game_player.passable?(15,11,6) && !X.can_enter? && !X.can_return? &&
      !$game_self_switches[[6011,21,"A"]],"Crabrawler geometry opened early")
    before=@lines.size
    Y.action(21,6,C,C,6)
    A.need(@lines.size==before+1 && @lines.last.include?("Praia Big Wave"),
      "native Crabrawler interaction did not redirect to the beach")
  end

  def self.run(phase,nonce,saves,profile)
    AlolaPrimaryV01LillieProbe.ensure_stone_catalog
    slot=File.expand_path(SaveData.get_full_path("File A"))
    A.need(File.dirname(slot).casecmp?(saves) && Dir.children(saves)==[File.basename(slot)],
      "Crabrawler proof requires a single isolated save")
    before=File.binread(slot)
    data=SaveData.read_from_file(slot)
    A.need(SaveData.valid?(data),"Crabrawler predecessor invalid")
    SaveData.mark_values_as_unloaded
    Game.load(data)
    A.need(BlueAlolaV01HauoliNorth.ready? && BlueAlolaV01Route2Ambush.state==:done &&
      [6012,6032,6033,6034].all? { |id| !File.exist?("Data/Map#{id}.rxdata") },
      "beach requires the authentic predecessor and must keep adjacent gates closed")
    @lines=[]
    X.define_singleton_method(:say) { |text| AlolaPrimaryV01Route2BeachProbe.message(text) }
    AlolaIkiSeamSaveBoundary.install!
    fence=File.join(profile,phase+"-fence")
    Dir.mkdir(fence)
    prior=BlueAlolaPrimaryHalaHandoff::REWARD.inventory
    $game_system.encounter_disabled=true
    $player.autosave_steps=0
    if phase=="route2_beach_v01"
      A.need(A.position==[6011,15,24],"Beach phase did not load the post-Ekans location")
      H.scene(fence) do
        cut_census
        walk("route-ambush-to-crab")
        denied_crab
        walk("route-crab-to-west")
        Y.action(20,4,R,B,4)
        A.need([$game_map.width,$game_map.height]==[46,43] && $game_map.events.keys==[1],
          "Beach mounted another geometry or prematurely included NPCs/transfers")
        walk("kiosks-out")
        walk("kiosks-back")
        walk("sandy-closed-out")
        A.need(A.position==[6035,24,37] && $game_map.events.keys==[1],
          "Sandy Cave must be sealed on the first visit")
        walk("sandy-closed-back")
        Y.action(1,6,B,R,6)
      end
      A.need(File.binread(slot)==before && Dir.empty?(fence) && A.position==R &&
        $game_player.direction==6 && BlueAlolaPrimaryHalaHandoff::REWARD.inventory==prior &&
        Game.save("File A",safe:true),"Beach round trip changed unrelated save or inventory")
      mark=MARK
    else
      A.need(phase=="route2_beach_v01_cold" && A.position==R && $game_player.direction==6,
        "Beach return did not persist")
      H.scene(fence) do
        walk("route-west-to-crab")
        denied_crab
        walk("route-crab-to-west")
        Y.action(20,4,R,B,4)
        Y.action(1,6,B,R,6)
      end
      A.need(File.binread(slot)==before && Dir.empty?(fence) && BlueAlolaPrimaryHalaHandoff::REWARD.inventory==prior,
        "Beach map cold revisit changed unrelated state")
      mark=COLD
    end
    File.binwrite("Data/alola-home6027-#{phase}.txt",[nonce,mark,6011,1].join(","))
    puts mark
  rescue StandardError => e
    trace(e.full_message)
    File.binwrite("Data/alola-home6027-error.txt",e.full_message)
    exit! 1
  end

  def self.message(text)
    A.need(A.position==C && @lines.size<2,"unexpected headless Crabrawler dialog")
    @lines<<text
  end
end
