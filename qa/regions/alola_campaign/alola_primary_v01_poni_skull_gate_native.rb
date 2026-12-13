# frozen_string_literal: true
require_relative "alola_primary_v01_exeggutor_flute_native"
require_relative "alola_primary_v01_poni_skull_gate"
module AlolaPrimaryV01PoniSkullGateProbe
  T=BlueAlolaV01PoniSkullGate
  P=AlolaPrimaryV01ExeggutorFluteProbe
  A=P::A
  H=P::H
  J=P::J
  N=P::N
  MARK="ALOLA_PRIMARY_V01_PONI_SKULL_POISONIUM_NATIVE_OK"
  COLD="ALOLA_PRIMARY_V01_PONI_SKULL_POISONIUM_REOPEN_OK"
  class << self
    attr_accessor :full,:fights
  end
  module Dialogue
    def say(text); J.show_for_qa { super(text) }; end
  end
  module Bag
    def can_add?(id,*)
      return false if id==T::CRYSTAL && AlolaPrimaryV01PoniSkullGateProbe.full
      super
    end
  end
  module Team
    def start_core(tr,*)
      if T.active?
        key=T.battle_key
        roster=tr.party.map { |p| [p.species,p.form,p.level,p.gender,p.moves.map(&:id)] }
        A.need(roster==T::TEAM.fetch(key) && tr.trainer_type==T::TYPES.fetch(key),"Poni Skull used non-USUM opponents")
        AlolaPrimaryV01PoniSkullGateProbe.fights << key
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
  def self.walk(tag,mid=6075)
    $player.autosave_steps=0
    File.readlines("Data/alola-primary-v01-poni-skull-#{tag}.csv",chomp:true).each do |line|
      d,x,y=line.split(",").map { |v| Integer(v) }
      N.step(d,[mid,x,y])
    end
  end
  def self.press(tag)
    id,_,stand,*_=T::ACTORS.fetch(tag)
    at=[6075,*stand]
    J::Y.action(id,8,at,at,8,timeout:255)
    T.outcome
  end
  def self.run(phase,nonce,saves,profile)
    AlolaPrimaryV01LillieProbe.ensure_stone_catalog
    A.need(BlueAlolaV01IkiGrandTrial.prepare_catalog! && BlueAlolaV01FirstNihilego.prepare_catalog! &&
      BlueAlolaV01SophoclesTrial.prepare_catalog! && T::F::H::M::B::C::F.prepare_catalog! && T::F.prepare_catalog!,
      "Poni Skull prior catalog unavailable")
    slot=File.expand_path(SaveData.get_full_path("File A"))
    A.need(File.dirname(slot).casecmp?(saves) && Dir.children(saves)==[File.basename(slot)],"Poni Skull save outside QA")
    old=File.binread(slot)
    doc=SaveData.read_from_file(slot)
    A.need(SaveData.valid?(doc),"Poni Skull needs authentic returned flute")
    SaveData.mark_values_as_unloaded
    Game.load(doc)
    AlolaIkiSeamSaveBoundary.install!
    A.need(T.install!,"Poni Skull entrance hook unavailable")
    $game_system.encounter_disabled=true
    Input.singleton_class.prepend(J::DialogueInput)
    T.singleton_class.prepend(Dialogue)
    TrainerBattle.singleton_class.prepend(Team)
    BattleCreationHelperMethods.singleton_class.prepend(Scene)
    $bag.singleton_class.prepend(Bag)
    self.full=false
    self.fights=[]
    H.commands=0
    inv=T::INV.inventory
    box=File.join(profile,phase+"-fence")
    Dir.mkdir(box)
    if phase=="poni_skull_gate_v01"
      A.need(A.position==[6009,48,24] && T.state==[] && !T.canyon_ready?,"Poni Skull did not start from Seafolk flute return")
      party=Marshal.dump($player.party)
      H.scene(box) do
        walk(:village,6009)
        J::Y.action(4,8,[6009,26,2],[6074,20,34],8,timeout:160)
        walk(:wilds,6074)
        J::Y.action(17,6,[6074,49,41],[6075,2,31],6,timeout:160)
        walk(:first)
        weak=Pokemon.new(:ROWLET,1)
        AlolaPrimaryV01SeawardRescueProbe.prep(weak,:GROWL,weak:true)
        $player.party.replace([weak])
        H.move=:GROWL
        A.need(press(:first)==:retry && T.state==[],"Skull defeat already freed the gate")
        good=Pokemon.new(:GARDEVOIR,98)
        good.moves=[Pokemon::Move.new(:MOONBLAST)]
        $player.party.replace([good])
        H.move=:MOONBLAST
        A.need(press(:first)==:won && !T.canyon_ready?,"first Skull win skipped second battle")
        walk(:last)
        A.need(press(:last)==:won && !T.canyon_ready?,"Skull battle skipped Plumeria")
        $player.party.replace(Marshal.load(party))
        walk(:plumeria)
        self.full=true
        A.need(press(:plumeria)==:bag_full && T::INV.inventory==inv && T.state.include?(:plumeria),
          "full bag lost the Poisonium Z or Plumeria scene")
        self.full=false
        A.need(press(:plumeria)==:rewarded && !T.canyon_ready?,"Plumeria duplicated or skipped Lillie")
        walk(:lillie)
        pk=$player.able_party.first
        pk.hp=1
        A.need(press(:lillie)==:healed && pk.hp==pk.totalhp && T.canyon_ready?,"Lillie did not heal and open canyon approach")
        walk(:north)
      end
      A.need(fights==[:first,:first,:last] && T::INV.inventory==inv.merge(T::CRYSTAL=>1),"Skull gate witness or Poisonium Z failed")
      mark=MARK
    elsif phase=="poni_skull_gate_v01_cold"
      A.need(T.canyon_ready? && T.state.include?(:reward) && fights.empty? && T::INV.inventory==inv,
        "Poni Skull and Plumeria did not persist")
      mark=COLD
    else
      raise "unknown Poni Skull phase"
    end
    A.need(A.position==[6075,28,1] && File.binread(slot)==old && Dir.empty?(box),"Poni Skull altered older saves")
    A.need(Game.save("File A",safe:true),"could not save the Skull clearance") if mark==MARK
    File.binwrite("Data/alola-home6027-#{phase}.txt",[nonce,mark,6075,9].join(","))
    puts mark
  ensure
    self.full=false
  end
end
