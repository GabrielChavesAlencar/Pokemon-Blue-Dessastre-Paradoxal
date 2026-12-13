# frozen_string_literal: true
require_relative "alola_primary_v01_ultra_warp_ride_native"
require_relative "alola_primary_v01_megalo_tower"
module AlolaPrimaryV01MegaloTowerProbe
  T=BlueAlolaV01MegaloTower
  P=AlolaPrimaryV01UltraWarpRideProbe
  A=P::A
  H=P::H
  J=P::J
  N=P::N
  MARK="ALOLA_PRIMARY_V01_MEGALO_TOWER_ELEVATOR_NATIVE_OK"
  COLD="ALOLA_PRIMARY_V01_MEGALO_TOWER_ELEVATOR_REOPEN_OK"
  def self.walk(tag)
    $player.autosave_steps=0
    File.readlines("Data/alola-primary-v01-megalo-tower-#{tag}.csv",chomp:true).each do |row|
      d,x,y=row.split(",").map { |v| Integer(v) }
      N.step(d,[6093,x,y])
    end
  end
  def self.port(tag)
    map,_,id,_,at,dir,_,dest=T::PORTS.fetch(tag)
    J::Y.action(id,dir,[map,*at],dest[1,3],dest[4],timeout:170)
  end
  def self.run(phase,nonce,saves,profile)
    AlolaPrimaryV01LillieProbe.ensure_stone_catalog
    A.need(BlueAlolaV01IkiGrandTrial.prepare_catalog! && BlueAlolaV01FirstNihilego.prepare_catalog! &&
      BlueAlolaV01SophoclesTrial.prepare_catalog! && T::U::T::F.prepare_catalog! && T::U::T::M::B::C::F.prepare_catalog!,
      "Megalo tower prior catalog unavailable")
    slot=File.expand_path(SaveData.get_full_path("File A"))
    A.need(File.dirname(slot).casecmp?(saves) && Dir.children(saves)==[File.basename(slot)],"Megalo tower save outside QA")
    old=File.binread(slot)
    doc=SaveData.read_from_file(slot)
    A.need(SaveData.valid?(doc),"Megalo tower requires actual white hole and plaza")
    SaveData.mark_values_as_unloaded
    Game.load(doc)
    AlolaIkiSeamSaveBoundary.install!
    $game_system.encounter_disabled=true
    inv=T::U::T::INV.inventory
    box=File.join(profile,phase+"-fence")
    Dir.mkdir(box)
    if phase=="megalo_tower_v01"
      A.need(A.position==[6092,26,11] && T.ready?,"Megalo tower not attached to plaza")
      H.scene(box) do
        port(:into_tower)
        walk(:elevator)
        port(:up)
        walk(:platform)
      end
      A.need(A.position==[6093,15,43],"Megalo tower bypassed elevator or wrong platform")
      mark=MARK
    elsif phase=="megalo_tower_v01_cold"
      A.need(A.position==[6093,15,43] && T.ready?,"Megalo Tower platform did not survive reopening")
      H.scene(box) do
        walk(:from_platform)
        port(:down)
        walk(:from_elevator)
        port(:into_city)
      end
      A.need(A.position==[6092,26,11],"Megalo tower roundtrip did not reach city")
      mark=COLD
    else
      raise "unknown Megalo Tower phase"
    end
    A.need(T::U::T::INV.inventory==inv && File.binread(slot)==old && Dir.empty?(box),"Megalo Tower changed earlier state")
    A.need(Game.save("File A",safe:true),"could not save Megalo Tower checkpoint") if mark==MARK
    File.binwrite("Data/alola-home6027-#{phase}.txt",[nonce,mark,6093,3].join(","))
    puts mark
  end
end
