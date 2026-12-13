# frozen_string_literal: true
require_relative "alola_primary_v01_vast_poni_third_native"
require_relative "alola_primary_v01_vast_poni_final_valley"
module AlolaPrimaryV01VastPoniFinalValleyProbe
  T=BlueAlolaV01VastPoniFinalValley
  P=AlolaPrimaryV01VastPoniThirdProbe
  A=P::A
  H=P::H
  N=P::N
  J=AlolaPrimaryV01VastPoniEntryProbe::J
  MARK="ALOLA_PRIMARY_V01_VAST_PONI_VALLEY_NATIVE_OK"
  COLD="ALOLA_PRIMARY_V01_VAST_PONI_VALLEY_REOPEN_OK"
  class << self
    attr_accessor :rosters
  end
  module Dialogue
    def say(text); J.show_for_qa { super(text) }; end
  end
  module Scene
    def create_battle_scene
      s=super
      if T.active?
        s.extend(H::SceneInput)
        s.extend(Metrics)
      end
      s
    end
  end
  module Metrics
    def pbStartBattle(b)
      k=T.battle_key
      actual=b.pbParty(1).compact.map { |p| [p.species,p.form,p.level,p.gender,p.item_id] }
      A.need(b.trainerBattle? && b.singleBattle? && actual==T::TEAMS.fetch(k),"final valley team did not match USUM")
      AlolaPrimaryV01VastPoniFinalValleyProbe.rosters << k
      super
    end
  end
  def self.walk(tag)
    $player.autosave_steps=0
    File.readlines("Data/alola-primary-v01-vast-poni-valley-#{tag}.csv",chomp:true).each do |line|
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
      BlueAlolaV01SophoclesTrial.prepare_catalog! && T::T::C::E::G::F.prepare_catalog! &&
      T::T::C::E::M::B::C::F.prepare_catalog!,"Vast Poni valley prior catalog missing")
    slot=File.expand_path(SaveData.get_full_path("File A"))
    A.need(File.dirname(slot).casecmp?(saves) && Dir.children(saves)==[File.basename(slot)],"Vast Poni valley save outside QA")
    old=File.binread(slot)
    doc=SaveData.read_from_file(slot)
    A.need(SaveData.valid?(doc),"Vast Poni valley needs three gallery crossings")
    SaveData.mark_values_as_unloaded
    Game.load(doc)
    AlolaIkiSeamSaveBoundary.install!
    $game_system.encounter_disabled=true
    Input.singleton_class.prepend(J::DialogueInput)
    T.singleton_class.prepend(Dialogue)
    BattleCreationHelperMethods.singleton_class.prepend(Scene)
    self.rosters=[]
    H.commands=0
    inv=T::INV.inventory
    box=File.join(profile,phase+"-fence")
    Dir.mkdir(box)
    if phase=="vast_poni_final_valley_v01"
      A.need(A.position==[6079,43,6] && T.state==[] && !T.trial_ready?,"Vast Poni valley precompleted")
      party=Marshal.dump($player.party)
      H.scene(box) do
        [:hiroshi,:heather,:eric].each do |k|
          walk(k)
          good=Pokemon.new(:MEWTWO,98)
          good.moves=[Pokemon::Move.new(:MOONBLAST)]
          $player.party.replace([good])
          H.move=:MOONBLAST
          A.need(press(k)==:won && press(k)==:already_won && !T.trial_ready?,"valley trainer repeated or skipped Lillie")
        end
        $player.party.replace(Marshal.load(party))
        walk(:lillie)
        ally=$player.able_party.first
        ally.hp=1
        A.need(press(:lillie)==:healed && ally.hp==ally.totalhp && T.trial_ready? &&
          press(:lillie)==:already_healed,"Lillie missed final valley healing gate")
        walk(:trial)
      end
      A.need(rosters==[:hiroshi,:heather,:eric],"Vast Poni valley bypassed a trainer")
      mark=MARK
    elsif phase=="vast_poni_final_valley_v01_cold"
      A.need(T.trial_ready? && rosters.empty?,"Vast Poni valley gate replayed on reopen")
      mark=COLD
    else
      raise "unknown Vast Poni final valley phase"
    end
    A.need(A.position==[6079,43,6] && T::INV.inventory==inv && File.binread(slot)==old && Dir.empty?(box),
      "Vast Poni valley changed an earlier save")
    A.need(Game.save("File A",safe:true),"could not save valley gate") if mark==MARK
    File.binwrite("Data/alola-home6027-#{phase}.txt",[nonce,mark,6079,14].join(","))
    puts mark
  end
end
