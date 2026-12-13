# frozen_string_literal: true
require_relative "alola_primary_v01_aether_garden_native"
require_relative "alola_primary_v01_aether_guzma"
module AlolaPrimaryV01AetherGuzmaProbe
  T=BlueAlolaV01AetherGuzma
  P=AlolaPrimaryV01AetherGardenProbe
  A=P::A
  J=P::J
  H=P::H
  N=P::N
  MARK="ALOLA_PRIMARY_V01_AETHER_GUZMA_NATIVE_OK"
  COLD="ALOLA_PRIMARY_V01_AETHER_GUZMA_REOPEN_OK"
  class << self
    attr_accessor :witnesses
  end
  module Dialogue
    def say(text); J.show_for_qa { super(text) }; end
  end
  module Team
    def start_core(tr,*)
      if T.active?
        k=T.battle_key
        if k==:guzma
          actual=tr.party.map { |p| [p.species,p.form,p.level,p.gender,p.ability_id,p.moves.map(&:id),p.item_id] }
          A.need(actual==T::TEAM && tr.trainer_type==T::GUZMA,"garden Guzma team does not match USUM")
        else
          actual=tr.party.map { |p| [p.species,p.form,p.level,p.gender] }
          A.need(actual==[T::GRUNTS.fetch(k)],"garden grunt identity or Alolan form changed")
        end
        AlolaPrimaryV01AetherGuzmaProbe.witnesses << k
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
    File.readlines("Data/alola-primary-v01-aether-guzma-#{k}.csv",chomp:true).each do |row|
      d,x,y=row.split(",").map { |v| Integer(v) }
      N.step(d,[6091,x,y])
    end
  end
  def self.press(key)
    id,_,st,*_=T::ACTORS.fetch(key)
    w=[6091,*st]
    J::Y.action(id,8,w,w,8,timeout:255)
    T.outcome
  end
  def self.run(phase,nonce,saves,profile)
    AlolaPrimaryV01LillieProbe.ensure_stone_catalog
    A.need(BlueAlolaV01IkiGrandTrial.prepare_catalog! && BlueAlolaV01FirstNihilego.prepare_catalog! &&
      BlueAlolaV01SophoclesTrial.prepare_catalog! && T::C::F.prepare_catalog!,"Aether Guzma prior catalogs unavailable")
    slot=File.expand_path(SaveData.get_full_path("File A"))
    A.need(File.dirname(slot).casecmp?(saves) && Dir.children(saves)==[File.basename(slot)],"Aether Guzma save outside QA")
    old=File.binread(slot)
    doc=SaveData.read_from_file(slot)
    A.need(SaveData.valid?(doc),"Aether Guzma needs authentic garden clearance from 1F")
    SaveData.mark_values_as_unloaded
    Game.load(doc)
    AlolaIkiSeamSaveBoundary.install!
    $game_system.encounter_disabled=true
    Input.singleton_class.prepend(J::DialogueInput)
    T.singleton_class.prepend(Dialogue)
    TrainerBattle.singleton_class.prepend(Team)
    BattleCreationHelperMethods.singleton_class.prepend(Scene)
    self.witnesses=[]
    H.commands=0
    box=File.join(profile,phase+"-fence")
    Dir.mkdir(box)
    if phase=="aether_guzma_v01"
      A.need(A.position==[6091,26,11] && T.state==[] && !T.admitted?,"Aether mansion opened before Guzma")
      party=Marshal.dump($player.party)
      H.scene(box) do
        good=Pokemon.new(:GARDEVOIR,97)
        good.moves=[Pokemon::Move.new(:MOONBLAST),Pokemon::Move.new(:PSYCHIC)]
        $player.party.replace([good])
        H.move=:PSYCHIC
        walk(:golbat)
        A.need(press(:golbat)==:won && !T.admitted?,"Golbat guard did not clear independently")
        H.move=:MOONBLAST
        walk(:raticate)
        A.need(press(:raticate)==:won && !T.admitted?,"Alolan Raticate guard bypassed Guzma")
        walk(:watch)
        A.need(press(:watch)==:warned && witnesses==[:golbat,:raticate],"third guard started an invented fight")
        walk(:guzma)
        weak=Pokemon.new(:ROWLET,1)
        AlolaPrimaryV01SeawardRescueProbe.prep(weak,:GROWL,weak:true)
        $player.party.replace([weak])
        H.move=:GROWL
        A.need(press(:guzma)==:retry && !T.admitted?,"defeat against Guzma opened the mansion")
        good.heal
        $player.party.replace([good])
        H.move=:MOONBLAST
        A.need(press(:guzma)==:won && T.admitted?,"beating Guzma did not unlock the mansion condition")
        $player.party.replace(Marshal.load(party))
        walk(:mansion)
      end
      A.need(witnesses==[:golbat,:raticate,:guzma,:guzma],"garden battles did not occur in main story order")
      mark=MARK
    elsif phase=="aether_guzma_v01_cold"
      A.need(T.admitted? && witnesses.empty? && [5,6,8].all? { |i| $game_self_switches[[6091,i,"A"]] },
        "Aether Guzma victory did not survive reload")
      mark=COLD
    else
      raise "unknown Aether Guzma phase"
    end
    A.need(A.position==[6091,26,11] && File.binread(slot)==old && Dir.empty?(box),"garden boss proof overwrote earlier saves")
    A.need(Game.save("File A",safe:true),"could not save the Aether garden boss") if mark==MARK
    File.binwrite("Data/alola-home6027-#{phase}.txt",[nonce,mark,6091,8].join(","))
    puts mark
  end
end
