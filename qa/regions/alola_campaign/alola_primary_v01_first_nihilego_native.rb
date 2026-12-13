# frozen_string_literal: true
require_relative "alola_primary_v01_aether_visit_native"
require_relative "alola_primary_v01_first_nihilego"

module AlolaPrimaryV01FirstNihilegoProbe
  T=BlueAlolaV01FirstNihilego
  P=AlolaPrimaryV01AetherVisitProbe
  J=P::J
  A=P::A
  H=P::H
  N=P::N
  MARK="ALOLA_PRIMARY_V01_NIHILEGO_FIRST_NATIVE_OK"
  COLD="ALOLA_PRIMARY_V01_NIHILEGO_FIRST_REOPEN_OK"
  class << self
    attr_accessor :yes,:started,:auras
  end
  module Dialogue
    def ask; AlolaPrimaryV01FirstNihilegoProbe.yes; end
  end
  module Scene
    def create_battle_scene
      s=super
      if T::W.active? && T::W.tag==:first_nihilego
        s.extend(H::SceneInput)
        s.extend(Metrics)
      end
      s
    end
  end
  module Metrics
    def pbStartBattle(b)
      p=b.pbParty(1).first
      A.need(p.species==:NIHILEGO && p.level==27 && p.name=="???" && b.totemBattle==[:DEFENSE,2],
        "first Nihilego native identity or aura missing")
      AlolaPrimaryV01FirstNihilegoProbe.started+=1
      @aura_seen=false
      super
    end
    def pbFightMenu(*args)
      if !@aura_seen
        A.need(@battle.battlers[1].stages[:DEFENSE]==2 && !@battle.canRun && @battle.disablePokeBalls,
          "first Nihilego native Defense aura or fight rules missing")
        @aura_seen=true
        AlolaPrimaryV01FirstNihilegoProbe.auras+=1
      end
      super
    end
  end
  def self.dock
    $player.autosave_steps=0
    File.readlines("Data/alola-primary-v01-nihilego-wicke.csv",chomp:true).each do |row|
      d,x,y=row.split(",").map { |v| Integer(v) }
      N.step(d,[6088,x,y])
    end
  end
  def self.wicke
    at=[6088,31,18]
    J::Y.action(3,4,at,at,4,timeout:130)
    T.outcome
  end
  def self.run(phase,nonce,saves,profile)
    AlolaPrimaryV01LillieProbe.ensure_stone_catalog
    orig=GameData::Item.get(:TM29).move
    A.need(BlueAlolaV01IkiGrandTrial.prepare_catalog! && T.prepare_catalog!,"first Aether regional TM missing")
    slot=File.expand_path(SaveData.get_full_path("File A"))
    A.need(File.dirname(slot).casecmp?(saves) && Dir.children(saves)==[File.basename(slot)],"Nihilego save outside QA")
    old=File.binread(slot)
    data=SaveData.read_from_file(slot)
    A.need(SaveData.valid?(data),"Nihilego needs first Aether walkthrough checkpoint")
    SaveData.mark_values_as_unloaded
    Game.load(data)
    AlolaIkiSeamSaveBoundary.install!
    $player.autosave_steps=0
    $game_system.encounter_disabled=true
    Input.singleton_class.prepend(J::DialogueInput)
    P::T.singleton_class.prepend(P::Dialogue)
    T.singleton_class.prepend(Dialogue)
    T::W.install!
    BattleCreationHelperMethods.singleton_class.prepend(Scene)
    self.started=self.auras=H.commands=0
    bag=T::INV.inventory
    seen=$player.seen?(:NIHILEGO)
    caught=$player.owned?(:NIHILEGO)
    box=File.join(profile,phase+"-fence")
    Dir.mkdir(box)
    if phase=="first_nihilego_v01"
      A.need(A.position==[6089,16,35] && T.state==0,"wrong Lusamine encounter stage")
      party=Marshal.dump($player.party)
      H.scene(box) do
        self.yes=false
        A.need(P.press(:lusamine)==:declined && T.state==0 && started.zero?,"declined Nihilego counted")
        self.yes=true
        weak=Pokemon.new(:ROWLET,1)
        AlolaPrimaryV01SeawardRescueProbe.prep(weak,:GROWL,weak:true)
        $player.party.replace([weak])
        A.need(P.press(:lusamine)==:retry && T.state==0,"Nihilego loss opened departure")
        strong=Pokemon.new(:ALAKAZAM,70)
        strong.moves=[Pokemon::Move.new(:PSYCHIC)]
        strong.heal
        $player.party.replace([strong])
        H.move=:PSYCHIC
        A.need(P.press(:lusamine)==:won && T.warded?,"Nihilego native victory missing")
        $player.party.replace(Marshal.load(party))
        P.walk("garden-return")
        P.port(:into_hall)
        # The first-visit elevator return at (19,6) follows the same approved hall.
        File.readlines("Data/alola-primary-v01-nihilego-hall-exit.csv",chomp:true).each do |line|
          d,x,y=line.split(",").map { |v| Integer(v) }
          N.step(d,[6089,x,y])
        end
        P.port(:into_dock)
        dock
        A.need(wicke==:given && wicke==:already_given && T.ulaula_requested?,
          "Wicke's Psychic machine or Ula'ula receipt missing")
      end
      A.need(T::INV.inventory==bag.merge(T::TM=>1) && started==2 && auras==2,"Nihilego fight or gift receipt incomplete")
      marker=MARK
    elsif phase=="first_nihilego_v01_cold"
      A.need(A.position==[6088,31,18] && T.ulaula_requested? && T.state==3,"Aether departure authorization lost")
      H.scene(box) { A.need(wicke==:already_given,"Wicke repeated Psychic gift") }
      A.need(T::INV.inventory==bag && started.zero?,"Nihilego replayed on cold path")
      marker=COLD
    else
      raise "unknown first Nihilego phase"
    end
    A.need(A.position==[6088,31,18] && $player.seen?(:NIHILEGO)==seen &&
      $player.owned?(:NIHILEGO)==caught && GameData::Item.get(:TM29).move==orig &&
      File.binread(slot)==old && Dir.empty?(box) && !File.exist?("Data/Map6006.rxdata"),
      "first Aether changed species records, stock TM29 or unmounted Ula'ula")
    A.need(Game.save("File A",safe:true),"could not save Aether departure") if marker==MARK
    File.binwrite("Data/alola-home6027-#{phase}.txt",[nonce,marker,6088,8].join(","))
    puts marker
  end
end
