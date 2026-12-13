# frozen_string_literal: true
require_relative "alola_primary_v01_mina_trial_native"
require_relative "alola_primary_v01_hauoli_cemetery"
module AlolaPrimaryV01CemeteryProbe
  C=BlueAlolaV01HauoliCemetery; T=C::T
  P=AlolaPrimaryV01MinaTrialProbe; D=AlolaPrimaryV01MinaHouseboatProbe
  A=P::A; J=P::J; H=P::H; N=P::N
  F=BlueAlolaV01CharizardGlide
  MARK="ALOLA_PRIMARY_V01_CEMETERY_ORANGE_PETAL_NATIVE_OK"
  COLD="ALOLA_PRIMARY_V01_CEMETERY_ORANGE_PETAL_REOPEN_OK"
  class << self; attr_accessor :full,:fights; end
  module Dialogue
    def say(line); J.show_for_qa { super(line) }; end
    def index(_prompt,options); options.index("Hau’oli"); end
  end
  module Bag
    def can_add?(id,*)
      return false if id==T::PETALS[:orange][0] && AlolaPrimaryV01CemeteryProbe.full
      super
    end
  end
  module Scene
    def create_battle_scene
      s=super
      if T.battle_key==:ilima_petal
        s.extend(H::SceneInput)
        s.extend(Metrics)
      end
      s
    end
  end
  module Metrics
    def pbStartBattle(b)
      A.need(b.trainerBattle? && b.pbParty(1).compact.map { |p|
        [p.species,p.form,p.level,p.gender,p.ability_id,p.moves.map(&:id),p.item_id] }==C::TEAM,
        "Cemetery Ilima native roster differs from USUM")
      AlolaPrimaryV01CemeteryProbe.fights+=1
      super
    end
  end
  def self.walk(tag)
    $player.autosave_steps=0
    File.readlines("Data/alola-primary-v01-cemetery-#{tag}.csv",chomp:true).each do |line|
      direction,mid,x,y=line.split(",").map { |n| Integer(n) }
      N.step(direction,[mid,x,y])
    end
  end
  def self.port(key)
    mid,_,id,_,xy,dir,_,dest=C::PORTS.fetch(key)
    J::Y.action(id,dir,[mid,*xy],dest[1,3],dest[4],timeout:175)
  end
  def self.press(key)
    id,_,xy,*_=C::ACTORS.fetch(key)
    at=[6033,*xy]
    J::Y.action(id,8,at,at,8,timeout:255)
    C.outcome
  end
  def self.run(phase,nonce,saves,profile)
    AlolaPrimaryV01LillieProbe.ensure_stone_catalog
    A.need(BlueAlolaV01IkiGrandTrial.prepare_catalog! && BlueAlolaV01FirstNihilego.prepare_catalog! &&
      BlueAlolaV01SophoclesTrial.prepare_catalog! && T::H::R::T::F.prepare_catalog! &&
      T::H::R::T::M::B::C::F.prepare_catalog! && T.prepare_catalog! && F::J.install!,"Cemetery catalog unavailable")
    slot=File.expand_path(SaveData.get_full_path("File A"))
    A.need(File.dirname(slot).casecmp?(saves) && Dir.children(saves)==[File.basename(slot)],"Cemetery save outside QA")
    old=File.binread(slot)
    doc=SaveData.read_from_file(slot)
    A.need(SaveData.valid?(doc),"Cemetery requires the authentic Pink Petal")
    SaveData.mark_values_as_unloaded
    Game.load(doc)
    AlolaIkiSeamSaveBoundary.install!
    $game_system.encounter_disabled=true
    Input.singleton_class.prepend(J::DialogueInput)
    C.singleton_class.prepend(Dialogue)
    F.singleton_class.prepend(Dialogue)
    $bag.singleton_class.prepend(Bag)
    BattleCreationHelperMethods.singleton_class.prepend(Scene)
    self.full=false; self.fights=0
    inv=T::INV.inventory
    orange=T::PETALS[:orange][0]
    box=File.join(profile,phase+"-fence")
    Dir.mkdir(box)
    if phase=="cemetery_petal_v01"
      A.need(A.position==[6111,12,8] && T.next_step==:won_ilima,"Ilima battle started before Mina")
      party=Marshal.dump($player.party)
      H.scene(box) do
        walk(:leave_mina)
        D.port(:into_village)
        A.need(F.available.include?(6001),"Hau’oli has no validated flight landing")
        ItemHandlers.triggerUseInField(F::P::PAGER)
        A.need(A.position==[6001,84,29],"Cemetery trip did not land at the real Hau’oli point")
        walk(:hauoli)
        J::Y.action(14,8,[6001,11,1],[6011,13,34],8,timeout:165)
        walk(:route2)
        port(:into_cemetery)
        walk(:hau)
        A.need(press(:hau)==:max_elixir && press(:hau)==:already_gift,"Hau did not give one Max Elixir")
        walk(:ilima)
        weak=Pokemon.new(:ROWLET,1)
        AlolaPrimaryV01SeawardRescueProbe.prep(weak,:GROWL,weak:true)
        $player.party.replace([weak])
        H.move=:GROWL
        A.need(press(:ilima)==:retry && T.next_step==:won_ilima,"Ilima result advanced the trial on a loss")
        good=Pokemon.new(:LUCARIO,98)
        good.moves=[Pokemon::Move.new(:AURASPHERE)]
        $player.party.replace([good])
        H.move=:AURASPHERE
        self.full=true
        A.need(press(:ilima)==:bag_full && T.next_step==:orange,"Ilima loss or bag-full erased rematch state")
        $player.party.replace(Marshal.load(party))
        self.full=false
        A.need(press(:ilima)==:received && press(:ilima)==:already_received && T.next_step==:blue_green && fights==2,
          "Orange Petal missing or duplicated")
      end
      A.need(T::INV.inventory==inv.merge(:MAXELIXIR=>inv.fetch(:MAXELIXIR,0)+1,orange=>1),"Cemetery inventory changed unexpectedly")
      mark=MARK
    elsif phase=="cemetery_petal_v01_cold"
      A.need(A.position==[6033,18,6] && T.done?(:orange) && $bag.quantity(orange)==1 && fights.zero?,
        "Orange Petal did not survive reopening")
      H.scene(box) do
        walk(:to_exit)
        port(:into_route2)
      end
      A.need(A.position==[6011,22,28],"Cemetery exit moved the R2 seam")
      mark=COLD
    else
      raise "Unknown Cemetery proof"
    end
    A.need(File.binread(slot)==old && Dir.empty?(box),"Cemetery overwrote the older save")
    A.need(Game.save("File A",safe:true),"Could not save Orange Petal") if mark==MARK
    File.binwrite("Data/alola-home6027-#{phase}.txt",[nonce,mark,6033,3].join(","))
    puts mark
  ensure
    self.full=false
  end
end
