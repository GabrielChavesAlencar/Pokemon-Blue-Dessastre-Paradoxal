# frozen_string_literal: true
require_relative "alola_primary_v01_poni_pickups_native"
require_relative "alola_primary_v01_poni_berry_piles"
module AlolaPrimaryV01PoniBerryPilesProbe
  T=BlueAlolaV01PoniBerryPiles
  P=AlolaPrimaryV01PoniPickupsProbe
  A=P::A
  H=P::H
  N=P::N
  J=P::J
  MARK="ALOLA_PRIMARY_V01_PONI_DAILY_BERRIES_NATIVE_OK"
  COLD="ALOLA_PRIMARY_V01_PONI_DAILY_BERRIES_REOPEN_OK"
  TODAY=742000
  class << self
    attr_accessor :day,:block,:fights
  end
  module Dialogue
    def say(text); J.show_for_qa { super(text) }; end
    def stamp; AlolaPrimaryV01PoniBerryPilesProbe.day; end
  end
  module Bag
    def can_add?(id,*)
      return false if AlolaPrimaryV01PoniBerryPilesProbe.block==id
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
      tag=T.battle_key
      wanted=T.daily(tag,AlolaPrimaryV01PoniBerryPilesProbe.day)[1]
      p=b.pbParty(1).compact
      A.need(b.wildBattle? && p.one? && [p.first.species,p.first.level]==[:CRABRAWLER,wanted] && !b.disablePokeBalls,
        "Poni berry ambush is not the real catchable Crabrawler")
      AlolaPrimaryV01PoniBerryPilesProbe.fights << tag
      super
    end
  end
  def self.walk(tag)
    $player.autosave_steps=0
    File.readlines("Data/alola-primary-v01-poni-berries-#{tag}.csv",chomp:true).each do |line|
      d,x,y=line.split(",").map { |v| Integer(v) }
      N.step(d,[6074,x,y])
    end
  end
  def self.press(key)
    id,_,st,*_=T::ACTORS.fetch(key)
    at=[6074,*st]
    J::Y.action(id,8,at,at,8,timeout:255)
    T.outcome
  end
  def self.run(phase,nonce,saves,profile)
    AlolaPrimaryV01LillieProbe.ensure_stone_catalog
    A.need(BlueAlolaV01IkiGrandTrial.prepare_catalog! && BlueAlolaV01FirstNihilego.prepare_catalog! &&
      BlueAlolaV01SophoclesTrial.prepare_catalog! && T::P::P::Q::M::B::C::F.prepare_catalog!,"Poni berry prior catalog unavailable")
    slot=File.expand_path(SaveData.get_full_path("File A"))
    A.need(File.dirname(slot).casecmp?(saves) && Dir.children(saves)==[File.basename(slot)],"Poni berry outside QA save")
    old=File.binread(slot)
    doc=SaveData.read_from_file(slot)
    A.need(SaveData.valid?(doc),"Poni berries require valid prior travels")
    SaveData.mark_values_as_unloaded
    Game.load(doc)
    AlolaIkiSeamSaveBoundary.install!
    $game_system.encounter_disabled=true
    Input.singleton_class.prepend(J::DialogueInput)
    T.singleton_class.prepend(Dialogue)
    BattleCreationHelperMethods.singleton_class.prepend(Scene)
    $bag.singleton_class.prepend(Bag)
    self.day=TODAY
    self.block=nil
    self.fights=[]
    H.commands=0
    inv=T::INV.inventory
    box=File.join(profile,phase+"-fence")
    Dir.mkdir(box)
    if phase=="poni_berries_v01"
      A.need(A.position==[6074,50,41] && T.state=={},"Poni berry piles started precollected")
      party=Marshal.dump($player.party)
      H.scene(box) do
        T::ACTORS.each_key do |key|
          walk(key)
          if key==:nw
            weak=Pokemon.new(:ROWLET,1)
            AlolaPrimaryV01SeawardRescueProbe.prep(weak,:GROWL,weak:true)
            $player.party.replace([weak])
            H.move=:GROWL
            A.need(press(key)==:retry && T.state=={},"defeat cleared Crabrawler")
          end
          good=Pokemon.new(:MEWTWO,98)
          good.moves=[Pokemon::Move.new(:PSYCHIC)]
          $player.party.replace([good])
          H.move=:PSYCHIC
          if key==:nw
            self.block=T.daily(key,TODAY)[0].last
            A.need(press(key)==:bag_full && T.state[key]==[TODAY,:clear] && T::INV.inventory==inv,
              "full bag rerolled, partially gave, or lost the first berry pile")
            self.block=nil
          end
          A.need(press(key)==:collected && press(key)==:already_today,"Poni berry pile duplicated its daily reward")
        end
        $player.party.replace(Marshal.load(party))
        walk(:east)
      end
      wanted=inv.dup
      T::ACTORS.each_key { |k| T.daily(k,TODAY)[0].each { |id| wanted[id]=wanted.fetch(id,0)+1 } }
      A.need(fights==[:nw,:nw,:north,:ne] && T::INV.inventory==wanted,"Poni berry witness or bag totals wrong")
      mark=MARK
    elsif phase=="poni_berries_v01_cold"
      A.need(T.state.values==Array.new(3){[TODAY,:collected]} && T::INV.inventory==inv,
        "Poni berry daily receipts did not persist")
      H.scene(box) do
        walk(:nw)
        A.need(press(:nw)==:already_today && fights.empty?,"same-day berry fight repeated after restart")
        self.day=TODAY-1
        A.need(press(:nw)==:clock_back && fights.empty?,"clock rollback regenerated a Poni pile")
        self.day=TODAY+1
        strong=Pokemon.new(:MEWTWO,98)
        strong.moves=[Pokemon::Move.new(:PSYCHIC)]
        $player.party.replace([strong])
        H.move=:PSYCHIC
        A.need(press(:nw)==:collected && fights==[:nw] && T.state[:nw]==[TODAY+1,:collected],
          "new day did not regenerate the Poni berry pile")
      end
      mark=COLD
    else
      raise "unknown Poni berry phase"
    end
    A.need(File.binread(slot)==old && Dir.empty?(box),"Poni berry scenario modified earlier save")
    A.need(Game.save("File A",safe:true),"could not save Poni berries") if mark==MARK
    File.binwrite("Data/alola-home6027-#{phase}.txt",[nonce,mark,6074,16].join(","))
    puts mark
  ensure
    self.block=nil
  end
end
