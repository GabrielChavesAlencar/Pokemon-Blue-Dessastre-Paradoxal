# frozen_string_literal: true
require_relative "alola_primary_v01_aether_rescue_faba_native"
require_relative "alola_primary_v01_aether_rescue_labs"
module AlolaPrimaryV01AetherRescueLabsProbe
  L=BlueAlolaV01AetherRescueLabs
  F=L::F
  P=AlolaPrimaryV01AetherRescueFabaProbe
  A=P::A
  J=P::J
  H=P::H
  N=P::N
  MARK="ALOLA_PRIMARY_V01_AETHER_B2F_MAX_REVIVE_NATIVE_OK"
  COLD="ALOLA_PRIMARY_V01_AETHER_B2F_MAX_REVIVE_REOPEN_OK"
  class << self
    attr_accessor :full
  end
  module Dialogue
    def say(text); J.show_for_qa { super(text) }; end
  end
  module Bag
    def can_add?(id,*)
      return false if id==L::GIFT && AlolaPrimaryV01AetherRescueLabsProbe.full
      super
    end
  end
  def self.hau
    J::Y.action(6,8,[6090,6,8],[6090,6,8],8,timeout:255)
    L.outcome
  end
  def self.walk(tag)
    $player.autosave_steps=0
    File.readlines("Data/alola-primary-v01-aether-labs-#{tag}.csv",chomp:true).each do |row|
      d,x,y=row.split(",").map { |v| Integer(v) }
      N.step(d,[6090,x,y])
    end
  end
  def self.run(phase,nonce,saves,profile)
    AlolaPrimaryV01LillieProbe.ensure_stone_catalog
    A.need(BlueAlolaV01IkiGrandTrial.prepare_catalog! && BlueAlolaV01FirstNihilego.prepare_catalog! &&
      BlueAlolaV01SophoclesTrial.prepare_catalog! && F.prepare_catalog!,"B2F prior catalog unavailable")
    slot=File.expand_path(SaveData.get_full_path("File A"))
    A.need(File.dirname(slot).casecmp?(saves) && Dir.children(saves)==[File.basename(slot)],"B2F save outside QA")
    old=File.binread(slot)
    doc=SaveData.read_from_file(slot)
    A.need(SaveData.valid?(doc),"B2F needs authentic win against Faba")
    SaveData.mark_values_as_unloaded
    Game.load(doc)
    AlolaIkiSeamSaveBoundary.install!
    A.need(F::D::T.install! && F::D.install! && F.install! && L.install!,"B2F elevator or event hooks unavailable")
    $game_system.encounter_disabled=true
    Input.singleton_class.prepend(J::DialogueInput)
    L.singleton_class.prepend(Dialogue)
    $bag.singleton_class.prepend(Bag)
    self.full=false
    before=L::INV.inventory
    box=File.join(profile,phase+"-fence")
    Dir.mkdir(box)
    if phase=="aether_rescue_labs_v01"
      A.need(A.position==[6089,19,6] && F.won? && L.state==0,"B2F bypassed Faba")
      H.scene(box) do
        J::Y.action(2,8,[6089,19,6],[6090,4,8],2,timeout:160)
        walk("hau")
        self.full=true
        A.need(hau==:bag_full && L.state==1 && L::INV.inventory==before,"Hau lost Max Revive or blocked the story")
        self.full=false
        A.need(hau==:awarded && hau==:already_awarded && L.state==2 &&
          L::INV.inventory==before.merge(L::GIFT=>before.fetch(L::GIFT,0)+1),"Hau did not give exact one Max Revive")
      end
      A.need(A.position==[6090,6,8],"B2F checkpoint is not at Hau")
      mark=MARK
    elsif phase=="aether_rescue_labs_v01_cold"
      A.need(A.position==[6090,6,8] && L.state==2,"B2F gift did not survive restart")
      H.scene(box) do
        A.need(hau==:already_awarded && L::INV.inventory==before,"Hau repeated Max Revive after reopen")
        walk("back")
        J::Y.action(1,8,[6090,4,8],[6089,19,6],2,timeout:160)
      end
      A.need(A.position==[6089,19,6] && F.won?,"B2F returned outside the real elevator")
      mark=COLD
    else
      raise "unknown Aether B2F phase"
    end
    A.need(File.binread(slot)==old && Dir.empty?(box),"B2F changed a prior save")
    A.need(Game.save("File A",safe:true),"could not save the B2F checkpoint") if mark==MARK
    File.binwrite("Data/alola-home6027-#{phase}.txt",[nonce,mark,6090,6].join(","))
    puts mark
  ensure
    self.full=false
  end
end
