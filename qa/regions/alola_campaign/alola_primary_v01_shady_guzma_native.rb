# frozen_string_literal: true
require_relative "alola_primary_v01_shady_roof_native"
require_relative "alola_primary_v01_shady_guzma"
module AlolaPrimaryV01ShadyGuzmaProbe
  T=BlueAlolaV01ShadyGuzma
  P=AlolaPrimaryV01ShadyRoofProbe
  Q=AlolaPrimaryV01ShadyCluesProbe
  A=P::A
  J=P::J
  H=P::H
  N=P::N
  MARK="ALOLA_PRIMARY_V01_SHADY_GUZMA_YUNGOOS_NANU_NATIVE_OK"
  COLD="ALOLA_PRIMARY_V01_SHADY_GUZMA_YUNGOOS_NANU_REOPEN_OK"
  class << self
    attr_accessor :yes,:battles
  end
  module Dialogue
    def say(line); J.show_for_qa { super(line) }; end
    def ask(_); AlolaPrimaryV01ShadyGuzmaProbe.yes; end
  end
  module Team
    def start_core(tr,*)
      if T.active?
        roster=tr.party.map { |p| [p.species,p.form,p.level,p.gender,p.ability_id,p.moves.map(&:id),p.item_id] }
        A.need(tr.trainer_type==T::TYPE && roster==T::TEAM,"Shady Guzma used the wrong generation or phase team")
        AlolaPrimaryV01ShadyGuzmaProbe.battles+=1
      end
      super
    end
  end
  module Fight
    def create_battle_scene
      s=super
      s.extend(H::SceneInput) if T.active?
      s
    end
  end
  def self.walk(tag)
    $player.autosave_steps=0
    File.readlines("Data/alola-primary-v01-shady-guzma-#{tag}.csv",chomp:true).each do |row|
      m,d,x,y=row.split(",").map { |v| Integer(v) }
      N.step(d,[m,x,y])
    end
  end
  def self.act(key)
    m,_,i,_,at,d,*_=T::ACTORS.fetch(key)
    J::Y.action(i,d,[m,*at],[m,*at],d,timeout:220)
    T.outcome
  end
  def self.exit_house
    walk("lair-exit")
    P.port(:out_lair)
    P.walk("roof-return")
    P.port(:out_roof)
    N.step(4,[6070,28,41])
    Q.walk("upper-return")
    Q.port(:out_upper)
    Q.walk("floor-return")
    Q.port(:out_house)
    walk("nanu")
  end
  def self.run(phase,nonce,saves,profile)
    AlolaPrimaryV01LillieProbe.ensure_stone_catalog
    A.need(BlueAlolaV01IkiGrandTrial.prepare_catalog! && BlueAlolaV01FirstNihilego.prepare_catalog! &&
      BlueAlolaV01SophoclesTrial.prepare_catalog!,"Shady Guzma inherited item catalog unavailable")
    slot=File.expand_path(SaveData.get_full_path("File A"))
    A.need(File.dirname(slot).casecmp?(saves) && Dir.children(saves)==[File.basename(slot)],"Shady Guzma save not isolated")
    old=File.binread(slot)
    doc=SaveData.read_from_file(slot)
    A.need(SaveData.valid?(doc),"Shady Guzma needs real roof traversal")
    SaveData.mark_values_as_unloaded
    Game.load(doc)
    AlolaIkiSeamSaveBoundary.install!
    $game_system.encounter_disabled=true
    Input.singleton_class.prepend(J::DialogueInput)
    T.singleton_class.prepend(Dialogue)
    TrainerBattle.singleton_class.prepend(Team)
    BattleCreationHelperMethods.singleton_class.prepend(Fight)
    self.yes=false
    self.battles=H.commands=0
    inv=T::INV.inventory
    box=File.join(profile,phase+"-fence")
    Dir.mkdir(box)
    if phase=="shady_guzma_v01"
      A.need(A.position==[6070,16,57] && T.state && !T.rescued?,"Yungoos was rescued before Guzma")
      team=Marshal.dump($player.party)
      H.scene(box) do
        A.need(act(:guzma)==:declined && battles.zero?,"Guzma did not respect refusal")
        self.yes=true
        weak=Pokemon.new(:ROWLET,1)
        AlolaPrimaryV01SeawardRescueProbe.prep(weak,:GROWL,weak:true)
        $player.party.replace([weak])
        A.need(act(:guzma)==:retry && !T.rescued? && !$game_self_switches[[6008,3,"B"]],"Guzma loss released Yungoos")
        pk=Pokemon.new(:AMPHAROS,94)
        pk.moves=[Pokemon::Move.new(:POWERGEM)]
        pk.heal
        $player.party.replace([pk])
        H.move=:POWERGEM
        A.need(act(:guzma)==:rescued && T.rescued? && !T.return_to_aether? &&
          $game_self_switches[[6070,13,"A"]],"victory did not send Yungoos back")
        $player.party.replace(Marshal.load(team))
        walk("chest")
        A.need(act(:chest)==:taken && act(:chest)==:already_taken,"Buginium Z repeated or missing")
        exit_house
        $player.party.first.hp=1
        A.need(act(:nanu)==:advised && T.return_to_aether? && $player.party.first.hp==$player.party.first.totalhp,
          "Nanu did not heal the team and send Acerola to Aether")
        A.need(act(:nanu)==:already_advised,"Nanu repeated the handoff")
      end
      A.need(T::INV.inventory==inv.merge(T::GIFT=>[inv.fetch(T::GIFT,0),1].max) && battles==2,
        "Shady Guzma battle count or chest contents are wrong")
      marker=MARK
    elsif phase=="shady_guzma_v01_cold"
      A.need(A.position==[6008,28,11] && T.return_to_aether? && T.state[:chest],"Yungoos or prize not saved")
      H.scene(box) do
        A.need(act(:nanu)==:already_advised && battles.zero?,"Nanu or Guzma replayed after reopen")
      end
      A.need(T::INV.inventory==inv,"Shady rescue changed award again")
      marker=COLD
    else
      raise "unknown Shady Guzma phase"
    end
    A.need(A.position==[6008,28,11] && File.binread(slot)==old && Dir.empty?(box),"Shady Guzma rewrote an earlier proof")
    A.need(Game.save("File A",safe:true),"could not save Yungoos rescue") if marker==MARK
    File.binwrite("Data/alola-home6027-#{phase}.txt",[nonce,marker,6008,3].join(","))
    puts marker
  end
end
