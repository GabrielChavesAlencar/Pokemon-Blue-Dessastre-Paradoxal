# frozen_string_literal: true
require_relative "alola_primary_v01_ulaula_arrival_native"
require_relative "alola_primary_v01_malie_library"
module AlolaPrimaryV01MalieLibraryProbe
  T=BlueAlolaV01MalieLibrary
  P=AlolaPrimaryV01UlaulaArrivalProbe
  A=P::A
  J=P::J
  H=P::H
  N=P::N
  MARK="ALOLA_PRIMARY_V01_MALIE_LIBRARY_ACEROLA_NATIVE_OK"
  COLD="ALOLA_PRIMARY_V01_MALIE_LIBRARY_ACEROLA_REOPEN_OK"
  module Dialogue
    def say(text); J.show_for_qa { super(text) }; end
  end
  def self.walk(tag)
    m=tag.start_with?("city") ? 6006 : 6102
    $player.autosave_steps=0
    File.readlines("Data/alola-primary-v01-malie-library-#{tag}.csv",chomp:true).each do |row|
      d,x,y=row.split(",").map { |v| Integer(v) }
      N.step(d,[m,x,y])
    end
  end
  def self.port(key)
    m,_,i,_,p,dir,_,a=T::PORTS.fetch(key)
    J::Y.action(i,dir,[m,*p],a[1,3],a[4],timeout:85)
  end
  def self.act(key)
    m,_,i,_,p,d,*_=T::ACTORS.fetch(key)
    at=[m,*p]
    J::Y.action(i,d,at,at,d,timeout:125)
    T.outcome
  end
  def self.run(phase,nonce,saves,profile)
    AlolaPrimaryV01LillieProbe.ensure_stone_catalog
    A.need(BlueAlolaV01IkiGrandTrial.prepare_catalog! && BlueAlolaV01FirstNihilego.prepare_catalog!,
      "Malie library previous story items not registered")
    slot=File.expand_path(SaveData.get_full_path("File A"))
    A.need(File.dirname(slot).casecmp?(saves) && Dir.children(saves)==[File.basename(slot)],"Library save outside QA")
    old=File.binread(slot)
    data=SaveData.read_from_file(slot)
    A.need(SaveData.valid?(data),"Library needs authentic Malie Garden checkpoint")
    SaveData.mark_values_as_unloaded
    Game.load(data)
    AlolaIkiSeamSaveBoundary.install!
    $player.autosave_steps=0
    $game_system.encounter_disabled=true
    Input.singleton_class.prepend(J::DialogueInput)
    T.singleton_class.prepend(Dialogue)
    bag=T::P::INV.inventory
    box=File.join(profile,phase+"-fence")
    Dir.mkdir(box)
    if phase=="malie_library_v01"
      A.need(A.position==[6057,50,28] && T.state==0,"wanted Malie Garden exit before Library")
      H.scene(box) do
        P.walk("garden-return")
        P.port(:out_garden)
        walk("city-lillie")
        A.need(act(:lillie)==:agreed,"Lillie's invitation did not mark the library")
        walk("city-entrance")
        port(:into_library)
        walk("first-floor")
        port(:into_study)
        walk("upper-library")
        A.need(act(:acerola)==:read && T.studied? && act(:acerola)==:already_read,"Acerola's book narration repeated or missing")
      end
      marker=MARK
    elsif phase=="malie_library_v01_cold"
      A.need(A.position==[6102,14,31] && T.studied?,"book receipt didn't survive")
      H.scene(box) do
        walk("upper-return")
        port(:out_study)
        walk("lower-return")
        port(:out_library)
        port(:into_library)
        walk("first-floor")
        port(:into_study)
        walk("upper-library")
        A.need(act(:acerola)==:already_read,"Acerola repeated the book scene")
      end
      marker=COLD
    else
      raise "unknown Malie library phase"
    end
    A.need(A.position==[6102,14,31] && T.studied? && T::P::INV.inventory==bag && File.binread(slot)==old &&
      Dir.empty?(box) && !File.exist?("Data/Map6019.rxdata"),"Library edited prior saves or opened Route 10 prematurely")
    A.need(Game.save("File A",safe:true),"could not save library book") if marker==MARK
    File.binwrite("Data/alola-home6027-#{phase}.txt",[nonce,marker,6102,5].join(","))
    puts marker
  end
end
