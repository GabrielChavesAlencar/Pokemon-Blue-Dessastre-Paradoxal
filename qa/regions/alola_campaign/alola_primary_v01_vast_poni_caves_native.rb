# frozen_string_literal: true
require_relative "alola_primary_v01_vast_poni_entry_native"
require_relative "alola_primary_v01_vast_poni_caves"
module AlolaPrimaryV01VastPoniCavesProbe
  T=BlueAlolaV01VastPoniCaves
  P=AlolaPrimaryV01VastPoniEntryProbe
  A=P::A
  J=P::J
  H=P::H
  N=P::N
  MARK="ALOLA_PRIMARY_V01_VAST_PONI_GALLERIES_NATIVE_OK"
  COLD="ALOLA_PRIMARY_V01_VAST_PONI_GALLERIES_REOPEN_OK"
  def self.walk(t,m)
    $player.autosave_steps=0
    File.readlines("Data/alola-primary-v01-vast-poni-caves-#{t}.csv",chomp:true).each do |row|
      d,x,y=row.split(",").map { |v| Integer(v) }
      N.step(d,[m,x,y])
    end
  end
  def self.run(phase,nonce,saves,profile)
    AlolaPrimaryV01LillieProbe.ensure_stone_catalog
    A.need(BlueAlolaV01IkiGrandTrial.prepare_catalog! && BlueAlolaV01FirstNihilego.prepare_catalog! &&
      BlueAlolaV01SophoclesTrial.prepare_catalog! && T::E::G::F.prepare_catalog! && T::E::M::B::C::F.prepare_catalog!,
      "Vast Poni galleries catalog unavailable")
    slot=File.expand_path(SaveData.get_full_path("File A"))
    A.need(File.dirname(slot).casecmp?(saves) && Dir.children(saves)==[File.basename(slot)],"Canyon gallery save outside QA")
    old=File.binread(slot)
    doc=SaveData.read_from_file(slot)
    A.need(SaveData.valid?(doc),"Vast Poni galleries need actual Lillie heal and Poipole")
    SaveData.mark_values_as_unloaded
    Game.load(doc)
    AlolaIkiSeamSaveBoundary.install!
    $game_system.encounter_disabled=true
    inv=T::E::INV.inventory
    box=File.join(profile,phase+"-fence")
    Dir.mkdir(box)
    if phase=="vast_poni_caves_v01"
      A.need(A.position==[6079,15,29] && T.state==0,"Canyon galleries opened before first sector")
      H.scene(box) do
        walk(:outside_first,6079)
        J::Y.action(5,8,[6079,16,29],[6109,5,20],8,timeout:160)
        walk(:first,6109)
        J::Y.action(2,8,[6109,27,11],[6079,14,18],6,timeout:160)
        A.need(T.state==1,"first gallery did not reach the isolated intermediate ledge")
        J::Y.action(7,6,[6079,14,18],[6109,4,41],8,timeout:160)
        walk(:second,6109)
        J::Y.action(4,8,[6109,28,34],[6079,37,30],2,timeout:160)
        A.need(T.galleries_cleared?,"second gallery did not reach its own upper ledge")
        J::Y.action(8,2,[6079,37,30],[6109,28,34],2,timeout:160)
        J::Y.action(4,8,[6109,28,34],[6079,37,30],2,timeout:160)
        walk(:upper,6079)
      end
      A.need(A.position==[6079,43,6] && T.galleries_cleared?,"Vast Poni gallery route bypassed the sealed trial")
      mark=MARK
    elsif phase=="vast_poni_caves_v01_cold"
      A.need(A.position==[6079,43,6] && T.galleries_cleared?,"Vast Poni ledge or traversal did not survive reopening")
      mark=COLD
    else
      raise "unknown Vast Poni galleries phase"
    end
    A.need(T::E::INV.inventory==inv && File.binread(slot)==old && Dir.empty?(box),"Canyon galleries modified prior saves")
    A.need(Game.save("File A",safe:true),"could not save Vast Poni galleries") if mark==MARK
    File.binwrite("Data/alola-home6027-#{phase}.txt",[nonce,mark,6109,4].join(","))
    puts mark
  end
end
