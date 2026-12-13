# frozen_string_literal: true
require_relative "alola_primary_v01_aether_counterattack_native"
require_relative "alola_primary_v01_aether_garden"
module AlolaPrimaryV01AetherGardenProbe
  T=BlueAlolaV01AetherGarden
  P=AlolaPrimaryV01AetherCounterattackProbe
  A=P::A
  J=P::J
  H=P::H
  N=P::N
  MARK="ALOLA_PRIMARY_V01_AETHER_GARDENS_NATIVE_OK"
  COLD="ALOLA_PRIMARY_V01_AETHER_GARDENS_REOPEN_OK"
  module Dialogue
    def say(text); J.show_for_qa { super(text) }; end
  end
  def self.walk(k)
    $player.autosave_steps=0
    File.readlines("Data/alola-primary-v01-aether-garden-#{k}.csv",chomp:true).each do |row|
      d,x,y=row.split(",").map { |v| Integer(v) }
      N.step(d,[6091,x,y])
    end
  end
  def self.pick(key)
    id,_,stand,face,*_=T::ITEMS.fetch(key)
    at=[6091,*stand]
    J::Y.action(id,face,at,at,face,timeout:255)
    T.outcome
  end
  def self.run(phase,nonce,saves,profile)
    AlolaPrimaryV01LillieProbe.ensure_stone_catalog
    A.need(BlueAlolaV01IkiGrandTrial.prepare_catalog! && BlueAlolaV01FirstNihilego.prepare_catalog! &&
      BlueAlolaV01SophoclesTrial.prepare_catalog! && T::C::F.prepare_catalog!,"Aether garden prior catalogs unavailable")
    slot=File.expand_path(SaveData.get_full_path("File A"))
    A.need(File.dirname(slot).casecmp?(saves) && Dir.children(saves)==[File.basename(slot)],"Aether garden save outside QA")
    old=File.binread(slot)
    doc=SaveData.read_from_file(slot)
    A.need(SaveData.valid?(doc),"Aether gardens need all three real 1F wins")
    SaveData.mark_values_as_unloaded
    Game.load(doc)
    AlolaIkiSeamSaveBoundary.install!
    A.need(T::C.install! && T.ready?,"Aether gardens north gate unbound")
    $game_system.encounter_disabled=true
    Input.singleton_class.prepend(J::DialogueInput)
    T.singleton_class.prepend(Dialogue)
    inv=T::INV.inventory
    box=File.join(profile,phase+"-fence")
    Dir.mkdir(box)
    if phase=="aether_garden_v01"
      A.need(A.position==[6089,23,3] && !T.briefed?,"gardens witness enters from wrong 1F door")
      H.scene(box) do
        J::Y.action(13,8,[6089,23,3],[6091,26,24],8,timeout:160)
        walk("hau")
        J::Y.action(2,8,[6091,27,23],[6091,27,23],8,timeout:255)
        A.need(T.outcome==:briefed && T.briefed?,"Hau did not recognize the north gardens")
        walk("west")
        A.need(pick(:west)==:obtained,"Aether west path lost its Full Heal")
        walk("east")
        A.need(pick(:east)==:obtained,"Aether east path lost its Full Heal")
        walk("mansion")
      end
      A.need(A.position==[6091,26,11] &&
        T::INV.inventory==inv.merge(FULLHEAL:inv.fetch(:FULLHEAL,0)+2),"Aether north courtyard crossed into mansion or changed items")
      mark=MARK
    elsif phase=="aether_garden_v01_cold"
      A.need(A.position==[6091,26,11] && T.briefed? &&
        [3,4].all? { |i| $game_self_switches[[6091,i,"A"]] },"garden items were not persisted")
      H.scene(box) do
        walk("back")
        J::Y.action(1,2,[6091,26,23],[6089,23,3],2,timeout:160)
      end
      A.need(A.position==[6089,23,3] && T::INV.inventory==inv,"Aether north roundtrip lands in wrong part of reception")
      mark=COLD
    else
      raise "unknown Aether garden phase"
    end
    A.need(File.binread(slot)==old && Dir.empty?(box),"Aether gardens modified a prior save")
    A.need(Game.save("File A",safe:true),"could not save Aether gardens") if mark==MARK
    File.binwrite("Data/alola-home6027-#{phase}.txt",[nonce,mark,6091,4].join(","))
    puts mark
  end
end
