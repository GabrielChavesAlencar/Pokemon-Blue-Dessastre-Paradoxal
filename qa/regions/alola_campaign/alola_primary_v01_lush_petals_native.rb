# frozen_string_literal: true
require_relative "alola_primary_v01_hauoli_cemetery_native"
require_relative "alola_primary_v01_lush_petals"
module AlolaPrimaryV01LushPetalsProbe
  G=BlueAlolaV01LushPetals; T=G::T; C=G::C
  P=AlolaPrimaryV01CemeteryProbe
  A=P::A; J=P::J; H=P::H; N=P::N
  MARK="ALOLA_PRIMARY_V01_LUSH_TWO_PETALS_NATIVE_OK"
  COLD="ALOLA_PRIMARY_V01_LUSH_TWO_PETALS_REOPEN_OK"
  class << self; attr_accessor :fights; end
  module Dialogue
    def say(line); J.show_for_qa { super(line) }; end
    def accept_trip?; true; end
  end
  module Scene
    def create_battle_scene
      s=super
      if G::TEAM.key?(T.battle_key)
        s.extend(H::SceneInput)
        s.extend(Metrics)
      end
      s
    end
  end
  module Metrics
    def pbStartBattle(b)
      key=T.battle_key
      A.need(b.trainerBattle? && b.pbParty(1).compact.map { |p|
        [p.species,p.form,p.level,p.gender,p.ability_id,p.moves.map(&:id),p.item_id] }==G::TEAM.fetch(key),
        "Lush petal version used a wrong native roster")
      AlolaPrimaryV01LushPetalsProbe.fights<<key
      super
    end
    def pbFightMenu(index,*)
      H.move=case @battle.battlers[1].species
      when :TREVENANT then :ICEBEAM
      when :SHIINOTIC,:TSAREENA then :FLAMETHROWER
      when :CLOYSTER,:ARAQUANID then :THUNDERBOLT
      else :PSYCHIC
      end
      super
    end
  end
  def self.walk(tag)
    $player.autosave_steps=0
    File.readlines("Data/alola-primary-v01-lush-petals-#{tag}.csv",chomp:true).each do |line|
      d,x,y=line.split(",").map { |n| Integer(n) }
      N.step(d,[6048,x,y])
    end
  end
  def self.press(k)
    id,at=k==:mallow ? [2,[6048,16,49]] : [17,[6048,15,50]]
    J::Y.action(id,8,at,at,8,timeout:245)
    G.outcome
  end
  def self.run(phase,nonce,saves,profile)
    AlolaPrimaryV01LillieProbe.ensure_stone_catalog
    A.need(BlueAlolaV01IkiGrandTrial.prepare_catalog! && BlueAlolaV01FirstNihilego.prepare_catalog! &&
      BlueAlolaV01SophoclesTrial.prepare_catalog! && T::H::R::T::F.prepare_catalog! &&
      T::H::R::T::M::B::C::F.prepare_catalog! && T.prepare_catalog!,"Lush petal catalog unavailable")
    slot=File.expand_path(SaveData.get_full_path("File A"))
    A.need(File.dirname(slot).casecmp?(saves) && Dir.children(saves)==[File.basename(slot)],"Lush relay save outside QA")
    old=File.binread(slot)
    doc=SaveData.read_from_file(slot)
    A.need(SaveData.valid?(doc),"Petal relay requires the true cemetery victory")
    SaveData.mark_values_as_unloaded
    Game.load(doc)
    AlolaIkiSeamSaveBoundary.install!
    $game_system.encounter_disabled=true
    Input.singleton_class.prepend(J::DialogueInput)
    G.singleton_class.prepend(Dialogue)
    BattleCreationHelperMethods.singleton_class.prepend(Scene)
    self.fights=[]
    H.commands=0
    solar=T::H::R::T.solar?
    inv=T::INV.inventory
    items=[:green,:blue].map { |k| T::PETALS.fetch(k)[0] }
    box=File.join(profile,phase+"-fence")
    Dir.mkdir(box)
    if phase=="lush_petals_v01"
      A.need(A.position==[6033,18,6] && T.next_step==:won_lush,"Lush petals started without Ilima")
      party=Marshal.dump($player.party)
      H.scene(box) do
        J::Y.action(2,8,[6033,18,6],[6048,16,50],8,timeout:185)
        good=Pokemon.new(:MEWTWO,98)
        good.moves=[:ICEBEAM,:THUNDERBOLT,:FLAMETHROWER,:PSYCHIC].map { |m| Pokemon::Move.new(m) }
        $player.party.replace([good])
        walk(:lana)
        A.need(press(:lana)==(solar ? :wrong_captain : :blue),"Wrong Lush Jungle battle edition")
        walk(:mallow)
        A.need(press(:mallow)==(solar ? :green : :both_petals),"Mallow's petal or native version battle differs")
        if solar
          walk(:back_to_lana)
          A.need(press(:lana)==:both_petals,"Lana did not hand over the second petal")
        end
        $player.party.replace(Marshal.load(party))
      end
      expected=inv.merge(items.to_h { |id| [id,1] })
      A.need(fights==[solar ? :mallow : :lana] && T.done?(:blue_green) && T::INV.inventory==expected,
        "Lush relay did not grant exactly two petals after one battle")
      mark=MARK
    elsif phase=="lush_petals_v01_cold"
      A.need(T.done?(:blue_green) && A.position==(solar ? [6048,15,50] : [6048,16,49]) &&
        items.all? { |item| $bag.quantity(item)==1 } && fights.empty?,"Both Lush petals did not survive reopening")
      mark=COLD
    else
      raise "Unknown Lush petals proof"
    end
    A.need(File.binread(slot)==old && Dir.empty?(box),"Lush relay overwrote the earlier checkpoint")
    A.need(Game.save("File A",safe:true),"Could not save two Lush petals") if mark==MARK
    File.binwrite("Data/alola-home6027-#{phase}.txt",[nonce,mark,6048,2].join(","))
    puts mark
  end
end
