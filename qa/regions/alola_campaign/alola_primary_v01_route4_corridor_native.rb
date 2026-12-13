# frozen_string_literal: true
require_relative "alola_primary_v01_heahea_story_native"
require_relative "alola_primary_v01_route4_corridor"

module AlolaPrimaryV01Route4CorridorProbe
  R=BlueAlolaV01Route4Corridor
  H=AlolaPrimaryV01HeaheaStoryProbe
  J=H::J
  N=H::N
  A=H::A
  GATE=[6003,26,39].freeze
  NORTH=[6003,27,3].freeze
  MARK="ALOLA_PRIMARY_V01_ROUTE4_AKALA_CORRIDOR_NATIVE_OK"
  COLD="ALOLA_PRIMARY_V01_ROUTE4_AKALA_CORRIDOR_REOPEN_OK"
  def self.walk(tag)
    $player.autosave_steps=0
    mid={"from-hotel"=>6002,"to-valley"=>6013,"to-town"=>6013}.fetch(tag,6003)
    File.readlines("Data/alola-primary-v01-route4-#{tag}.csv",chomp:true).each do |line|
      dir,x,y=line.split(",").map { |v| Integer(v) }
      N.step(dir,[mid,x,y])
    end
  end
  def self.port(key,blocked:false)
    map,_,i,_,stand,face,_,args=R::PORTS.fetch(key)
    at=[map,*stand]
    J::Y.action(i,face,at,blocked ? at : args[1,3],blocked ? face : args[4],timeout:80)
  end
  def self.walk_north
    N.step(8,[6003,26,38])
    N.step(8,[6003,26,37])
    walk("town-north")
  end
  def self.run(phase,nonce,saves,profile)
    AlolaPrimaryV01LillieProbe.ensure_stone_catalog
    A.need(BlueAlolaV01IkiGrandTrial.prepare_catalog!,"Ride Pager missing")
    slot=File.expand_path(SaveData.get_full_path("File A"))
    A.need(File.dirname(slot).casecmp?(saves) && Dir.children(saves)==[File.basename(slot)],"Route 4 save outside QA")
    before=File.binread(slot)
    save=SaveData.read_from_file(slot)
    A.need(SaveData.valid?(save),"invalid Heahea predecessor")
    SaveData.mark_values_as_unloaded
    Game.load(save)
    A.need(R.ready? && R.unlocked? && !R.into_route4?,"wrong Route 4 start or direct warp")
    AlolaIkiSeamSaveBoundary.install!
    $player.autosave_steps=0
    $game_system.encounter_disabled=true
    box=File.join(profile,phase+"-fence")
    Dir.mkdir(box)
    mark=R::H.state
    bag=R::H::INV.inventory
    case phase
    when "route4_corridor_v01"
      A.need(A.position==[6002,25,16],"Route 4 did not start after Lillie's directions")
      J::H.scene(box) do
        walk("from-hotel")
        field=R::H::FIELD
        snapshot=$PokemonGlobal.instance_variable_get(field)
        begin
          $PokemonGlobal.instance_variable_set(field,mark.merge("heahea"=>"guest_rewarded").freeze)
          port(:into_route4,blocked:true)
        ensure
          $PokemonGlobal.instance_variable_set(field,snapshot)
        end
        port(:into_route4)
        walk("to-valley")
        port(:into_valley)
        port(:out_valley)
        walk("to-town")
        port(:into_town)
        walk("town-gate")
        A.need(A.position==GATE && !$game_player.passable?(26,39,8),"Paniola's drawn fence was already open")
        J::Y.action(2,8,GATE,GATE,8,timeout:75)
        A.need($game_self_switches[[6003,2,"A"]]==true && $game_player.passable?(26,39,8),
          "Paniola gate did not release its drawn opening")
        walk_north
      end
      marker=MARK
    when "route4_corridor_v01_cold"
      A.need(A.position==NORTH && $game_self_switches[[6003,2,"A"]]==true,"Paniola gate lost after save reload")
      J::H.scene(box) do
        walk("town-back")
        port(:out_town)
        port(:into_town)
        walk("town-gate")
        walk_north
      end
      marker=COLD
    else
      raise "unknown Route 4 phase"
    end
    A.need(A.position==NORTH && R::H.state==mark && R::H::INV.inventory==bag &&
      File.binread(slot)==before && Dir.empty?(box) && !File.exist?("Data/Map6043.rxdata"),
      "Route 4 corridor changed allied state, save or opened Ranch")
    A.need(Game.save("File A",safe:true),"could not save Paniola arrival") if marker==MARK
    File.binwrite("Data/alola-home6027-#{phase}.txt",[nonce,marker,6003,6].join(","))
    puts marker
  end
end
