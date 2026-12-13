# frozen_string_literal: true
require_relative "alola_primary_v01_aether_rescue_dock_native"
require_relative "alola_primary_v01_aether_rescue_faba"
module AlolaPrimaryV01AetherRescueFabaProbe
  F=BlueAlolaV01AetherRescueFaba
  D=F::D
  Q=AlolaPrimaryV01AetherRescueDockProbe
  A=Q::A
  J=Q::J
  H=Q::H
  N=Q::N
  MARK="ALOLA_PRIMARY_V01_AETHER_FABA_AND_DOCK_ITEMS_NATIVE_OK"
  COLD="ALOLA_PRIMARY_V01_AETHER_FABA_AND_DOCK_ITEMS_REOPEN_OK"
  class << self
    attr_accessor :full,:fights
  end
  module Dialogue
    def say(text); J.show_for_qa { super(text) }; end
  end
  module Bag
    def can_add?(id,*)
      return false if id==F::TOXIC && AlolaPrimaryV01AetherRescueFabaProbe.full
      super
    end
  end
  module Team
    def start_core(tr,*)
      if F.active?
        roster=tr.party.map { |p| [p.species,p.form,p.level,p.gender,p.ability_id,p.moves.map(&:id),p.item_id] }
        A.need(roster==F::TEAM && tr.trainer_type==F::TYPE,"Faba's roster is not the USUM Hypno")
        AlolaPrimaryV01AetherRescueFabaProbe.fights+=1
      end
      super
    end
  end
  module Scene
    def create_battle_scene
      s=super
      s.extend(H::SceneInput) if F.active?
      s
    end
  end
  def self.walk(key,map=6088)
    $player.autosave_steps=0
    File.readlines("Data/alola-primary-v01-aether-faba-#{key}.csv",chomp:true).each do |row|
      d,x,y=row.split(",").map { |v| Integer(v) }
      N.step(d,[map,x,y])
    end
  end
  def self.pick(key)
    id,_,stand,*_=F::ITEMS.fetch(key)
    at=[6088,*stand]
    J::Y.action(id,8,at,at,8,timeout:255)
    F.outcome
  end
  def self.faba
    J::Y.action(6,8,[6089,19,21],[6089,19,21],8,timeout:255)
    F.outcome
  end
  def self.run(phase,nonce,saves,profile)
    AlolaPrimaryV01LillieProbe.ensure_stone_catalog
    A.need(BlueAlolaV01IkiGrandTrial.prepare_catalog! && BlueAlolaV01FirstNihilego.prepare_catalog! &&
      BlueAlolaV01SophoclesTrial.prepare_catalog! && F.prepare_catalog!,"Aether 1F catalog unavailable")
    stock=GameData::Item.get(:TM06)
    slot=File.expand_path(SaveData.get_full_path("File A"))
    A.need(File.dirname(slot).casecmp?(saves) && Dir.children(saves)==[File.basename(slot)],"Aether 1F save outside QA")
    old=File.binread(slot)
    doc=SaveData.read_from_file(slot)
    A.need(SaveData.valid?(doc),"Faba needs the authentic defeated dock checkpoint")
    SaveData.mark_values_as_unloaded
    Game.load(doc)
    AlolaIkiSeamSaveBoundary.install!
    A.need(D::T.install! && D.install! && F.install!,"Aether Faba runtime hooks unavailable")
    $game_system.encounter_disabled=true
    Input.singleton_class.prepend(J::DialogueInput)
    F.singleton_class.prepend(Dialogue)
    $bag.singleton_class.prepend(Bag)
    TrainerBattle.singleton_class.prepend(Team)
    BattleCreationHelperMethods.singleton_class.prepend(Scene)
    self.full=false
    self.fights=H.commands=0
    before=F::INV.inventory
    box=File.join(profile,phase+"-fence")
    Dir.mkdir(box)
    if phase=="aether_rescue_faba_v01"
      A.need(A.position==[6088,16,7] && D.cleared? && !F.labs_unlocked?,"Faba or labs opened before the 1F confrontation")
      current=Marshal.dump($player.party)
      expected=before.dup
      H.scene(box) do
        F::ITEMS.each do |key,row|
          item=row.last
          walk(key)
          if key==:toxic
            self.full=true
            A.need(pick(key)==:bag_full && F::INV.inventory==expected,"full bag consumed Toxic")
            self.full=false
          end
          A.need(pick(key)==:obtained,"Aether pickup failed at its owned tile")
          expected[item]=expected.fetch(item,0)+1
          A.need(F::INV.inventory==expected,"Aether dock item did not add exactly one")
        end
        walk("lift")
        J::Y.action(1,8,[6088,16,7],[6089,19,21],8,timeout:160)
        weak=Pokemon.new(:ROWLET,1)
        AlolaPrimaryV01SeawardRescueProbe.prep(weak,:GROWL,weak:true)
        $player.party.replace([weak])
        H.move=:GROWL
        A.need(faba==:retry && !F.labs_unlocked?,"losing to Faba opened B2F")
        good=Pokemon.new(:GARDEVOIR,96)
        good.moves=[Pokemon::Move.new(:MOONBLAST)]
        $player.party.replace([good])
        H.move=:MOONBLAST
        A.need(faba==:won && F.labs_unlocked?,"native Faba victory did not allow the basement")
        $player.party.replace(Marshal.load(current))
        walk("lab_lift",6089)
      end
      A.need(fights==2 && F::INV.inventory==expected,"Faba battles changed the dock pickups")
      mark=MARK
    elsif phase=="aether_rescue_faba_v01_cold"
      A.need(F.labs_unlocked? && fights.zero? && F::ITEMS.values.all? { |i,*| $game_self_switches[[6088,i,"A"]] } &&
        F::INV.inventory==before,"Faba victory or dock pickups did not survive reopen")
      mark=COLD
    else
      raise "unknown Aether Faba phase"
    end
    A.need(A.position==[6089,19,6] && GameData::Item.get(:TM06).equal?(stock) &&
      GameData::Item.get(F::TOXIC).move==:TOXIC && File.binread(slot)==old && Dir.empty?(box),
      "Aether changed stock TM06 or an earlier save")
    A.need(Game.save("File A",safe:true),"could not save Faba confrontation") if mark==MARK
    File.binwrite("Data/alola-home6027-#{phase}.txt",[nonce,mark,6089,6].join(","))
    puts mark
  ensure
    self.full=false
  end
end
