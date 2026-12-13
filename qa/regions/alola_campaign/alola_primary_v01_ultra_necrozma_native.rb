# frozen_string_literal: true
require_relative "alola_primary_v01_megalo_tower_native"
require_relative "alola_primary_v01_ultra_necrozma"
module AlolaPrimaryV01UltraNecrozmaProbe
  B=BlueAlolaV01UltraNecrozma
  P=AlolaPrimaryV01MegaloTowerProbe
  A=P::A
  H=P::H
  J=P::J
  MARK="ALOLA_PRIMARY_V01_ULTRA_NECROZMA_NATIVE_OK"
  COLD="ALOLA_PRIMARY_V01_ULTRA_NECROZMA_REOPEN_OK"
  class << self; attr_accessor :fights,:stock_types; end
  module Dialogue
    def say(line); J.show_for_qa { super(line) }; end
  end
  module Scene
    def create_battle_scene
      s=super
      if B::W.active? && B::W.tag==[:ultra_necrozma,:tower]
        s.extend(H::SceneInput)
        s.extend(Metrics)
      end
      s
    end
  end
  module Metrics
    def pbStartBattle(b)
      p=b.pbParty(1).first
      A.need([p.species,p.form,p.level,p.ability_id,p.moves.map(&:id),p.item_id]==B::PROFILE.values_at(0,1,2,4,5,6) &&
        p.types==B::TYPES && GameData::Species.get_species_form(:NECROZMA,3).types==AlolaPrimaryV01UltraNecrozmaProbe.stock_types &&
        b.totemBattle==B::AURA && !b.sosBattle,"Ultra Necrozma native roster, aura, or stock species changed")
      AlolaPrimaryV01UltraNecrozmaProbe.fights+=1
      super
    end
    def pbFightMenu(index,*)
      foe=@battle.battlers[1]
      unless @initial_ultra_profile_checked
        A.need(foe.pbTypes.sort==B::TYPES.sort && B::AURA.each_slice(2).all? { |s,v| foe.stages[s]==v } &&
          @battle.disablePokeBalls && !@battle.canRun,"Ultra Necrozma effective typing, initial stages, capture, or fleeing drifted")
        @initial_ultra_profile_checked=true
      end
      super
    end
  end
  def self.run(phase,nonce,saves,profile)
    AlolaPrimaryV01LillieProbe.ensure_stone_catalog
    A.need(BlueAlolaV01IkiGrandTrial.prepare_catalog! && BlueAlolaV01FirstNihilego.prepare_catalog! &&
      BlueAlolaV01SophoclesTrial.prepare_catalog! && B::T::U::T::F.prepare_catalog! && B::T::U::T::M::B::C::F.prepare_catalog!,
      "Ultra Necrozma prior catalog unavailable")
    slot=File.expand_path(SaveData.get_full_path("File A"))
    A.need(File.dirname(slot).casecmp?(saves) && Dir.children(saves)==[File.basename(slot)],"Ultra Necrozma save outside QA")
    old=File.binread(slot)
    doc=SaveData.read_from_file(slot)
    A.need(SaveData.valid?(doc),"Ultra Necrozma requires the authentic tower transit")
    SaveData.mark_values_as_unloaded
    Game.load(doc)
    AlolaIkiSeamSaveBoundary.install!
    $game_system.encounter_disabled=true
    Input.singleton_class.prepend(J::DialogueInput)
    B.singleton_class.prepend(Dialogue)
    B::W.install!
    BattleCreationHelperMethods.singleton_class.prepend(Scene)
    self.fights=0
    self.stock_types=GameData::Species.get_species_form(:NECROZMA,3).types.dup
    H.commands=0
    inv=B::T::U::T::INV.inventory
    box=File.join(profile,phase+"-fence")
    Dir.mkdir(box)
    A.need(A.position==B::AT && B::T.ready?,"Ultra Necrozma tower platform missing")
    if phase=="ultra_necrozma_v01"
      A.need(!B.won?,"Ultra Necrozma battle was skipped")
      party=Marshal.dump($player.party)
      H.scene(box) do
        weak=Pokemon.new(:ROWLET,1)
        AlolaPrimaryV01SeawardRescueProbe.prep(weak,:GROWL,weak:true)
        $player.party.replace([weak])
        H.move=:GROWL
        J::Y.action(B::ID,8,B::AT,B::AT,8,timeout:220)
        A.need(B.outcome==:retry && !B.won?,"Losing to Ultra Necrozma restored the light")
        strong=Pokemon.new(:XERNEAS,98)
        strong.moves=[Pokemon::Move.new(:MOONBLAST)]
        $player.party.replace([strong])
        H.move=:MOONBLAST
        J::Y.action(B::ID,8,B::AT,B::AT,8,timeout:220)
        A.need(B.outcome==:won && B.won? && !B.owns?,"Winning did not restore the city's light")
      end
      $player.party.replace(Marshal.load(party))
      A.need(fights==2 && !B::W.active? && GameData::Species.get_species_form(:NECROZMA,3).types==stock_types,
        "Battle hooks leaked or native results were not observed")
      mark=MARK
    elsif phase=="ultra_necrozma_v01_cold"
      A.need(B.won? && !B.owns? && fights.zero? && $game_map.events[B::ID].character_name.empty?,
        "Victory or removal of the boss did not survive reopening")
      mark=COLD
    else
      raise "Unrecognized Ultra Necrozma test case"
    end
    A.need(A.position==B::AT && B::T::U::T::INV.inventory==inv && File.binread(slot)==old && Dir.empty?(box),
      "Ultra Necrozma changed inventory or earlier save")
    A.need(Game.save("File A",safe:true),"could not save Ultra Necrozma checkpoint") if mark==MARK
    File.binwrite("Data/alola-home6027-#{phase}.txt",[nonce,mark,6093,4].join(","))
    puts mark
  end
end
