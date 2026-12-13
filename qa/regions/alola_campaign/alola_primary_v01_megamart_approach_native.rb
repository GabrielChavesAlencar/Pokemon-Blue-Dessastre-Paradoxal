# frozen_string_literal: true
require_relative "alola_primary_v01_aether_house_skull_native"
require_relative "alola_primary_v01_megamart_approach"

module AlolaPrimaryV01MegamartApproachProbe
  T=BlueAlolaV01MegamartApproach
  P=AlolaPrimaryV01AetherHouseSkullProbe
  C=AlolaPrimaryV01AetherApproachProbe
  A=P::A
  J=P::J
  H=P::H
  N=P::N
  MARK="ALOLA_PRIMARY_V01_ROUTE14_ACEROLA_MEGAMART_NATIVE_OK"
  COLD="ALOLA_PRIMARY_V01_ROUTE14_ACEROLA_MEGAMART_REOPEN_OK"
  module Dialogue
    def say(line); J.show_for_qa { super(line) }; end
  end
  def self.walk(tag)
    $player.autosave_steps=0
    File.readlines("Data/alola-primary-v01-megamart-approach-#{tag}.csv",chomp:true).each do |row|
      m,d,x,y=row.split(",").map { |v| Integer(v) }
      N.step(d,[m,x,y])
    end
  end
  def self.port(key)
    m,_,i,_,at,d,_,dst=T::PORTS.fetch(key)
    J::Y.action(i,d,[m,*at],dst[1,3],dst[4],timeout:100)
  end
  def self.acerola
    at=[6023,18,2]
    J::Y.action(3,2,at,at,2,timeout:120)
    T.outcome
  end
  def self.door
    at=[6066,28,18]
    J::Y.action(2,8,at,at,8,timeout:100)
    T.outcome
  end
  def self.run(phase,nonce,saves,profile)
    AlolaPrimaryV01LillieProbe.ensure_stone_catalog
    A.need(BlueAlolaV01IkiGrandTrial.prepare_catalog! && BlueAlolaV01FirstNihilego.prepare_catalog! &&
      BlueAlolaV01SophoclesTrial.prepare_catalog!,"Megamart precursor items not registered")
    slot=File.expand_path(SaveData.get_full_path("File A"))
    A.need(File.dirname(slot).casecmp?(saves) && Dir.children(saves)==[File.basename(slot)],"Rota 14 save outside QA")
    old=File.binread(slot)
    doc=SaveData.read_from_file(slot)
    A.need(SaveData.valid?(doc),"Route 14 must follow Lillie rescue")
    SaveData.mark_values_as_unloaded
    Game.load(doc)
    AlolaIkiSeamSaveBoundary.install!
    $game_system.encounter_disabled=true
    Input.singleton_class.prepend(J::DialogueInput)
    T.singleton_class.prepend(Dialogue)
    inv=T::INV.inventory
    box=File.join(profile,phase+"-fence")
    Dir.mkdir(box)
    if phase=="megamart_approach_v01"
      A.need(A.position==[6067,35,19] && T.ready? && !T.instructed?,"Route 14 did not start from authentic Aether House")
      H.scene(box) do
        P.walk("exit")
        C.port(:out_yard)
        C.walk("east-return")
        C.port(:out_route)
        walk("tapu-south")
        port(:into_route)
        walk("route-acerola")
        A.need(acerola==:instructed && acerola==:already_instructed,"Acerola directions unavailable")
        walk("route-pot")
        at=[6023,40,13]
        J.show_for_qa { J::Y.action(4,8,at,at,8,timeout:115) }
        A.need($game_self_switches[[6023,4,"A"]],"Max Potion remained uncollected after native pickup")
        walk("route-mart")
        port(:into_mart)
        walk("mart-door")
        A.need(door==:sealed,"Megamart interior became accessible before validated construction")
      end
      expected=inv.merge(:MAXPOTION=>inv.fetch(:MAXPOTION,0)+1)
      A.need(T::INV.inventory==expected,"Route 14 land pickup changed wrong item")
      marker=MARK
    elsif phase=="megamart_approach_v01_cold"
      A.need(A.position==[6066,28,18] && T.instructed?,"Acerola route ledger did not reopen")
      H.scene(box) do
        walk("mart-return")
        port(:out_mart)
        walk("route-return")
        port(:out_route)
        port(:into_route)
        walk("route-acerola")
        A.need(acerola==:already_instructed,"Acerola guide replayed after saving")
      end
      A.need(A.position==[6023,18,2] && T::INV.inventory==inv,"Megamart re-open changed inventory")
      marker=COLD
    else
      raise "unknown Megamart approach phase"
    end
    A.need(T.instructed? && File.binread(slot)==old && Dir.empty?(box),"Megamart altered inherited proof")
    A.need(Game.save("File A",safe:true),"could not save Megamart approach") if marker==MARK
    File.binwrite("Data/alola-home6027-#{phase}.txt",[nonce,marker,6066,2].join(","))
    puts marker
  end
end
