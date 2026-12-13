# frozen_string_literal: true
require_relative "alola_primary_v01_route3_seam_native"
require_relative "alola_primary_v01_meadow_path"

module AlolaPrimaryV01MeadowPathProbe
  M=BlueAlolaV01MeadowPath
  R=AlolaPrimaryV01Route3SeamProbe
  J=R::J
  A=R::A
  N=R::N
  ARRIVAL=[6012,1,13].freeze
  MARK="ALOLA_PRIMARY_V01_MEADOW_PATH_NATIVE_OK"
  COLD="ALOLA_PRIMARY_V01_MEADOW_PATH_REOPEN_OK"
  module Narration
    def tell(line)
      AlolaPrimaryV01MeadowPathProbe::J.show_for_qa { super(line) }
    end
  end
  def self.walk(tag)
    # The proof runs several return trips in one boot; don't reach the ordinary autosave interval.
    $player.autosave_steps=0
    File.readlines("Data/alola-primary-v01-meadow-path-#{tag}.csv",chomp:true).each do |line|
      dir,id,x,y=line.split(",").map { |v| Integer(v) }
      N.step(dir,[id,x,y])
    end
  end
  def self.port(key,blocked:false)
    map,_,id,_,stand,direction,_,args=M::PORTS.fetch(key)
    from=[map,*stand]
    J::Y.action(id,direction,from,blocked ? from : args[1,3],blocked ? direction : args[4],timeout:75)
  end
  def self.return_circuit
    port(:out_cave)
    walk("back-meadow")
    port(:into_route)
    port(:into_meadow)
  end
  def self.run(phase,nonce,saves,profile)
    AlolaPrimaryV01LillieProbe.ensure_stone_catalog
    slot=File.expand_path(SaveData.get_full_path("File A"))
    A.need(File.dirname(slot).casecmp?(saves) && Dir.children(saves)==[File.basename(slot)],"Meadow save outside QA")
    old=File.binread(slot)
    save=SaveData.read_from_file(slot)
    A.need(SaveData.valid?(save),"invalid Route 3 predecessor")
    SaveData.mark_values_as_unloaded
    Game.load(save)
    A.need(M.ready? && M.state && !M.into_cave? && !M.into_meadow?,"unguarded or missing Meadow corridor")
    AlolaIkiSeamSaveBoundary.install!
    $player.autosave_steps=0
    $game_system.encounter_disabled=true
    Input.singleton_class.prepend(J::DialogueInput)
    M.singleton_class.prepend(Narration)
    fence=File.join(profile,phase+"-fence")
    Dir.mkdir(fence)
    bag=BlueAlolaV01VerdantReward::INV.inventory
    team=AlolaPrimaryV01Route2ReconProbe.roster_signature
    case phase
    when "meadow_path_v01"
      A.need(A.position==ARRIVAL && !M.state["asked_lillie"],"Meadow starts after the wrong predecessor")
      J::H.scene(fence) do
        walk("route3")
        port(:into_meadow)
        walk("skip-lillie")
        port(:into_cave,blocked:true)
        walk("to-lillie")
        J::Y.action(2,8,[6036,43,10],[6036,43,10],8,timeout:75)
        A.need(M.state["asked_lillie"],"real Lillie dialogue did not start the search")
        walk("burrow")
        port(:into_cave)
        walk("rope")
        walk("nebby")
        walk("back-cave")
        return_circuit
      end
      marker=MARK
    when "meadow_path_v01_cold"
      A.need(A.position==[6036,46,10] && M.state["asked_lillie"],"Lillie story receipt lost on reopening")
      J::H.scene(fence) do
        walk("skip-lillie")
        port(:into_cave)
        return_circuit
      end
      marker=COLD
    else
      raise "unknown Meadow phase"
    end
    A.need(A.position==[6036,46,10] && M.state["asked_lillie"] &&
      BlueAlolaV01VerdantReward::INV.inventory==bag && AlolaPrimaryV01Route2ReconProbe.roster_signature==team &&
      Dir.empty?(fence) && File.binread(slot)==old && !File.exist?("Data/Map6038.rxdata"),
      "Meadow path changed a predecessor save, bag or team, or opened Kala'e")
    A.need(Game.save("File A",safe:true),"could not save Meadow progress") if marker==MARK
    File.binwrite("Data/alola-home6027-#{phase}.txt",[nonce,marker,6036,4].join(","))
    puts marker
  end
end
