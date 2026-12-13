# frozen_string_literal: true
require_relative "alola_primary_v01_exeggutor_rescue_native"
require_relative "alola_primary_v01_exeggutor_flute"
module AlolaPrimaryV01ExeggutorFluteProbe
  T=BlueAlolaV01ExeggutorFlute
  Q=AlolaPrimaryV01ExeggutorFerryProbe
  P=AlolaPrimaryV01ExeggutorRescueProbe
  A=P::A
  J=P::J
  H=P::H
  N=P::N
  MARK="ALOLA_PRIMARY_V01_EXEGGUTOR_EDITION_FLUTE_NATIVE_OK"
  COLD="ALOLA_PRIMARY_V01_EXEGGUTOR_EDITION_FLUTE_REOPEN_OK"
  class << self
    attr_accessor :yes,:full
  end
  module Dialogue
    def say(text); J.show_for_qa { super(text) }; end
    def ask(_); AlolaPrimaryV01ExeggutorFluteProbe.yes; end
  end
  module Bag
    def can_add?(id,*)
      return false if T.flute && id==T.flute[0] && AlolaPrimaryV01ExeggutorFluteProbe.full
      super
    end
  end
  def self.walk(k)
    $player.autosave_steps=0
    File.readlines("Data/alola-primary-v01-exeggutor-flute-#{k}.csv",chomp:true).each do |line|
      d,x,y=line.split(",").map { |v| Integer(v) }
      N.step(d,[6078,x,y])
    end
  end
  def self.press(tag,arrival=nil,face=8)
    id,_,st,*_=T::ACTORS.fetch(tag)
    at=[6078,*st]
    J::Y.action(id,8,at,(arrival || at),face,timeout:255)
    T.outcome
  end
  def self.run(phase,nonce,saves,profile)
    AlolaPrimaryV01LillieProbe.ensure_stone_catalog
    A.need(BlueAlolaV01IkiGrandTrial.prepare_catalog! && BlueAlolaV01FirstNihilego.prepare_catalog! &&
      BlueAlolaV01SophoclesTrial.prepare_catalog! && T::H::M::B::C::F.prepare_catalog! &&
      T.prepare_catalog!,"Flute or prior catalog unavailable")
    slot=File.expand_path(SaveData.get_full_path("File A"))
    A.need(File.dirname(slot).casecmp?(saves) && Dir.children(saves)==[File.basename(slot)],"Exeggutor flute save outside QA")
    old=File.binread(slot)
    doc=SaveData.read_from_file(slot)
    A.need(SaveData.valid?(doc),"Flute requires actual three Pinsir rescues")
    SaveData.mark_values_as_unloaded
    Game.load(doc)
    AlolaIkiSeamSaveBoundary.install!
    $game_system.encounter_disabled=true
    Input.singleton_class.prepend(J::DialogueInput)
    T.singleton_class.prepend(Dialogue)
    T::P::F.singleton_class.prepend(Q::Dialogue)
    $bag.singleton_class.prepend(Bag)
    self.yes=self.full=false
    inv=T::INV.inventory
    id,name=T.flute
    opposite=(T::FLUTES.values.map(&:first)-[id]).fetch(0)
    box=File.join(profile,phase+"-fence")
    Dir.mkdir(box)
    if phase=="exeggutor_flute_v01"
      A.need(A.position==[6078,23,25] && T.state==0 && !T.owned?,"Exeggutor flute appeared before lifting")
      H.scene(box) do
        walk(:approach)
        A.need(press(:up)==:declined && T.state==0,"Exeggutor lifted player after refusal")
        self.yes=true
        A.need(press(:up,[6078,20,8])==:lifted && T.state==1 && !T.owned?,"Exeggutor did not reach the correct ledge")
        walk(:pedestal)
        self.yes=false
        A.need(press(:take)==:declined && T::INV.inventory==inv,"On-screen choice silently took flute")
        self.yes=self.full=true
        A.need(press(:take)==:bag_full && !T.owned? && T::INV.inventory==inv,"Full bag lost the edition flute")
        self.full=false
        A.need(press(:take)==:obtained && press(:take)==:already_taken && T.owned? &&
          name==T::H.plan.last,"pedestal gave a duplicate flute or wrong version")
        walk(:down)
        A.need(press(:down,[6078,24,24],2)==:lowered && T.owned?,"Exeggutor did not lower player")
        walk(:boat)
        Q.yes=true
        A.need(Q.press(:sailor,[6009,48,24],4)==:returned,"flute return was not the real ferry")
      end
      A.need(T::INV.inventory==inv.merge(id=>1) && !$bag.has?(opposite),"Flute awarded both variants or other rewards")
      mark=MARK
    elsif phase=="exeggutor_flute_v01_cold"
      A.need(T.owned? && !$bag.has?(opposite) && T::INV.inventory==inv,"Exeggutor edition flute lost on reload")
      mark=COLD
    else
      raise "unknown Exeggutor flute phase"
    end
    A.need(A.position==[6009,48,24] && File.binread(slot)==old && Dir.empty?(box),"Flute saved outside the authorized QA slot")
    A.need(Game.save("File A",safe:true),"could not save Exeggutor flute") if mark==MARK
    File.binwrite("Data/alola-home6027-#{phase}.txt",[nonce,mark,6009,8].join(","))
    puts mark
  ensure
    self.full=false
  end
end
