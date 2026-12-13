# frozen_string_literal: true
require_relative "alola_primary_v01_aether_house_native"
require_relative "alola_primary_v01_aether_house_skull"
module AlolaPrimaryV01AetherHouseSkullProbe
  T=BlueAlolaV01AetherHouseSkull
  P=AlolaPrimaryV01AetherHouseProbe
  A=P::A
  J=P::J
  H=P::H
  N=P::N
  MARK="ALOLA_PRIMARY_V01_AETHER_HOUSE_LILLIE_SKULL_NATIVE_OK"
  COLD="ALOLA_PRIMARY_V01_AETHER_HOUSE_LILLIE_SKULL_REOPEN_OK"
  class << self
    attr_accessor :yes,:count,:full,:lines
  end
  module Dialogue
    def say(line); AlolaPrimaryV01AetherHouseSkullProbe.lines<<line; end
    def ask; AlolaPrimaryV01AetherHouseSkullProbe.yes; end
  end
  module FullBag
    def can_add?(item,*)
      return false if item==T::GIFT && AlolaPrimaryV01AetherHouseSkullProbe.full
      super
    end
  end
  module Roster
    def start_core(tr,*)
      if T.active?
        A.need(tr.trainer_type==T::TYPE && tr.party.map { |p| [p.species,p.level,p.gender] }==[[:DROWZEE,33,0]],
          "Wrong team for Aether House Skull recruit")
        AlolaPrimaryV01AetherHouseSkullProbe.count+=1
      end
      super
    end
  end
  module Arena
    def create_battle_scene
      s=super
      s.extend(H::SceneInput) if T.active?
      s
    end
  end
  def self.walk(tag)
    $player.autosave_steps=0
    File.readlines("Data/alola-primary-v01-aether-skull-#{tag}.csv",chomp:true).each do |row|
      d,x,y=row.split(",").map { |v| Integer(v) }
      N.step(d,[6067,x,y])
    end
  end
  def self.act(key)
    id,_,at,d,*_=T::ACTORS.fetch(key)
    J::Y.action(id,d,[6067,*at],[6067,*at],d,timeout:180)
    T.outcome
  end
  def self.run(phase,nonce,saves,profile)
    AlolaPrimaryV01LillieProbe.ensure_stone_catalog
    A.need(BlueAlolaV01IkiGrandTrial.prepare_catalog! && BlueAlolaV01FirstNihilego.prepare_catalog! &&
      BlueAlolaV01SophoclesTrial.prepare_catalog!,"Aether House Skull inherited catalog unavailable")
    slot=File.expand_path(SaveData.get_full_path("File A"))
    A.need(File.dirname(slot).casecmp?(saves) && Dir.children(saves)==[File.basename(slot)],"Aether pátio save outside QA")
    old=File.binread(slot)
    doc=SaveData.read_from_file(slot)
    A.need(SaveData.valid?(doc),"Skull exterior needs the genuine Acerola handoff")
    SaveData.mark_values_as_unloaded
    Game.load(doc)
    AlolaIkiSeamSaveBoundary.install!
    A.need(T.install!,"Aether Skull step scene did not install")
    $game_system.encounter_disabled=true
    Input.singleton_class.prepend(J::DialogueInput)
    T.singleton_class.prepend(Dialogue)
    TrainerBattle.singleton_class.prepend(Roster)
    BattleCreationHelperMethods.singleton_class.prepend(Arena)
    $bag.singleton_class.prepend(FullBag)
    self.count=H.commands=0
    self.yes=self.full=false
    self.lines=[]
    inv=T::INV.inventory
    box=File.join(profile,phase+"-fence")
    Dir.mkdir(box)
    if phase=="aether_skull_v01"
      A.need(A.position==[6067,36,17] && T.state==0 && !T.route14_ready?,"Skull scene before real house visit")
      team=Marshal.dump($player.party)
      H.scene(box) do
        walk("skull")
        A.need(T.state==1 && lines.map { |s| s.split(":").first }==["Recruta","Lillie"],"No owned Lillie threat scene")
        A.need(act(:skull)==:declined && count.zero?,"Skull forced unwanted battle")
        self.yes=true
        weak=Pokemon.new(:ROWLET,1)
        AlolaPrimaryV01SeawardRescueProbe.prep(weak,:GROWL,weak:true)
        $player.party.replace([weak])
        A.need(act(:skull)==:retry && !T.route14_ready?,"Skull defeat unlocked Route 14")
        pk=Pokemon.new(:ABSOL,80)
        pk.moves=[Pokemon::Move.new(:NIGHTSLASH)]
        pk.heal
        $player.party.replace([pk])
        H.move=:NIGHTSLASH
        A.need(act(:skull)==:won && T.route14_ready?,"Skull win did not release Lillie")
        $player.party.replace(Marshal.load(team))
        walk("lillie")
        self.full=true
        A.need(act(:lillie)==:bag_full && T.route14_ready? && T::INV.inventory==inv,"Lillie's deferred gift blocked story")
        self.full=false
        A.need(act(:lillie)==:given && act(:lillie)==:already_given,"Lillie repeated or lost five Luxury Balls")
      end
      A.need(count==2 && T::INV.inventory==inv.merge(T::GIFT=>inv.fetch(T::GIFT,0)+5),"Lillie/Skull results not exact")
      marker=MARK
    elsif phase=="aether_skull_v01_cold"
      A.need(A.position==[6067,35,19] && T.state==3 && T.route14_ready?,"Lillie visit not saved")
      H.scene(box) do
        A.need(act(:lillie)==:already_given && count.zero? && lines.empty?,"Lillie encounter repeated on reopen")
      end
      A.need(T::INV.inventory==inv,"Aether battle reopened with a duplicate gift")
      marker=COLD
    else
      raise "unknown Aether House Skull phase"
    end
    A.need(A.position==[6067,35,19] && $game_self_switches[[6067,3,"A"]] &&
      T.route14_ready? && !File.exist?("Data/Map6023.rxdata") && File.binread(slot)==old &&
      Dir.empty?(box),"Aether Skull scene opened unmounted area or changed earlier save")
    A.need(Game.save("File A",safe:true),"could not save Lillie rescue") if marker==MARK
    File.binwrite("Data/alola-home6027-#{phase}.txt",[nonce,marker,6067,4].join(","))
    puts marker
  ensure
    self.full=false
  end
end
