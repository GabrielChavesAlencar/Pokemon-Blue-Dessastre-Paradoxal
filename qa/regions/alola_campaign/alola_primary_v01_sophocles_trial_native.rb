# frozen_string_literal: true
require_relative "alola_primary_v01_hokulani_observatory_native"
require_relative "alola_primary_v01_sophocles_trial"
module AlolaPrimaryV01SophoclesTrialProbe
  T=BlueAlolaV01SophoclesTrial
  P=AlolaPrimaryV01HokulaniObservatoryProbe
  A=P::A
  J=P::J
  H=P::H
  N=P::N
  MARK="ALOLA_PRIMARY_V01_SOPHOCLES_ROLLER_TOGEDEMARU_NATIVE_OK"
  COLD="ALOLA_PRIMARY_V01_SOPHOCLES_ROLLER_TOGEDEMARU_REOPEN_OK"
  class << self
    attr_accessor :commands,:yes,:fights,:allies
  end
  module Dialogue
    def ask(_question); AlolaPrimaryV01SophoclesTrialProbe.yes; end
    def command_for(_n,_grid); AlolaPrimaryV01SophoclesTrialProbe.commands.shift || :quit; end
  end
  module Scene
    def create_battle_scene
      s=super
      if T::W.active? && T::W.tag.is_a?(Array) && T::W.tag.first==:sophocles
        s.extend(H::SceneInput)
        s.extend(Metrics)
      end
      s
    end
  end
  module Metrics
    def pbStartBattle(b)
      mon=b.pbParty(1).first
      q=AlolaPrimaryV01SophoclesTrialProbe
      n=T::W.tag.last
      A.need([mon.species,mon.level,mon.item_id]==T::ROSTER[n].values_at(0,2,6),"Hokulani puzzle called wrong Pokémon")
      A.need(b.totemBattle==[:DEFENSE,2] && b.sosBattle && mon.ability_id==:LIGHTNINGROD,"missing native Totem rules") if n==2
      q.fights<<n
      super
    end
    def pbSOSJoin(i)
      A.need(@battle.battlers[1].stages[:DEFENSE]==2 && @battle.disablePokeBalls,"missing native Totem defense/no-capture")
      AlolaPrimaryV01SophoclesTrialProbe.allies<<@battle.battlers[i].species
      super
    end
  end
  def self.walk(tag)
    $player.autosave_steps=0
    File.readlines("Data/alola-primary-v01-sophocles-#{tag}.csv",chomp:true).each do |row|
      d,x,y=row.split(",").map { |v| Integer(v) }
      N.step(d,[6060,x,y])
    end
  end
  def self.molayne
    at=[6060,17,66]
    J::Y.action(10,8,at,at,8,timeout:100)
    T.outcome
  end
  def self.run(phase,nonce,saves,profile)
    AlolaPrimaryV01LillieProbe.ensure_stone_catalog
    A.need(BlueAlolaV01IkiGrandTrial.prepare_catalog! && BlueAlolaV01FirstNihilego.prepare_catalog! && T.prepare_catalog!,
      "Sophocles mask and prior story items not registered")
    slot=File.expand_path(SaveData.get_full_path("File A"))
    A.need(File.dirname(slot).casecmp?(saves) && Dir.children(saves)==[File.basename(slot)],"Roller save outside QA")
    old=File.binread(slot)
    data=SaveData.read_from_file(slot)
    A.need(SaveData.valid?(data),"Roller needs the completed three-Charjabug search")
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
    self.yes=false
    self.commands=[]
    self.fights=[]
    self.allies=[]
    H.commands=0
    box=File.join(profile,phase+"-fence")
    Dir.mkdir(box)
    bag=T::INV.inventory
    if phase=="sophocles_trial_v01"
      A.need(A.position==[6060,15,66] && T.state[:round]==0,"puzzle not starting on unplayed first grid")
      party=Marshal.dump($player.party)
      H.scene(box) do
        self.commands=[:se,:quit]
        A.need(P.act(:panel)==:declined && T.state[:moves]==[:se] && fights.empty?,
          "partial Roller moves did not persist without battle")
        self.commands=[:nw]
        A.need(P.act(:panel)==:refused_battle && fights.empty?,"refused Elekid encounter triggered")
        self.yes=true
        pk=Pokemon.new(:CAMERUPT,76)
        pk.moves=[Pokemon::Move.new(:FLAMETHROWER)]
        pk.heal
        $player.party.replace([pk])
        H.move=:FLAMETHROWER
        A.need(P.act(:panel)==:won && T.state[:round]==1,"Elekid did not advance first grid")
        self.commands=T::M::DOCUMENTED[1].dup
        pk.heal
        A.need(P.act(:panel)==:won && T.state[:round]==2,"Electabuzz did not advance the second grid")
        self.commands=T::M::DOCUMENTED[2].dup
        pk.heal
        A.need(P.act(:panel)==:won && T.state[:round]==3,"Togedemaru did not complete the third grid")
        $player.party.replace(Marshal.load(party))
        A.need(P.act(:panel)==:awarded && P.act(:panel)==:already_awarded,"lost Electrium Z or duplicate")
        walk("mask")
        A.need(molayne==:given && molayne==:already_given && T.mask_given?,"Molayne forgot mask or duplicated it")
      end
      want=bag.merge(T::CRYSTAL=>[1,bag.fetch(T::CRYSTAL,0)].max,T::MASK=>1)
      A.need(fights==[0,1,2] && allies.first==:SKARMORY && T::INV.inventory==want,"wrong Hokulani battles/rewards")
      marker=MARK
    elsif phase=="sophocles_trial_v01_cold"
      A.need(A.position==[6060,17,66] && T.mask_given?,"Hokulani mask or circuit result lost")
      H.scene(box) do
        A.need(molayne==:already_given,"Molayne replayed mask")
        walk("panel")
        A.need(P.act(:panel)==:already_awarded,"Sophocles replayed crystal or recruited Totem again")
        walk("mask")
      end
      A.need(fights.empty? && T::INV.inventory==bag,"reopening reset the Roller result")
      marker=COLD
    else
      raise "unknown Sophocles trial phase"
    end
    A.need(A.position==[6060,17,66] && T.mask_given? && File.binread(slot)==old && Dir.empty?(box),
      "Hokulani modified earlier Observatory save")
    A.need(Game.save("File A",safe:true),"could not save Sophocles trial") if marker==MARK
    File.binwrite("Data/alola-home6027-#{phase}.txt",[nonce,marker,6060,10].join(","))
    puts marker
  end
end
