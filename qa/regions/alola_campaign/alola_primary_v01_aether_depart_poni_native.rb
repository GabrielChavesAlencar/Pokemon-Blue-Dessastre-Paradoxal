# frozen_string_literal: true
require_relative "alola_primary_v01_aether_lusamine_native"
require_relative "alola_primary_v01_aether_depart_poni"
module AlolaPrimaryV01AetherDepartPoniProbe
  T=BlueAlolaV01AetherDepartPoni
  Q=AlolaPrimaryV01AetherLusamineProbe
  A=Q::A
  J=Q::J
  H=Q::H
  N=Q::N
  MARK="ALOLA_PRIMARY_V01_AETHER_PONI_FERRY_NATIVE_OK"
  COLD="ALOLA_PRIMARY_V01_AETHER_PONI_FERRY_REOPEN_OK"
  class << self
    attr_accessor :yes,:full
  end
  module Dialogue
    def say(line); J.show_for_qa { super(line) }; end
    def ask(_); AlolaPrimaryV01AetherDepartPoniProbe.yes; end
  end
  module Bag
    def can_add?(id,*)
      return false if id==T::MASTER && AlolaPrimaryV01AetherDepartPoniProbe.full
      super
    end
  end
  def self.walk(tag,mid)
    $player.autosave_steps=0
    File.readlines("Data/alola-primary-v01-aether-depart-poni-#{tag}.csv",chomp:true).each do |row|
      d,x,y=row.split(",").map { |v| Integer(v) }
      N.step(d,[mid,x,y])
    end
  end
  def self.press(tag,arrival=nil)
    mid,_,id,_,stand,face,*_=T::ACTORS.fetch(tag)
    at=[mid,*stand]
    J::Y.action(id,face,at,(arrival || at),arrival ? 8 : face,timeout:255)
    T.outcome
  end
  def self.run(phase,nonce,saves,profile)
    AlolaPrimaryV01LillieProbe.ensure_stone_catalog
    A.need(BlueAlolaV01IkiGrandTrial.prepare_catalog! && BlueAlolaV01FirstNihilego.prepare_catalog! &&
      BlueAlolaV01SophoclesTrial.prepare_catalog! && T::Q::M::B::C::F.prepare_catalog!,"Poni prior catalog unavailable")
    slot=File.expand_path(SaveData.get_full_path("File A"))
    A.need(File.dirname(slot).casecmp?(saves) && Dir.children(saves)==[File.basename(slot)],"Poni save outside QA")
    old=File.binread(slot)
    doc=SaveData.read_from_file(slot)
    A.need(SaveData.valid?(doc),"Poni needs authentic mansion aftermath")
    SaveData.mark_values_as_unloaded
    Game.load(doc)
    AlolaIkiSeamSaveBoundary.install!
    A.need(T.install!,"Poni ferry hooks not available")
    $game_system.encounter_disabled=true
    Input.singleton_class.prepend(J::DialogueInput)
    T.singleton_class.prepend(Dialogue)
    T::Q.singleton_class.prepend(Q::Dialogue)
    $bag.singleton_class.prepend(Bag)
    self.yes=self.full=false
    before=T::INV.inventory
    box=File.join(profile,phase+"-fence")
    Dir.mkdir(box)
    if phase=="aether_depart_poni_v01"
      A.need(A.position==[6107,14,17] && T.state==[],"Poni ferry opened before dawn")
      H.scene(box) do
        Q.walk(:lillie)
        A.need(Q.press(:lillie)==:declined && T.state==[],"rest was forced or moved the player")
        self.yes=true
        A.need(Q.press(:lillie)==:rested && T.passed?(:rested),"Aether did not progress to dawn")
        Q.walk(:rest_exit)
        J::Y.action(1,2,[6107,14,17],[6106,12,9],2,timeout:160)
        AlolaPrimaryV01AetherMansionProbe.walk("lobby_back",6106)
        J::Y.action(1,2,[6106,12,17],[6091,26,11],2,timeout:160)
        walk(:garden_gladion,6091)
        self.full=true
        A.need(press(:gladion)==:bag_full && T.guided? && T::INV.inventory==before,"full bag lost the Master Ball or held the story")
        self.full=false
        A.need(press(:gladion)==:awarded && press(:gladion)==:already_awarded,"Gladion did not deliver exactly one Master Ball")
        walk(:garden_exit,6091)
        J::Y.action(1,2,[6091,26,23],[6089,23,3],2,timeout:160)
        walk(:hall_to_dock,6089)
        J::Y.action(1,2,[6089,19,21],[6088,16,7],2,timeout:160)
        walk(:dock_ferry,6088)
        self.yes=false
        A.need(press(:ferry)==:declined && !T.begun?,"Poni ferry ignored refusal")
        self.yes=true
        A.need(press(:ferry,[6009,16,39])==:sailed && T.begun? && !T.wilds_ready?,"Poni ferry arrived in the wrong state")
        walk(:village_lillie,6009)
        A.need(press(:lillie)==:seen && !T.wilds_ready?,"Mina's clue was skipped")
        walk(:village_mina,6009)
        A.need(press(:mina)==:guided && T.wilds_ready?,"Mina failed to direct the player toward Hapu")
        walk(:village_north,6009)
      end
      A.need(T::INV.inventory==before.merge(MASTERBALL:before.fetch(T::MASTER,0)+1),"Poni transition duplicated a reward")
      mark=MARK
    elsif phase=="aether_depart_poni_v01_cold"
      A.need(T.wilds_ready? && T.passed?(:gift),"Seafolk travel or Master Ball did not survive restart")
      H.scene(box) do
        walk(:village_back,6009)
        self.yes=true
        A.need(press(:return_ferry,[6088,31,19])==:returned && T.begun?,"leaving Seafolk did not return to Aether")
        A.need(press(:ferry,[6009,16,39])==:sailed && T.wilds_ready?,"return ferry repeated or lost Seafolk story")
        walk(:village_lillie,6009)
        walk(:village_mina,6009)
        walk(:village_north,6009)
      end
      A.need(T::INV.inventory==before,"Poni roundtrip duplicated rewards")
      mark=COLD
    else
      raise "unknown Poni ferry phase"
    end
    A.need(A.position==[6009,26,1] && File.binread(slot)==old && Dir.empty?(box),"Poni did not stop at the still-closed northern exit")
    A.need(Game.save("File A",safe:true),"could not save Poni arrival") if mark==MARK
    File.binwrite("Data/alola-home6027-#{phase}.txt",[nonce,mark,6009,3].join(","))
    puts mark
  ensure
    self.full=false
  end
end
