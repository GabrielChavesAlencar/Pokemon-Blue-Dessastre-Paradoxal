# frozen_string_literal: true
require_relative "alola_primary_v01_poni_wild_encounters_native"
require_relative "alola_primary_v01_poni_wilds_trainers"
module AlolaPrimaryV01PoniWildsTrainersProbe
  T=BlueAlolaV01PoniWildsTrainers
  P=AlolaPrimaryV01PoniWildsProbe
  A=P::A
  H=P::H
  N=P::N
  J=AlolaPrimaryV01AetherDepartPoniProbe::J
  MARK="ALOLA_PRIMARY_V01_PONI_WILDS_TRAINERS_NATIVE_OK"
  COLD="ALOLA_PRIMARY_V01_PONI_WILDS_TRAINERS_REOPEN_OK"
  class << self
    attr_accessor :full,:yes,:proofs
  end
  module Dialogues
    def say(line); J.show_for_qa { super(line) }; end
    def ask; AlolaPrimaryV01PoniWildsTrainersProbe.yes; end
  end
  module Bag
    def can_add?(id,*)
      return false if id==T::REWARD && AlolaPrimaryV01PoniWildsTrainersProbe.full
      super
    end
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
      r=b.pbParty(1).compact.map { |p| [p.species,p.form,p.level,p.gender,p.item_id] }
      A.need(r==T::TEAMS.fetch(k).flatten(1) && b.trainerBattle?,"Poni trainer roster changed")
      if k==:couple
        A.need(!b.singleBattle? && b.opponent.size==2 && b.player.size==1 && !$PokemonGlobal.partner,
          "Cara and Douglas must form the proper native Double Battle")
      else
        A.need(b.singleBattle?,"Poni single battle was incorrectly paired")
      end
      AlolaPrimaryV01PoniWildsTrainersProbe.proofs << k
      super
    end
  end
  def self.walk(k)
    $player.autosave_steps=0
    File.readlines("Data/alola-primary-v01-poni-trainers-#{k}.csv",chomp:true).each do |line|
      d,x,y=line.split(",").map { |v| Integer(v) }
      N.step(d,[6074,x,y])
    end
  end
  def self.press(k)
    id,_,at,*_=T::ACTORS.fetch(k)
    same=[6074,*at]
    J::Y.action(id,8,same,same,8,timeout:255)
    T.outcome
  end
  def self.run(phase,nonce,saves,profile)
    AlolaPrimaryV01LillieProbe.ensure_stone_catalog
    A.need(BlueAlolaV01IkiGrandTrial.prepare_catalog! && BlueAlolaV01FirstNihilego.prepare_catalog! &&
      BlueAlolaV01SophoclesTrial.prepare_catalog! && T::P::P::Q::M::B::C::F.prepare_catalog!,"Poni trainer prior catalog missing")
    slot=File.expand_path(SaveData.get_full_path("File A"))
    A.need(File.dirname(slot).casecmp?(saves) && Dir.children(saves)==[File.basename(slot)],"Poni trainer save outside QA")
    old=File.binread(slot)
    doc=SaveData.read_from_file(slot)
    A.need(SaveData.valid?(doc),"Poni trainer proof needs actual earlier crossing")
    SaveData.mark_values_as_unloaded
    Game.load(doc)
    AlolaIkiSeamSaveBoundary.install!
    $game_system.encounter_disabled=true
    Input.singleton_class.prepend(J::DialogueInput)
    T.singleton_class.prepend(Dialogues)
    BattleCreationHelperMethods.singleton_class.prepend(Scene)
    $bag.singleton_class.prepend(Bag)
    self.full=self.yes=false
    self.proofs=[]
    H.commands=0
    inv=T::INV.inventory
    box=File.join(profile,phase+"-fence")
    Dir.mkdir(box)
    if phase=="poni_wilds_trainers_v01"
      A.need(A.position==[6074,50,41] && T.state==[],"Poni trainer chain began with prefilled wins")
      party=Marshal.dump($player.party)
      H.scene(box) do
        walk(:pre_julia)
        A.need(press(:julia)==:other_trainers && proofs.empty?,"Julia fought before any of the five")
        walk(:pre_back)
        self.yes=true
        T::NORMAL.each do |key|
          walk(key)
          if key==:elwood
            weak=Pokemon.new(:ROWLET,1)
            AlolaPrimaryV01SeawardRescueProbe.prep(weak,:GROWL,weak:true)
            $player.party.replace([weak])
            H.move=:GROWL
            A.need(press(key)==:retry && T.state==[],"Poni trainer defeat recorded a win")
          end
          good=Pokemon.new(:MEWTWO,99)
          good.moves=[Pokemon::Move.new(:FLAMETHROWER)]
          reserve=Pokemon.new(:MEWTWO,98)
          reserve.moves=[Pokemon::Move.new(:FLAMETHROWER)]
          $player.party.replace(key==:couple ? [good,reserve] : [good])
          H.move=:FLAMETHROWER
          A.need(press(key)==:won && press(key)==:already_won,"winning Poni trainer did not survive repeat interaction")
        end
        walk(:julia)
        $player.party.each(&:heal)
        self.full=true
        A.need(press(:julia)==:won && press(:julia)==:bag_full && T::INV.inventory==inv,
          "full bag lost Julia's prize")
        self.full=false
        A.need(press(:julia)==:awarded && press(:julia)==:already_awarded,"Julia did not hand over one Focus Sash")
        $player.party.replace(Marshal.load(party))
        walk(:east)
      end
      A.need(proofs==[:elwood,*T::NORMAL,:julia] &&
        T::INV.inventory==inv.merge(T::REWARD=>inv.fetch(T::REWARD,0)+1),"Poni trainer proof missed a fight or duplicated prize")
      mark=MARK
    elsif phase=="poni_wilds_trainers_v01_cold"
      A.need(T.state==[*T::NORMAL,:julia,:gift] && proofs.empty? && T::INV.inventory==inv,"Poni trainers/prize were not saved")
      mark=COLD
    else
      raise "unknown Poni trainer phase"
    end
    A.need(A.position==[6074,50,41] && File.binread(slot)==old && Dir.empty?(box),"Poni trainers overwrote a previous save")
    A.need(Game.save("File A",safe:true),"could not save Poni trainer wins") if mark==MARK
    File.binwrite("Data/alola-home6027-#{phase}.txt",[nonce,mark,6074,9].join(","))
    puts mark
  ensure
    self.full=false
  end
end
