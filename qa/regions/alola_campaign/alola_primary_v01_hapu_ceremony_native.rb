# frozen_string_literal: true
require_relative "alola_primary_v01_poni_stone_puzzle_native"
require_relative "alola_primary_v01_hapu_ceremony"
module AlolaPrimaryV01HapuCeremonyProbe
  T=BlueAlolaV01HapuCeremony
  P=AlolaPrimaryV01PoniStonePuzzleProbe
  F=BlueAlolaV01CharizardGlide
  A=P::A
  J=P::J
  H=P::H
  N=P::N
  MARK="ALOLA_PRIMARY_V01_HAPU_CEREMONY_FLIGHT_NATIVE_OK"
  COLD="ALOLA_PRIMARY_V01_HAPU_CEREMONY_FLIGHT_REOPEN_OK"
  module Dialogue
    def say(text); J.show_for_qa { super(text) }; end
  end
  def self.walk(tag)
    $player.autosave_steps=0
    File.readlines("Data/alola-primary-v01-hapu-ceremony-#{tag}.csv",chomp:true).each do |line|
      d,x,y=line.split(",").map { |v| Integer(v) }
      N.step(d,[6108,x,y])
    end
  end
  def self.hapu
    J::Y.action(6,8,[6108,29,8],[6108,29,8],8,timeout:255)
    T.outcome
  end
  def self.run(phase,nonce,saves,profile)
    AlolaPrimaryV01LillieProbe.ensure_stone_catalog
    A.need(BlueAlolaV01IkiGrandTrial.prepare_catalog! && BlueAlolaV01FirstNihilego.prepare_catalog! &&
      BlueAlolaV01SophoclesTrial.prepare_catalog! && T::M::B::C::F.prepare_catalog!,"Hapu prior catalog unavailable")
    slot=File.expand_path(SaveData.get_full_path("File A"))
    A.need(File.dirname(slot).casecmp?(saves) && Dir.children(saves)==[File.basename(slot)],"Hapu save outside QA")
    old=File.binread(slot)
    doc=SaveData.read_from_file(slot)
    A.need(SaveData.valid?(doc),"Hapu ceremony requires solved Machamp blocks")
    SaveData.mark_values_as_unloaded
    Game.load(doc)
    AlolaIkiSeamSaveBoundary.install!
    A.need(T::T.install!,"Hapu native ruins hooks not bound")
    $game_system.encounter_disabled=true
    Input.singleton_class.prepend(J::DialogueInput)
    T.singleton_class.prepend(Dialogue)
    F.singleton_class.prepend(Dialogue)
    inv=T::M::B::G::INV.inventory
    box=File.join(profile,phase+"-fence")
    Dir.mkdir(box)
    if phase=="hapu_ceremony_v01"
      A.need(A.position==[6108,29,13] && T::T.solved? && !T.witnessed?,"Hapu ceremony ready before puzzle")
      H.scene(box) do
        walk(:hapu)
        A.need(hapu==:witnessed && hapu==:already_witnessed && T.witnessed? && T.plan.uniq.size==3,
          "Hapu ceremony repeated or aimed at the wrong flute")
        walk(:exit)
        J::Y.action(3,2,[6108,29,13],[6108,9,4],2,timeout:160)
        walk(:foyer)
        J::Y.action(1,2,[6108,9,25],[6077,28,12],2,timeout:160)
        count=$stats.fly_count
        A.need(F.available.include?(6009) && F.fly(6009) && A.position==[6009,16,38] &&
          $stats.fly_count==count+1,"Charizard did not land at the actual visited Seafolk dock")
      end
      mark=MARK
    elsif phase=="hapu_ceremony_v01_cold"
      A.need(T.witnessed? && T::T.solved? && $game_temp.fly_destination.nil?,"Hapu or flight state changed on reopen")
      mark=COLD
    else
      raise "unknown Hapu ceremony phase"
    end
    A.need(A.position==[6009,16,38] && T::M::B::G::INV.inventory==inv && File.binread(slot)==old && Dir.empty?(box),
      "Hapu ceremony awarded her own stone to player or altered old save")
    A.need(Game.save("File A",safe:true),"could not save Hapu return") if mark==MARK
    File.binwrite("Data/alola-home6027-#{phase}.txt",[nonce,mark,6009,7].join(","))
    puts mark
  end
end
