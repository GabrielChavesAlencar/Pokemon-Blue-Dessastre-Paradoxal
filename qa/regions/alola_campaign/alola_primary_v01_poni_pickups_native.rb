# frozen_string_literal: true
require_relative "alola_primary_v01_poni_wilds_trainers_native"
require_relative "alola_primary_v01_poni_pickups"
module AlolaPrimaryV01PoniPickupsProbe
  T=BlueAlolaV01PoniPickups
  P=AlolaPrimaryV01PoniWildsTrainersProbe
  A=P::A
  H=P::H
  J=P::J
  N=P::N
  MARK="ALOLA_PRIMARY_V01_PONI_WILDS_BEACH_ITEMS_NATIVE_OK"
  COLD="ALOLA_PRIMARY_V01_PONI_WILDS_BEACH_ITEMS_REOPEN_OK"
  class << self
    attr_accessor :full
  end
  module Bag
    def can_add?(item,*)
      return false if item==:DUSKSTONE && AlolaPrimaryV01PoniPickupsProbe.full
      super
    end
  end
  module Dialogue
    def say(text); J.show_for_qa { super(text) }; end
  end
  def self.walk(tag,mid=6074)
    $player.autosave_steps=0
    File.readlines("Data/alola-primary-v01-poni-pickups-#{tag}.csv",chomp:true).each do |line|
      d,x,y=line.split(",").map { |v| Integer(v) }
      N.step(d,[mid,x,y])
    end
  end
  def self.press(key)
    mid,i,_,st,*_=T::PICKUPS.fetch(key)
    at=[mid,*st]
    J::Y.action(i,8,at,at,8,timeout:255)
    T.outcome
  end
  def self.run(phase,nonce,saves,profile)
    AlolaPrimaryV01LillieProbe.ensure_stone_catalog
    A.need(BlueAlolaV01IkiGrandTrial.prepare_catalog! && BlueAlolaV01FirstNihilego.prepare_catalog! &&
      BlueAlolaV01SophoclesTrial.prepare_catalog! && T::P::P::Q::M::B::C::F.prepare_catalog!,"Poni items prior catalog unavailable")
    slot=File.expand_path(SaveData.get_full_path("File A"))
    A.need(File.dirname(slot).casecmp?(saves) && Dir.children(saves)==[File.basename(slot)],"Poni items outside QA save")
    old=File.binread(slot)
    doc=SaveData.read_from_file(slot)
    A.need(SaveData.valid?(doc),"Poni pickups require an authentic Wilds save")
    SaveData.mark_values_as_unloaded
    Game.load(doc)
    AlolaIkiSeamSaveBoundary.install!
    $game_system.encounter_disabled=true
    Input.singleton_class.prepend(J::DialogueInput)
    T.singleton_class.prepend(Dialogue)
    $bag.singleton_class.prepend(Bag)
    self.full=false
    inv=T::INV.inventory
    box=File.join(profile,phase+"-fence")
    Dir.mkdir(box)
    if phase=="poni_pickups_v01"
      A.need(A.position==[6074,50,41] && !T.sticker?,"Poni items loaded from wrong checkpoint")
      H.scene(box) do
        [:dusk,:candy,:potion,:sticker].each do |k|
          walk(k)
          if k==:dusk
            self.full=true
            A.need(press(k)==:bag_full && T::INV.inventory==inv,"full bag lost Dusk Stone")
            self.full=false
          end
          A.need(press(k)==(k==:sticker ? :sticker : :obtained),"Poni pickup not collected at the physical anchor")
        end
        A.need(T.sticker?,"Poni ruined wall sticker did not register")
        walk(:beach)
        J::Y.action(2,4,[6074,3,25],[6073,49,35],4,timeout:160)
        walk(:repel,6073)
        A.need(press(:repel)==:obtained,"Poni Beach lacks Max Repel")
        walk(:from_repel,6073)
        J::Y.action(1,6,[6073,49,35],[6074,3,25],6,timeout:160)
        walk(:east)
      end
      needed=T::PICKUPS.values.map(&:last).compact.each_with_object(inv.dup) { |id,out| out[id]=out.fetch(id,0)+1 }
      A.need(T::INV.inventory==needed,"Poni item totals duplicated or incomplete")
      mark=MARK
    elsif phase=="poni_pickups_v01_cold"
      A.need(T.sticker? && T::PICKUPS.values.all? { |mid,id,*| $game_self_switches[[mid,id,"A"]] } && T::INV.inventory==inv,
        "Poni pickups did not persist after reopen")
      mark=COLD
    else
      raise "unknown Poni pickup phase"
    end
    A.need(A.position==[6074,50,41] && File.binread(slot)==old && Dir.empty?(box),"Poni pickups overwrote earlier save")
    A.need(Game.save("File A",safe:true),"could not save Poni pickups") if mark==MARK
    File.binwrite("Data/alola-home6027-#{phase}.txt",[nonce,mark,6074,13].join(","))
    puts mark
  ensure
    self.full=false
  end
end
