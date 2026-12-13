# frozen_string_literal: true
require_relative "alola_primary_v01_exeggutor_ferry_native"
require_relative "alola_primary_v01_exeggutor_rescue"
module AlolaPrimaryV01ExeggutorRescueProbe
  T=BlueAlolaV01ExeggutorRescue
  P=AlolaPrimaryV01ExeggutorFerryProbe
  A=P::A
  J=P::J
  H=P::H
  N=P::N
  MARK="ALOLA_PRIMARY_V01_THREE_PINSIR_NATIVE_OK"
  COLD="ALOLA_PRIMARY_V01_THREE_PINSIR_REOPEN_OK"
  class << self
    attr_accessor :capture,:dex_open,:dex_dismissed,:fights
  end
  module Dialogue
    def say(text); J.show_for_qa { super(text) }; end
  end
  module CaptureDexInput
    def trigger?(button)
      test=AlolaPrimaryV01ExeggutorRescueProbe
      if button==Input::BACK && test.dex_open && !test.dex_dismissed &&
        caller_locations(1,10).any? { |l| l.base_label=="pbSceneBrief" }
        test.dex_dismissed=true
        return true
      end
      super
    end
  end
  module Capture
    def pbCommandMenu(*); 1; end
    def pbDisplayConfirmMessage(*); false; end
    def pbDisplayPausedMessage(text,&anim); pbDisplayMessage(text,true,&anim); end
    def pbItemMenu(index,first,&choose)
      item=GameData::Item.get(:MASTERBALL)
      f=@battle.battlers.fetch(index).pbDirectOpposing(true)
      A.need($bag.has?(item.id) && first && index==0 && f.index==1 && item.battle_use==4,
        "Exeggutor native capture needs the standard Ball menu target")
      A.need(choose.call(item.id,item.battle_use,f.index,-1,self),"native Master Ball callback failed")
    end
    def pbShowPokedex(sp)
      p=AlolaPrimaryV01ExeggutorRescueProbe
      A.need(sp==:PINSIR && $player.owned?(:PINSIR),"Exeggutor native Pokédex opened without capture")
      p.dex_open=true
      super
    ensure
      p.dex_open=false if p
    end
  end
  module Scene
    def create_battle_scene
      s=super
      if T.active?
        s.extend(AlolaPrimaryV01ExeggutorRescueProbe.capture ? Capture : H::SceneInput)
        s.extend(Metrics)
      end
      s
    end
  end
  module Metrics
    def pbStartBattle(b)
      k=T.battle_key; level=T::ACTORS.fetch(k).last
      p=b.pbParty(1).compact
      A.need(b.wildBattle? && !b.disablePokeBalls && p.one? && [p.first.species,p.first.level]==[:PINSIR,level],
        "Exeggutor rescue must be real wild and capturable")
      AlolaPrimaryV01ExeggutorRescueProbe.fights << k
      super
    end
  end
  def self.walk(tag)
    $player.autosave_steps=0
    File.readlines("Data/alola-primary-v01-exeggutor-rescue-#{tag}.csv",chomp:true).each do |line|
      d,x,y=line.split(",").map { |v| Integer(v) }
      N.step(d,[6078,x,y])
    end
  end
  def self.press(k)
    id,_,st,*_=T::ACTORS.fetch(k)
    at=[6078,*st]
    J::Y.action(id,8,at,at,8,timeout:255)
    T.outcome
  end
  def self.run(phase,nonce,saves,profile)
    AlolaPrimaryV01LillieProbe.ensure_stone_catalog
    A.need(BlueAlolaV01IkiGrandTrial.prepare_catalog! && BlueAlolaV01FirstNihilego.prepare_catalog! &&
      BlueAlolaV01SophoclesTrial.prepare_catalog! && T::F::H::M::B::C::F.prepare_catalog!,"Exeggutor rescue prior catalog unavailable")
    slot=File.expand_path(SaveData.get_full_path("File A"))
    A.need(File.dirname(slot).casecmp?(saves) && Dir.children(saves)==[File.basename(slot)],"Exeggutor rescue save outside QA")
    old=File.binread(slot)
    doc=SaveData.read_from_file(slot)
    A.need(SaveData.valid?(doc),"Exeggutor rescue needs the actual boat and briefing save")
    SaveData.mark_values_as_unloaded
    Game.load(doc)
    AlolaIkiSeamSaveBoundary.install!
    $game_system.encounter_disabled=true
    Input.singleton_class.prepend(J::DialogueInput)
    Input.singleton_class.prepend(CaptureDexInput)
    T.singleton_class.prepend(Dialogue)
    BattleCreationHelperMethods.singleton_class.prepend(Scene)
    self.capture=self.dex_open=self.dex_dismissed=false
    self.fights=[]
    H.commands=0
    inv=T::F::D::INV.inventory
    box=File.join(profile,phase+"-fence")
    Dir.mkdir(box)
    if phase=="exeggutor_rescue_v01"
      A.need(A.position==[6078,48,35] && T.state==[],"Exeggutor rescue started pre-cleared")
      party=Marshal.dump($player.party)
      H.scene(box) do
        walk(:shore)
        weak=Pokemon.new(:ROWLET,1)
        AlolaPrimaryV01SeawardRescueProbe.prep(weak,:GROWL,weak:true)
        $player.party.replace([weak])
        H.move=:GROWL
        A.need(press(:shore)==:retry && T.state==[],"Pinsir defeat freed Exeggutor")
        $player.party.replace(Marshal.load(party))
        self.capture=true
        A.need(press(:shore)==:caught && $player.owned?(:PINSIR) && !T.cleared? &&
          press(:shore)==:already_helped,"native capture did not help only first Exeggutor")
        self.capture=false
        caught=Marshal.dump($player.party)
        [:trail,:ridge].each do |key|
          walk(key)
          good=Pokemon.new(:MEWTWO,98)
          good.moves=[Pokemon::Move.new(:FLAMETHROWER)]
          $player.party.replace([good])
          H.move=:FLAMETHROWER
          A.need(press(key)==:won,"Exeggutor Pinsir encounter did not clear from real victory")
        end
        $player.party.replace(Marshal.load(caught))
      end
      spend=GameData::Item.get(:MASTERBALL).consumed_after_use? ? 1 : 0
      wanted=inv.dup
      wanted[:MASTERBALL]-=spend if spend>0
      wanted.delete(:MASTERBALL) if wanted[:MASTERBALL]==0
      A.need(T.cleared? && fights==[:shore,:shore,:trail,:ridge] &&
        T::F::D::INV.inventory==wanted,"main Exeggutor battle results or capture receipt mismatch")
      mark=MARK
    elsif phase=="exeggutor_rescue_v01_cold"
      A.need(T.cleared? && $player.owned?(:PINSIR) && fights.empty?,"Exeggutor rescues or capture reset")
      mark=COLD
    else
      raise "unknown Exeggutor rescue phase"
    end
    A.need(A.position==[6078,23,25] && File.binread(slot)==old && Dir.empty?(box),"Pinsir altered earlier save")
    A.need(Game.save("File A",safe:true),"could not save island rescues") if mark==MARK
    File.binwrite("Data/alola-home6027-#{phase}.txt",[nonce,mark,6078,5].join(","))
    puts mark
  ensure
    self.capture=false
  end
end
