# frozen_string_literal: true
require_relative "alola_primary_v01_mina_houseboat_native"
require_relative "alola_primary_v01_mina_trial"
module AlolaPrimaryV01MinaTrialProbe
  T=BlueAlolaV01MinaTrial; P=AlolaPrimaryV01MinaHouseboatProbe
  A=P::A; J=P::J; H=P::H; N=P::N
  MARK="ALOLA_PRIMARY_V01_MINA_PINK_PETAL_NATIVE_OK"
  COLD="ALOLA_PRIMARY_V01_MINA_PINK_PETAL_REOPEN_OK"
  class << self; attr_accessor :full,:fights; end
  module Dialogue
    def say(line); J.show_for_qa { super(line) }; end
  end
  module Bag
    def can_add?(id,*)
      return false if id==T::PETALS[:pink][0] && AlolaPrimaryV01MinaTrialProbe.full
      super
    end
  end
  module Scene
    def create_battle_scene
      s=super
      if T.battle_key==:mina
        s.extend(H::SceneInput)
        s.extend(Metrics)
      end
      s
    end
  end
  module Metrics
    def pbStartBattle(b)
      A.need(b.trainerBattle? && b.pbParty(1).compact.map { |p|
        [p.species,p.form,p.level,p.gender,p.ability_id,p.moves.map(&:id),p.item_id] }==T::TEAM,
        "Mina native team does not match the USUM roster")
      AlolaPrimaryV01MinaTrialProbe.fights+=1
      super
    end
    def pbFightMenu(index,*)
      if $player.party.first.species==:MEWTWO
        H.move=@battle.battlers[1].species==:GRANBULL ? :SLUDGEBOMB : :FLAMETHROWER
      end
      super
    end
  end
  def self.press
    at=[6111,12,8]
    J::Y.action(2,8,at,at,8,timeout:220)
    T.outcome
  end
  def self.run(phase,nonce,saves,profile)
    AlolaPrimaryV01LillieProbe.ensure_stone_catalog
    A.need(BlueAlolaV01IkiGrandTrial.prepare_catalog! && BlueAlolaV01FirstNihilego.prepare_catalog! &&
      BlueAlolaV01SophoclesTrial.prepare_catalog! && T::H::R::T::F.prepare_catalog! &&
      T::H::R::T::M::B::C::F.prepare_catalog! && T.prepare_catalog!,"Mina's key items are unavailable")
    slot=File.expand_path(SaveData.get_full_path("File A"))
    A.need(File.dirname(slot).casecmp?(saves) && Dir.children(saves)==[File.basename(slot)],"Mina trial save outside QA")
    old=File.binread(slot)
    doc=SaveData.read_from_file(slot)
    A.need(SaveData.valid?(doc),"Mina trial needs the authentic houseboat arrival")
    SaveData.mark_values_as_unloaded
    Game.load(doc)
    AlolaIkiSeamSaveBoundary.install!
    $game_system.encounter_disabled=true
    Input.singleton_class.prepend(J::DialogueInput)
    T.singleton_class.prepend(Dialogue)
    BattleCreationHelperMethods.singleton_class.prepend(Scene)
    $bag.singleton_class.prepend(Bag)
    self.full=false; self.fights=0
    inv=T::INV.inventory
    pink=T::PETALS[:pink][0]
    box=File.join(profile,phase+"-fence")
    Dir.mkdir(box)
    if phase=="mina_trial_v01"
      A.need(A.position==[6111,11,15] && T.state==[],"Mina trial already started")
      party=Marshal.dump($player.party)
      H.scene(box) do
        $player.autosave_steps=0
        File.readlines("Data/alola-primary-v01-mina-trial-walk.csv",chomp:true).each do |line|
          d,x,y=line.split(",").map { |n| Integer(n) }
          N.step(d,[6111,x,y])
        end
        weak=Pokemon.new(:ROWLET,1)
        AlolaPrimaryV01SeawardRescueProbe.prep(weak,:GROWL,weak:true)
        $player.party.replace([weak])
        H.move=:GROWL
        A.need(press==:retry && T.state==[],"Mina defeat advanced the petal quest")
        ready=Pokemon.new(:MEWTWO,98)
        ready.moves=[:FLAMETHROWER,:SLUDGEBOMB].map { |id| Pokemon::Move.new(id) }
        $player.party.replace([ready])
        self.full=true
        A.need(press==:bag_full && T.state==[:won_mina] && T::INV.inventory==inv,"Mina's petal was lost with a full bag")
        $player.party.replace(Marshal.load(party))
        self.full=false
        A.need(press==:received && press==:wait && T.state==[:won_mina,:pink] &&
          T::INV.inventory==inv.merge(pink=>1) && fights==2,"Mina pink petal was duplicated or needed a rematch")
      end
      mark=MARK
    elsif phase=="mina_trial_v01_cold"
      A.need(A.position==[6111,12,8] && T.state==[:won_mina,:pink] && $bag.quantity(pink)==1 &&
        fights.zero?,"Mina pink petal did not survive reopening")
      mark=COLD
    else
      raise "Unknown Mina trial phase"
    end
    A.need(File.binread(slot)==old && Dir.empty?(box),"Mina trial modified older save")
    A.need(Game.save("File A",safe:true),"Could not save Mina and the pink petal") if mark==MARK
    File.binwrite("Data/alola-home6027-#{phase}.txt",[nonce,mark,6111,3].join(","))
    puts mark
  ensure
    self.full=false
  end
end
