# frozen_string_literal: true
require_relative "alola_primary_v01_poni_skull_gate_native"
require_relative "alola_primary_v01_vast_poni_entry"
module AlolaPrimaryV01VastPoniEntryProbe
  T=BlueAlolaV01VastPoniEntry
  P=AlolaPrimaryV01PoniSkullGateProbe
  A=P::A
  H=P::H
  J=P::J
  N=P::N
  MARK="ALOLA_PRIMARY_V01_VAST_PONI_RECON_NATIVE_OK"
  COLD="ALOLA_PRIMARY_V01_VAST_PONI_RECON_REOPEN_OK"
  class << self
    attr_accessor :full,:fights
  end
  module Dialogue
    def say(text); J.show_for_qa { super(text) }; end
  end
  module Bag
    def can_add?(id,*)
      return false if id==T::GIFT && AlolaPrimaryV01VastPoniEntryProbe.full
      super
    end
  end
  module Team
    def start_core(tr,*)
      if T.active?
        a=tr.party.map { |p| [p.species,p.form,p.level,p.gender,p.ability_id,p.moves.map(&:id),p.item_id] }
        A.need(a==[T::FOE] && tr.name==T::M.challenger,"Vast Poni Recon roster or version differs")
        AlolaPrimaryV01VastPoniEntryProbe.fights+=1
      end
      super
    end
  end
  module Scene
    def create_battle_scene
      s=super
      s.extend(H::SceneInput) if T.active?
      s
    end
  end
  def self.walk(k)
    $player.autosave_steps=0
    File.readlines("Data/alola-primary-v01-vast-poni-entry-#{k}.csv",chomp:true).each do |line|
      d,x,y=line.split(",").map { |v| Integer(v) }
      N.step(d,[6079,x,y])
    end
  end
  def self.press(tag)
    id,_,st,*_=T::ACTORS.fetch(tag)
    at=[6079,*st]
    J::Y.action(id,8,at,at,8,timeout:255)
    T.outcome
  end
  def self.run(phase,nonce,saves,profile)
    AlolaPrimaryV01LillieProbe.ensure_stone_catalog
    A.need(BlueAlolaV01IkiGrandTrial.prepare_catalog! && BlueAlolaV01FirstNihilego.prepare_catalog! &&
      BlueAlolaV01SophoclesTrial.prepare_catalog! && T::M::B::C::F.prepare_catalog! ,
      "Vast Poni prior catalog unavailable")
    slot=File.expand_path(SaveData.get_full_path("File A"))
    A.need(File.dirname(slot).casecmp?(saves) && Dir.children(saves)==[File.basename(slot)],"Vast Poni save outside QA")
    old=File.binread(slot)
    doc=SaveData.read_from_file(slot)
    A.need(SaveData.valid?(doc),"Vast Poni requires genuine Skull clearance checkpoint")
    SaveData.mark_values_as_unloaded
    Game.load(doc)
    AlolaIkiSeamSaveBoundary.install!
    A.need(T::G.install!,"Canyon gate hooks unavailable")
    $game_system.encounter_disabled=true
    Input.singleton_class.prepend(J::DialogueInput)
    T.singleton_class.prepend(Dialogue)
    TrainerBattle.singleton_class.prepend(Team)
    BattleCreationHelperMethods.singleton_class.prepend(Scene)
    $bag.singleton_class.prepend(Bag)
    self.full=false
    self.fights=H.commands=0
    inv=T::INV.inventory
    box=File.join(profile,phase+"-fence")
    Dir.mkdir(box)
    if phase=="vast_poni_entry_v01"
      A.need(A.position==[6075,28,1] && T.state==0,"Vast Poni intro precompleted")
      party=Marshal.dump($player.party)
      H.scene(box) do
        N.step(2,[6075,28,2])
        J::Y.action(10,8,[6075,28,2],[6079,11,40],8,timeout:160)
        walk(:hapu)
        A.need(press(:hapu)==:guided && !T.cave_ready?,"Hapu skipped Recon challenge")
        walk(:recon)
        weak=Pokemon.new(:ROWLET,1)
        AlolaPrimaryV01SeawardRescueProbe.prep(weak,:GROWL,weak:true)
        $player.party.replace([weak])
        H.move=:GROWL
        A.need(press(:recon)==:retry && T.state==1,"Poipole defeat incorrectly opened canyon")
        good=Pokemon.new(:MEWTWO,98)
        good.moves=[Pokemon::Move.new(:PSYCHIC)]
        $player.party.replace([good])
        H.move=:PSYCHIC
        A.need(press(:recon)==:won && !T.cave_ready?,"win bypassed Lillie's planned healing")
        $player.party.replace(Marshal.load(party))
        walk(:lillie)
        pk=$player.able_party.first
        pk.hp=1
        self.full=true
        A.need(press(:lillie)==:bag_full && T.cave_ready? && pk.hp==pk.totalhp && T::INV.inventory==inv,
          "Vast Poni full bag blocked healing or cave or lost item")
        self.full=false
        A.need(press(:lillie)==:given && press(:lillie)==:already_given,"Lillie repeated Max Revive")
      end
      A.need(A.position==[6079,15,29] && fights==2 && T::INV.inventory==inv.merge(T::GIFT=>inv.fetch(T::GIFT,0)+1),
        "Vast Poni duplicate item or wrong routing")
      mark=MARK
    elsif phase=="vast_poni_entry_v01_cold"
      A.need(A.position==[6079,15,29] && T.state==4 && fights==0,"Vast Poni intro did not persist")
      H.scene(box) do
        walk(:exit)
        J::Y.action(1,2,[6079,11,40],[6075,28,2],2,timeout:160)
      end
      A.need(A.position==[6075,28,2] && T::INV.inventory==inv,"Vast Poni rear gate or item incorrectly replayed")
      mark=COLD
    else
      raise "unknown Vast Poni entry phase"
    end
    A.need(File.binread(slot)==old && Dir.empty?(box),"Vast Poni intro modified earlier save")
    A.need(Game.save("File A",safe:true),"could not save Vast Poni entrance") if mark==MARK
    File.binwrite("Data/alola-home6027-#{phase}.txt",[nonce,mark,6079,4].join(","))
    puts mark
  ensure
    self.full=false
  end
end
