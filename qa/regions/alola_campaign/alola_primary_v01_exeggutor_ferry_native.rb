# frozen_string_literal: true
require_relative "alola_primary_v01_hapu_ceremony_native"
require_relative "alola_primary_v01_exeggutor_ferry"
module AlolaPrimaryV01ExeggutorFerryProbe
  T=BlueAlolaV01ExeggutorFerry
  P=AlolaPrimaryV01HapuCeremonyProbe
  A=P::A
  J=P::J
  H=P::H
  N=P::N
  MARK="ALOLA_PRIMARY_V01_EXEGGUTOR_FERRY_NATIVE_OK"
  COLD="ALOLA_PRIMARY_V01_EXEGGUTOR_FERRY_REOPEN_OK"
  class << self
    attr_accessor :yes
  end
  module Dialogue
    def say(text); J.show_for_qa { super(text) }; end
    def ask(_); AlolaPrimaryV01ExeggutorFerryProbe.yes; end
  end
  def self.walk(k,m)
    $player.autosave_steps=0
    File.readlines("Data/alola-primary-v01-exeggutor-ferry-#{k}.csv",chomp:true).each do |line|
      d,x,y=line.split(",").map { |v| Integer(v) }
      N.step(d,[m,x,y])
    end
  end
  def self.press(tag,arrival=nil,face=8)
    mid,id,_,st,dir,*_=T::ACTORS.fetch(tag)
    at=[mid,*st]
    J::Y.action(id,dir,at,(arrival || at),arrival ? face : dir,timeout:255)
    T.outcome
  end
  def self.run(phase,nonce,saves,profile)
    AlolaPrimaryV01LillieProbe.ensure_stone_catalog
    A.need(BlueAlolaV01IkiGrandTrial.prepare_catalog! && BlueAlolaV01FirstNihilego.prepare_catalog! &&
      BlueAlolaV01SophoclesTrial.prepare_catalog! && T::H::M::B::C::F.prepare_catalog!,"Exeggutor ferry prior catalog unavailable")
    slot=File.expand_path(SaveData.get_full_path("File A"))
    A.need(File.dirname(slot).casecmp?(saves) && Dir.children(saves)==[File.basename(slot)],"Exeggutor ferry save outside QA")
    old=File.binread(slot)
    doc=SaveData.read_from_file(slot)
    A.need(SaveData.valid?(doc),"Exeggutor ferry requires authentic Hapu altar event")
    SaveData.mark_values_as_unloaded
    Game.load(doc)
    AlolaIkiSeamSaveBoundary.install!
    $game_system.encounter_disabled=true
    Input.singleton_class.prepend(J::DialogueInput)
    T.singleton_class.prepend(Dialogue)
    self.yes=false
    inv=T::D::INV.inventory
    box=File.join(profile,phase+"-fence")
    Dir.mkdir(box)
    if phase=="exeggutor_ferry_v01"
      A.need(A.position==[6009,16,38] && T.ready? && !T.landed?,"S.S. Magikarp did not start from actual flight")
      H.scene(box) do
        walk(:to_chief,6009)
        A.need(press(:chief)==:declined && !T.landed?,"S.S. Magikarp ignored refusal")
        self.yes=true
        A.need(press(:chief,[6078,50,36])==:boarded && !T.briefed?,"S.S. Magikarp jumped to a late island state")
        walk(:to_lillie,6078)
        A.need(press(:lillie)==:briefed && press(:lillie)==:already_briefed,"Lillie introduction did not persist")
      end
      mark=MARK
    elsif phase=="exeggutor_ferry_v01_cold"
      A.need(A.position==[6078,48,35] && T.briefed?,"Exeggutor ferry state lost after restart")
      H.scene(box) do
        walk(:to_sailor,6078)
        self.yes=true
        A.need(press(:sailor,[6009,48,24],4)==:returned,"S.S. Magikarp did not return to the approved pier")
        walk(:from_chief,6009)
        A.need(press(:chief,[6078,50,36])==:boarded && T.briefed?,"repeat boat replayed Lillie's briefing")
        walk(:to_lillie,6078)
      end
      mark=COLD
    else
      raise "unknown Exeggutor ferry phase"
    end
    A.need(A.position==[6078,48,35] && T::D::INV.inventory==inv && File.binread(slot)==old && Dir.empty?(box),
      "Exeggutor ferry awarded a flute early or altered earlier save")
    A.need(Game.save("File A",safe:true),"could not save Exeggutor island") if mark==MARK
    File.binwrite("Data/alola-home6027-#{phase}.txt",[nonce,mark,6078,2].join(","))
    puts mark
  end
end
