# frozen_string_literal: true
require_relative "alola_primary_v01_aether_mansion_native"
require_relative "alola_primary_v01_aether_lusamine"
module AlolaPrimaryV01AetherLusamineProbe
  T=BlueAlolaV01AetherLusamine
  P=AlolaPrimaryV01AetherMansionProbe
  A=P::A
  J=P::J
  H=P::H
  N=P::N
  MARK="ALOLA_PRIMARY_V01_AETHER_LUSAMINE_COSMOEM_NATIVE_OK"
  COLD="ALOLA_PRIMARY_V01_AETHER_LUSAMINE_COSMOEM_REOPEN_OK"
  class << self
    attr_accessor :witnesses
  end
  module Dialogue
    def say(text); J.show_for_qa { super(text) }; end
  end
  module Team
    def start_core(t,*)
      if T.active?
        r=t.party.map { |p| [p.species,p.form,p.level,p.gender,p.ability_id,p.moves.map(&:id),p.item_id] }
        A.need(t.name=="Lusamine" && t.trainer_type==T::TYPE && r==T::TEAM,"Lusamine USUM roster differs")
        AlolaPrimaryV01AetherLusamineProbe.witnesses+=1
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
  def self.walk(tag)
    $player.autosave_steps=0
    File.readlines("Data/alola-primary-v01-aether-lusamine-#{tag}.csv",chomp:true).each do |row|
      d,x,y=row.split(",").map { |v| Integer(v) }
      N.step(d,[6107,x,y])
    end
  end
  def self.press(tag)
    id,_,stand,*_=T::ROWS.fetch(tag)
    at=[6107,*stand]
    J::Y.action(id,8,at,at,8,timeout:255)
    T.outcome
  end
  def self.run(phase,nonce,saves,profile)
    AlolaPrimaryV01LillieProbe.ensure_stone_catalog
    A.need(BlueAlolaV01IkiGrandTrial.prepare_catalog! && BlueAlolaV01FirstNihilego.prepare_catalog! &&
      BlueAlolaV01SophoclesTrial.prepare_catalog! && T::M::B::C::F.prepare_catalog!,"Lusamine prior catalogs unavailable")
    slot=File.expand_path(SaveData.get_full_path("File A"))
    A.need(File.dirname(slot).casecmp?(saves) && Dir.children(saves)==[File.basename(slot)],"Lusamine save outside QA")
    old=File.binread(slot)
    doc=SaveData.read_from_file(slot)
    A.need(SaveData.valid?(doc),"Lusamine needs authentic Poipole victory")
    SaveData.mark_values_as_unloaded
    Game.load(doc)
    AlolaIkiSeamSaveBoundary.install!
    $game_system.encounter_disabled=true
    Input.singleton_class.prepend(J::DialogueInput)
    T.singleton_class.prepend(Dialogue)
    TrainerBattle.singleton_class.prepend(Team)
    BattleCreationHelperMethods.singleton_class.prepend(Scene)
    self.witnesses=H.commands=0
    inv=T::M::B::G::INV.inventory
    dex=[:COSMOG,:COSMOEM].map { |k| $player.owned?(k) }
    box=File.join(profile,phase+"-fence")
    Dir.mkdir(box)
    if phase=="aether_lusamine_v01"
      A.need(A.position==[6107,14,17] && T.state==0 && !T.cosmoem?,"Cosmog changed before the real confrontation")
      party=Marshal.dump($player.party)
      H.scene(box) do
        walk(:lillie)
        A.need(press(:lillie)==:challenged && !T.cosmoem?,"Lillie did not establish the Lusamine conflict")
        walk(:lusamine)
        weak=Pokemon.new(:ROWLET,1)
        AlolaPrimaryV01SeawardRescueProbe.prep(weak,:GROWL,weak:true)
        $player.party.replace([weak])
        H.move=:GROWL
        A.need(press(:lusamine)==:retry && !T.cosmoem? && T.state==1,"Lusamine victory gate skipped after defeat")
        good=Pokemon.new(:MEWTWO,98)
        good.moves=[Pokemon::Move.new(:PSYCHIC)]
        good.heal
        $player.party.replace([good])
        H.move=:PSYCHIC
        A.need(press(:lusamine)==:won && T.cosmoem? && !T.poniready?,"Lusamine's flight or Cosmoem did not follow the win")
        $player.party.replace(Marshal.load(party))
        walk(:nebby)
        A.need(press(:nebby)==:cosmoem && T.owns?(:nebby),"transformed Nebby was not visible in the actual chamber")
        walk(:recon)
        A.need(press(:recon)==:explained && press(:recon)==:already_explained && T.poniready?,"Recon follow-up not persisted")
        walk(:exit)
      end
      A.need(witnesses==2,"Lusamine defeat/rematch did not execute two actual battles")
      mark=MARK
    elsif phase=="aether_lusamine_v01_cold"
      A.need(T.poniready? && T.cosmoem? && witnesses.zero? && [3,4,5].all? { |id| $game_self_switches[[6107,id,"A"]] } &&
        $game_self_switches[[6107,6,"B"]],"Lusamine, Guzma or transformed Nebby replayed after restart")
      mark=COLD
    else
      raise "unknown Aether Lusamine phase"
    end
    A.need(A.position==[6107,14,17] && dex==[:COSMOG,:COSMOEM].map { |k| $player.owned?(k) } &&
      T::M::B::G::INV.inventory==inv && File.binread(slot)==old && Dir.empty?(box),
      "the cinematic caught Nebby, changed the original save or opened unrelated paths")
    A.need(Game.save("File A",safe:true),"could not save Lusamine aftermath") if mark==MARK
    File.binwrite("Data/alola-home6027-#{phase}.txt",[nonce,mark,6107,6].join(","))
    puts mark
  end
end
