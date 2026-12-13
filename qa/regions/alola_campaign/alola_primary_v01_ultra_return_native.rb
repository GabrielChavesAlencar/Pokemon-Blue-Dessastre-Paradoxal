# frozen_string_literal: true
require_relative "alola_primary_v01_ultra_necrozma_native"
require_relative "alola_primary_v01_ultra_return"
module AlolaPrimaryV01UltraReturnProbe
  R=BlueAlolaV01UltraReturn
  T=AlolaPrimaryV01MegaloTowerProbe
  A=T::A; J=T::J; H=T::H; N=T::N
  MARK="ALOLA_PRIMARY_V01_ULTRA_RETURN_NATIVE_OK"
  COLD="ALOLA_PRIMARY_V01_ULTRA_RETURN_REOPEN_OK"
  class << self; attr_accessor :yes,:bag_full; end
  module Dialogue
    def say(line); J.show_for_qa { super(line) }; end
    def ask(_); AlolaPrimaryV01UltraReturnProbe.yes; end
  end
  module Bag
    def can_add?(item,*)
      return false if item==R::BEAST && AlolaPrimaryV01UltraReturnProbe.bag_full
      super
    end
  end
  def self.walk(mid,tag)
    $player.autosave_steps=0
    File.readlines("Data/alola-primary-v01-ultra-return-#{tag}.csv",chomp:true).each do |line|
      d,x,y=line.split(",").map { |v| Integer(v) }
      N.step(d,[mid,x,y])
    end
  end
  def self.actor(id,at,dest=at)
    J::Y.action(id,8,at,dest,8,timeout:175)
    R.outcome
  end
  def self.run(phase,nonce,saves,profile)
    AlolaPrimaryV01LillieProbe.ensure_stone_catalog
    A.need(BlueAlolaV01IkiGrandTrial.prepare_catalog! && BlueAlolaV01FirstNihilego.prepare_catalog! &&
      BlueAlolaV01SophoclesTrial.prepare_catalog! && R::T::F.prepare_catalog! && R::T::M::B::C::F.prepare_catalog!,
      "Ultra return catalog not available")
    slot=File.expand_path(SaveData.get_full_path("File A"))
    A.need(File.dirname(slot).casecmp?(saves) && Dir.children(saves)==[File.basename(slot)],"Ultra return save outside QA")
    old=File.binread(slot)
    doc=SaveData.read_from_file(slot)
    A.need(SaveData.valid?(doc),"Ultra return requires actual Ultra Necrozma victory")
    SaveData.mark_values_as_unloaded
    Game.load(doc)
    AlolaIkiSeamSaveBoundary.install!
    $game_system.encounter_disabled=true
    Input.singleton_class.prepend(J::DialogueInput)
    R.singleton_class.prepend(Dialogue)
    $bag.singleton_class.prepend(Bag)
    self.yes=self.bag_full=false
    inv=R::T::INV.inventory
    box=File.join(profile,phase+"-fence")
    Dir.mkdir(box)
    if phase=="ultra_return_v01"
      A.need(A.position==[6093,15,43] && R.available? && R.state.empty?,"Ultra return skipped the tower")
      H.scene(box) do
        T.walk(:from_platform)
        T.port(:down)
        T.walk(:from_elevator)
        T.port(:into_city)
        walk(6092,:down_city)
        A.need(actor(1,[6092,26,32])==:declined && !R.passed?(:poipole),"Optional Poipole was automatically taken")
        party=$player.party.dup
        leader=party.find(&:able?)
        A.need(leader,"The disposable profile needs one conscious Pokémon")
        $player.party.replace([leader])
        self.yes=true
        A.need(actor(1,[6092,26,32])==:received && $player.party.last.species==:POIPOLE &&
          $player.party.last.level==40 && actor(1,[6092,26,32])==:already_received && $player.party.length==2,
          "Poipole was not added natively once")
        gift=$player.party.last
        if party.length<6
          $player.party.replace(party+[gift])
        else
          $player.party.replace(party)
          A.need($PokemonStorage.pbStoreCaught(gift)>=0,"Could not preserve the successful test gift in PC")
        end
        self.yes=false
        walk(6092,:to_companion)
        A.need(actor(2,[6092,25,32])==:declined && !R.returned?,"Return canceled but still changed map")
        self.yes=true
        A.need(actor(2,[6092,25,32],[6080,30,11])==:returned && R.returned?,"Return missed the real altar")
        walk(6080,:to_lusamine)
        self.bag_full=true
        A.need(actor(7,[6080,24,10])==:bag_full && !R.rewarded? && R::T::INV.inventory==inv,
          "Full bag lost the Beast Balls")
        self.bag_full=false
        A.need(actor(7,[6080,24,10])==:rewarded && actor(7,[6080,24,10])==:already_rewarded &&
          R::T::INV.inventory==inv.merge(R::BEAST=>inv.fetch(R::BEAST,0)+3),"Lusamine failed to give exactly 3 Beast Balls")
        walk(6080,:to_canyon)
      end
      mark=MARK
    elsif phase=="ultra_return_v01_cold"
      A.need(A.position==[6080,26,40] && R.rewarded? && R.passed?(:poipole) && $bag.has?(R::BEAST,3) &&
        $game_map.events[2].character_name.empty? && R::T::INV.inventory==inv,"Return milestones did not survive reopening")
      mark=COLD
    else
      raise "Unknown Ultra return phase"
    end
    A.need(File.binread(slot)==old && Dir.empty?(box),"Ultra return modified the previous checkpoint")
    A.need(Game.save("File A",safe:true),"Could not save Ultra return") if mark==MARK
    File.binwrite("Data/alola-home6027-#{phase}.txt",[nonce,mark,6080,3].join(","))
    puts mark
  ensure
    self.bag_full=false
  end
end
