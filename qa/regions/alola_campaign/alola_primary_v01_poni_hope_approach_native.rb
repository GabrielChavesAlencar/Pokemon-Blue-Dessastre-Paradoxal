# frozen_string_literal: true
require_relative "alola_primary_v01_machamp_shove_native"
require_relative "alola_primary_v01_poni_hope_approach"
module AlolaPrimaryV01PoniHopeApproachProbe
  T=BlueAlolaV01PoniHopeApproach
  P=AlolaPrimaryV01MachampShoveProbe
  A=P::A
  H=P::H
  J=P::J
  N=P::N
  MARK="ALOLA_PRIMARY_V01_PONI_COAST_HOPE_APPROACH_NATIVE_OK"
  COLD="ALOLA_PRIMARY_V01_PONI_COAST_HOPE_APPROACH_REOPEN_OK"
  module Dialogue
    def say(text); J.show_for_qa { super(text) }; end
  end
  def self.walk(tag,mid)
    $player.autosave_steps=0
    File.readlines("Data/alola-primary-v01-poni-hope-approach-#{tag}.csv",chomp:true).each do |d|
      face,x,y=d.split(",").map { |v| Integer(v) }
      N.step(face,[mid,x,y])
    end
  end
  def self.lillie
    J::Y.action(2,8,[6077,28,25],[6077,28,25],8,timeout:255)
    T.outcome
  end
  def self.run(phase,nonce,saves,profile)
    AlolaPrimaryV01LillieProbe.ensure_stone_catalog
    A.need(BlueAlolaV01IkiGrandTrial.prepare_catalog! && BlueAlolaV01FirstNihilego.prepare_catalog! &&
      BlueAlolaV01SophoclesTrial.prepare_catalog! && T::M::P::P::P::Q::M::B::C::F.prepare_catalog!,"Poni coast prior catalog unavailable")
    slot=File.expand_path(SaveData.get_full_path("File A"))
    A.need(File.dirname(slot).casecmp?(saves) && Dir.children(saves)==[File.basename(slot)],"Poni coast save outside QA")
    old=File.binread(slot)
    doc=SaveData.read_from_file(slot)
    A.need(SaveData.valid?(doc),"Poni coast requires authentic Machamp license")
    SaveData.mark_values_as_unloaded
    Game.load(doc)
    AlolaIkiSeamSaveBoundary.install!
    A.need(T::M.install! && T.ready?,"Poni coast native gate unavailable")
    $game_system.encounter_disabled=true
    Input.singleton_class.prepend(J::DialogueInput)
    T.singleton_class.prepend(Dialogue)
    inv=T::M::P::P::P::INV.inventory
    box=File.join(profile,phase+"-fence")
    Dir.mkdir(box)
    if phase=="poni_hope_approach_v01"
      A.need(A.position==[6075,27,41] && !T.briefed?,"Hope approach must begin from Hapu's route")
      H.scene(box) do
        N.step(8,[6075,27,40])
        J::Y.action(5,2,[6075,27,40],[6076,22,8],2,timeout:160)
        walk(:coast_east,6076)
        J::Y.action(2,6,[6076,49,15],[6077,2,21],6,timeout:160)
        walk(:lillie,6077)
        A.need(lillie==:briefed && lillie==:already_briefed,"Lillie's greeting at Hope entrance repeated")
        walk(:ruin_door,6077)
      end
      A.need(A.position==[6077,28,12] && T.briefed?,"Poni walk did not reach the closed shrine")
      mark=MARK
    elsif phase=="poni_hope_approach_v01_cold"
      A.need(A.position==[6077,28,12] && T.briefed?,"Hope route or briefing lost on reopen")
      H.scene(box) do
        walk(:ruin_back,6077)
        J::Y.action(1,4,[6077,2,21],[6076,49,15],4,timeout:160)
        walk(:coast_west,6076)
        J::Y.action(1,8,[6076,22,8],[6075,27,40],8,timeout:160)
      end
      A.need(A.position==[6075,27,40] && !T::M.mounted?,"coast returned to the wrong path")
      mark=COLD
    else
      raise "unknown Poni Hope exterior phase"
    end
    A.need(T::M::P::P::P::INV.inventory==inv && File.binread(slot)==old && Dir.empty?(box),"Poni coast changed an older save")
    A.need(Game.save("File A",safe:true),"could not save Hope exterior") if mark==MARK
    File.binwrite("Data/alola-home6027-#{phase}.txt",[nonce,mark,6077,3].join(","))
    puts mark
  end
end
