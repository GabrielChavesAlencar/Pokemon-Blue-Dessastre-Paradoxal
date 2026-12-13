# frozen_string_literal: true
require_relative "alola_primary_v01_poni_berry_piles_native"
require_relative "alola_primary_v01_ancient_poni_path"
module AlolaPrimaryV01AncientPoniPathProbe
  T=BlueAlolaV01AncientPoniPath
  P=AlolaPrimaryV01PoniBerryPilesProbe
  A=P::A
  H=P::H
  J=P::J
  N=P::N
  MARK="ALOLA_PRIMARY_V01_ANCIENT_PONI_HAPU_NATIVE_OK"
  COLD="ALOLA_PRIMARY_V01_ANCIENT_PONI_HAPU_REOPEN_OK"
  module Dialogue
    def say(text); J.show_for_qa { super(text) }; end
  end
  def self.walk(tag)
    $player.autosave_steps=0
    File.readlines("Data/alola-primary-v01-ancient-poni-#{tag}.csv",chomp:true).each do |line|
      d,x,y=line.split(",").map { |v| Integer(v) }
      N.step(d,[6075,x,y])
    end
  end
  def self.press(tag)
    id,_,st,*_=T::ACTORS.fetch(tag)
    at=[6075,*st]
    J::Y.action(id,8,at,at,8,timeout:255)
    T.outcome
  end
  def self.run(phase,nonce,saves,profile)
    AlolaPrimaryV01LillieProbe.ensure_stone_catalog
    A.need(BlueAlolaV01IkiGrandTrial.prepare_catalog! && BlueAlolaV01FirstNihilego.prepare_catalog! &&
      BlueAlolaV01SophoclesTrial.prepare_catalog! && T::P::P::Q::M::B::C::F.prepare_catalog!,"Ancient Poni prior catalog unavailable")
    slot=File.expand_path(SaveData.get_full_path("File A"))
    A.need(File.dirname(slot).casecmp?(saves) && Dir.children(saves)==[File.basename(slot)],"Ancient Poni save outside QA")
    old=File.binread(slot)
    doc=SaveData.read_from_file(slot)
    A.need(SaveData.valid?(doc),"Ancient Poni requires authentic prior Wilds save")
    SaveData.mark_values_as_unloaded
    Game.load(doc)
    AlolaIkiSeamSaveBoundary.install!
    $game_system.encounter_disabled=true
    Input.singleton_class.prepend(J::DialogueInput)
    T.singleton_class.prepend(Dialogue)
    inv=T::P::P::INV.inventory
    box=File.join(profile,phase+"-fence")
    Dir.mkdir(box)
    if phase=="ancient_poni_path_v01"
      A.need(A.position==[6074,50,41] && T.state==0,"Ancient Poni began outside its wild gate")
      H.scene(box) do
        N.step(4,[6074,49,41])
        J::Y.action(17,6,[6074,49,41],[6075,2,31],6,timeout:160)
        walk(:hapu)
        A.need(press(:hapu)==:introduced && !T.coast_ready?,"Hapu skipped her search or the grandmother")
        walk(:grandma)
        A.need(press(:grandma)==:guided && press(:grandma)==:already_guided && T.coast_ready?,
          "Hapu's grandmother did not record the Ruins of Hope direction")
        walk(:south)
      end
      A.need(A.position==[6075,27,41],"Ancient Poni east or south bypassed its verified boundary")
      mark=MARK
    elsif phase=="ancient_poni_path_v01_cold"
      A.need(A.position==[6075,27,41] && T.coast_ready? && [2,3].all? { |i| $game_self_switches[[6075,i,"A"]] },
        "Hapu and Mudsdale reappeared after scene completion")
      H.scene(box) do
        walk(:return)
        J::Y.action(1,4,[6075,2,31],[6074,49,41],4,timeout:160)
      end
      A.need(A.position==[6074,49,41],"Ancient Poni return wrong western gate")
      mark=COLD
    else
      raise "unknown Ancient Poni phase"
    end
    A.need(T::P::P::INV.inventory==inv && File.binread(slot)==old && Dir.empty?(box),"Ancient Poni altered older progress")
    A.need(Game.save("File A",safe:true),"could not save Ancient Poni") if mark==MARK
    File.binwrite("Data/alola-home6027-#{phase}.txt",[nonce,mark,6075,4].join(","))
    puts mark
  end
end
