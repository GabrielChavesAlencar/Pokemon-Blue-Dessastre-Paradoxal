# frozen_string_literal: true
require_relative "alola_primary_v01_mudsdale_native"
require_relative "alola_primary_v01_route13"

module AlolaPrimaryV01Route13Probe
  T=BlueAlolaV01Route13
  P=AlolaPrimaryV01MudsdaleProbe
  A=P::A
  J=P::J
  H=P::H
  N=P::N
  MARK="ALOLA_PRIMARY_V01_ROUTE13_GLADION_HAU_NATIVE_OK"
  COLD="ALOLA_PRIMARY_V01_ROUTE13_GLADION_HAU_REOPEN_OK"
  class << self
    attr_accessor :full
  end
  module FullBag
    def can_add?(item,*)
      return false if item==T::GIFT && AlolaPrimaryV01Route13Probe.full
      super
    end
  end
  def self.walk(tag)
    $player.autosave_steps=0
    File.readlines("Data/alola-primary-v01-route13-#{tag}.csv",chomp:true).each do |row|
      d,x,y=row.split(",").map { |v| Integer(v) }
      N.step(d,[6022,x,y])
    end
  end
  def self.port(key)
    m,_,i,_,at,d,_,dst=T::PORTS.fetch(key)
    J::Y.action(i,d,[m,*at],dst[1,3],dst[4],timeout:100)
  end
  def self.act(key)
    i,_,at,dir,*_=T::ACTORS.fetch(key)
    J::Y.action(i,dir,[6022,*at],[6022,*at],dir,timeout:115)
    T.outcome
  end
  def self.run(phase,nonce,saves,profile)
    AlolaPrimaryV01LillieProbe.ensure_stone_catalog
    A.need(BlueAlolaV01IkiGrandTrial.prepare_catalog! && BlueAlolaV01FirstNihilego.prepare_catalog! &&
      BlueAlolaV01SophoclesTrial.prepare_catalog!,"Route 13 needs authentic Hapu and Sophocles catalog")
    slot=File.expand_path(SaveData.get_full_path("File A"))
    A.need(File.dirname(slot).casecmp?(saves) && Dir.children(saves)==[File.basename(slot)],"Route 13 save outside QA")
    old=File.binread(slot)
    doc=SaveData.read_from_file(slot)
    A.need(SaveData.valid?(doc),"Route 13 requires lower Route 12 checkpoint")
    SaveData.mark_values_as_unloaded
    Game.load(doc)
    AlolaIkiSeamSaveBoundary.install!
    A.need(T.install!,"Route 13 step hook did not install")
    $game_system.encounter_disabled=true
    Input.singleton_class.prepend(J::DialogueInput)
    box=File.join(profile,phase+"-fence")
    Dir.mkdir(box)
    lines=[]
    battles=0
    T.define_singleton_method(:say) { |line| lines << line }
    $bag.singleton_class.prepend(FullBag)
    EventHandlers.add(:on_end_battle,:route13_qa_no_battle,proc { |*_| battles+=1 })
    inv=T::INV.inventory
    if phase=="route13_v01"
      A.need(A.position==[6021,10,47] && T.state==:new,"oasis did not start from Hapu's real crossing")
      H.scene(box) do
        port(:into_thirteen)
        A.need(T.state==:new && lines.empty?,"Gladion story started without walking")
        self.full=true
        walk("oasis-first")
        A.need(T.state==:warned && T.outcome==:bag_full && $game_self_switches[[6022,3,"A"]] &&
          T::INV.inventory==inv && lines.size==4,"full bag lost Cosmog warning or duplicated gift")
        walk("oasis-hau")
        self.full=false
        A.need(act(:hau)==:given && act(:hau)==:already_given,"Hau lost or duplicated the deferred Max Potion")
        walk("oasis-pickup")
        at=[6022,25,11]
        J.show_for_qa { J::Y.action(6,2,at,at,2,timeout:100) }
        A.need($game_self_switches[[6022,6,"A"]],"Moon Stone pickup did not complete")
        walk("oasis-desert")
        A.need(act(:desert)==:sealed,"Haina opened without Acerola trial")
        walk("oasis-west")
      end
      want=inv.merge(T::GIFT=>inv.fetch(T::GIFT,0)+1,:MOONSTONE=>inv.fetch(:MOONSTONE,0)+1)
      A.need(T::INV.inventory==want,"wrong Route 13 items")
      marker=MARK
    elsif phase=="route13_v01_cold"
      A.need(A.position==[6022,1,17] && T.state==:given,"Cosmog alert or item receipt lost")
      H.scene(box) do
        walk("oasis-return")
        port(:out_thirteen)
        port(:into_thirteen)
        walk("oasis-first")
        walk("oasis-hau")
        A.need(act(:hau)==:already_given && lines.empty?,"Route 13 replayed Gladion or Hau reward")
      end
      A.need(T::INV.inventory==inv,"item replay after reopening oasis")
      marker=COLD
    else
      raise "unknown Route 13 phase"
    end
    A.need(T.warned? && battles.zero? && [6007,6064].none? { |mid| File.exist?("Data/Map#{mid}.rxdata") } &&
      File.binread(slot)==old && Dir.empty?(box),"oasis created a battle, opened future map or rewrote predecessor")
    A.need(Game.save("File A",safe:true),"could not save oasis status") if marker==MARK
    File.binwrite("Data/alola-home6027-#{phase}.txt",[nonce,marker,6022,7].join(","))
    puts marker
  ensure
    self.full=false
    EventHandlers.remove(:on_end_battle,:route13_qa_no_battle)
  end
end
