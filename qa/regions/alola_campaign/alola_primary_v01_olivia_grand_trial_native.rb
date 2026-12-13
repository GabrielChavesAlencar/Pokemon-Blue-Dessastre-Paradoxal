# frozen_string_literal: true
require_relative "alola_primary_v01_life_corridor_native"
require_relative "alola_primary_v01_olivia_grand_trial"

module AlolaPrimaryV01OliviaGrandTrialProbe
  T=BlueAlolaV01OliviaGrandTrial
  Q=AlolaPrimaryV01LifeCorridorProbe
  J=Q::J
  A=Q::A
  H=Q::H
  MARK="ALOLA_PRIMARY_V01_OLIVIA_ROCKIUM_NATIVE_OK"
  COLD="ALOLA_PRIMARY_V01_OLIVIA_ROCKIUM_REOPEN_OK"
  class << self
    attr_accessor :yes,:native
  end
  module Dialogue
    def say(text); J.show_for_qa { super(text) }; end
    def ask; AlolaPrimaryV01OliviaGrandTrialProbe.yes; end
  end
  module Roster
    def start_core(foe,*)
      if T.active?
        a=foe.party.map { |p| [p.species,p.form,p.level,p.gender,p.ability_id,p.moves.map(&:id),p.item_id] }
        A.need(foe.trainer_type==T::TYPE && a==T::TEAM,"Olivia USUM source roster differs")
      end
      super
    end
  end
  module Scene
    def create_battle_scene
      e=super
      if T.active?
        e.extend(H::SceneInput)
        e.extend(Witness)
      end
      e
    end
  end
  module Witness
    def pbStartBattle(b)
      p=b.pbParty(1).compact
      A.need(b.trainerBattle? && p.map(&:species)==[:ANORITH,:LILEEP,:LYCANROC] &&
        p.last.form==1 && p.last.item_id==T::CRYSTAL,"native Olivia lineup did not reach the battle")
      AlolaPrimaryV01OliviaGrandTrialProbe.native+=1
      super
    end
  end

  def self.run(phase,nonce,saves,profile)
    AlolaPrimaryV01LillieProbe.ensure_stone_catalog
    A.need(BlueAlolaV01IkiGrandTrial.prepare_catalog! && BlueAlolaV01LushTotem.prepare_catalog!,
      "Olivia native proof lacks previous regional items")
    slot=File.expand_path(SaveData.get_full_path("File A"))
    A.need(File.dirname(slot).casecmp?(saves) && Dir.children(saves)==[File.basename(slot)],"Olivia save outside QA")
    old=File.binread(slot)
    data=SaveData.read_from_file(slot)
    A.need(SaveData.valid?(data),"Olivia needs authentic Ruins start")
    SaveData.mark_values_as_unloaded
    Game.load(data)
    AlolaIkiSeamSaveBoundary.install!
    $player.autosave_steps=0
    $game_system.encounter_disabled=true
    Input.singleton_class.prepend(J::DialogueInput)
    Q::T.singleton_class.prepend(Q::Dialogue)
    T.singleton_class.prepend(Dialogue)
    TrainerBattle.singleton_class.prepend(Roster)
    BattleCreationHelperMethods.singleton_class.prepend(Scene)
    self.yes=false
    self.native=H.commands=0
    bag=T::INV.inventory
    box=File.join(profile,phase+"-fence")
    Dir.mkdir(box)
    A.need(A.position==[6053,19,27] && T::P.state==4,"not the authenticated exterior Olivia NPC")
    if phase=="olivia_grand_trial_v01"
      A.need(T.state==T::BASE && !T.hano_requested?,"Olivia already beat before starting")
      party=Marshal.dump($player.party)
      H.scene(box) do
        A.need(Q.act(:olivia)==:declined,"Olivia forced the battle when declined")
        self.yes=true
        weak=Pokemon.new(:ROWLET,1)
        AlolaPrimaryV01SeawardRescueProbe.prep(weak,:GROWL,weak:true)
        $player.party.replace([weak])
        A.need(Q.act(:olivia)==:retry && T.state==T::BASE,"Olivia defeat awarded stamp or Hano access")
        strong=Pokemon.new(:LUCARIO,75)
        strong.moves=[Pokemon::Move.new(:AURASPHERE)]
        strong.heal
        $player.party.replace([strong])
        H.move=:AURASPHERE
        A.need(Q.act(:olivia)==:won && T.state[:phase]==:won && !T.hano_requested?,
          "Olivia real victory receipt missing")
        $player.party.replace(Marshal.load(party))
        A.need(Q.act(:olivia)==:awarded && Q.act(:olivia)==:already_awarded && T.hano_requested?,
          "Rockium Z or Akala stamp missing or repeated")
      end
      expected=bag.merge(T::CRYSTAL=>[bag.fetch(T::CRYSTAL,0),1].max)
      A.need(native==2 && T::INV.inventory==expected,"Olivia battles/rewards were not witnessed")
      marker=MARK
    elsif phase=="olivia_grand_trial_v01_cold"
      A.need(T.hano_requested? && T.state[:stamp]=="akala","Olivia stamp and invitation lost")
      H.scene(box) do
        A.need(Q.act(:olivia)==:already_awarded,"Rockium Z replayed after reopening")
      end
      A.need(native.zero? && T::INV.inventory==bag,"cold reopen replayed grand trial")
      marker=COLD
    else
      raise "unknown Olivia grand trial phase"
    end
    A.need(A.position==[6053,19,27] && T.hano_requested? && File.binread(slot)==old && Dir.empty?(box) &&
      !File.exist?("Data/Map6054.rxdata"),"Olivia touched older profile or prematurely mounted Hano")
    A.need(Game.save("File A",safe:true),"could not save Akala Grand Trial") if marker==MARK
    File.binwrite("Data/alola-home6027-#{phase}.txt",[nonce,marker,6053,8].join(","))
    puts marker
  end
end
