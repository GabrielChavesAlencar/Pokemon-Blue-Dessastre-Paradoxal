# frozen_string_literal: true
require_relative "alola_primary_v01_aether_depart_poni_native"
require_relative "alola_primary_v01_poni_wilds"
module AlolaPrimaryV01PoniWildsProbe
  T=BlueAlolaV01PoniWilds
  P=AlolaPrimaryV01AetherDepartPoniProbe
  A=P::A
  H=P::H
  N=P::N
  J=P::J
  MARK="ALOLA_PRIMARY_V01_PONI_WILDS_BEACH_NATIVE_OK"
  COLD="ALOLA_PRIMARY_V01_PONI_WILDS_BEACH_REOPEN_OK"
  def self.walk(k)
    $player.autosave_steps=0
    File.readlines("Data/alola-primary-v01-poni-wilds-#{k}.csv",chomp:true).each do |row|
      d,x,y=row.split(",").map { |v| Integer(v) }
      N.step(d,[6074,x,y])
    end
  end
  def self.run(phase,nonce,saves,profile)
    AlolaPrimaryV01LillieProbe.ensure_stone_catalog
    A.need(BlueAlolaV01IkiGrandTrial.prepare_catalog! && BlueAlolaV01FirstNihilego.prepare_catalog! &&
      BlueAlolaV01SophoclesTrial.prepare_catalog! && T::P::Q::M::B::C::F.prepare_catalog!,"Poni Wilds prior catalog unavailable")
    slot=File.expand_path(SaveData.get_full_path("File A"))
    A.need(File.dirname(slot).casecmp?(saves) && Dir.children(saves)==[File.basename(slot)],"Poni Wilds save outside QA")
    old=File.binread(slot)
    doc=SaveData.read_from_file(slot)
    A.need(SaveData.valid?(doc),"Poni Wilds needs authentic Mina clue")
    SaveData.mark_values_as_unloaded
    Game.load(doc)
    AlolaIkiSeamSaveBoundary.install!
    $game_system.encounter_disabled=true
    inv=T::P::INV.inventory
    box=File.join(profile,phase+"-fence")
    Dir.mkdir(box)
    if phase=="poni_wilds_v01"
      A.need(A.position==[6009,26,1] && T.ready?,"Poni Wilds must start from Mina's signed northern exit")
      H.scene(box) do
        N.step(2,[6009,26,2])
        J::Y.action(4,8,[6009,26,2],[6074,20,34],8,timeout:160)
        walk("beach")
        J::Y.action(2,4,[6074,3,25],[6073,49,35],4,timeout:160)
        J::Y.action(1,6,[6073,49,35],[6074,3,25],6,timeout:160)
        walk("village")
        J::Y.action(1,2,[6074,20,34],[6009,26,2],2,timeout:160)
        J::Y.action(4,8,[6009,26,2],[6074,20,34],8,timeout:160)
        walk("east")
      end
      A.need(A.position==[6074,50,41] && !File.file?("Data/Map6075.rxdata"),"Poni geometry cannot open Ancient Poni Path early")
      mark=MARK
    elsif phase=="poni_wilds_v01_cold"
      A.need(A.position==[6074,50,41] && T.ready? && !File.file?("Data/Map6075.rxdata"),
        "Poni Wilds did not preserve the approved boundary on reopen")
      mark=COLD
    else
      raise "unknown Poni Wilds phase"
    end
    A.need(T::P::INV.inventory==inv && File.binread(slot)==old && Dir.empty?(box),"Poni path rewrote an earlier save")
    A.need(Game.save("File A",safe:true),"could not save Poni Wilds") if mark==MARK
    File.binwrite("Data/alola-home6027-#{phase}.txt",[nonce,mark,6074,2].join(","))
    puts mark
  end
end
