# frozen_string_literal: true
require_relative "alola_primary_v01_captainless_trial_native"
require_relative "alola_primary_v01_altar_ceremony"
module AlolaPrimaryV01AltarCeremonyProbe
  T=BlueAlolaV01AltarCeremony
  P=AlolaPrimaryV01CaptainlessTrialProbe
  A=P::A
  H=P::H
  J=P::J
  N=P::N
  MARK="ALOLA_PRIMARY_V01_ALTAR_FUSION_DEFEAT_NATIVE_OK"
  WIN="ALOLA_PRIMARY_V01_ALTAR_FUSION_VICTORY_NATIVE_OK"
  COLD="ALOLA_PRIMARY_V01_ALTAR_FUSION_REOPEN_OK"
  class << self
    attr_accessor :yes,:fights
  end
  module Dialogue
    def say(line); J.show_for_qa { super(line) }; end
    def ask(_); AlolaPrimaryV01AltarCeremonyProbe.yes; end
  end
  module Scene
    def create_battle_scene
      s=super
      if T::W.active? && T::W.tag==[:altar,:fusion]
        s.extend(H::SceneInput)
        s.extend(Metrics)
      end
      s
    end
  end
  module Metrics
    def pbStartBattle(b)
      p=b.pbParty(1).first
      want=T.edition[2]
      native=[p.species,p.form,p.level,p.ability_id,p.moves.map(&:id),p.item_id]
      A.need(b.wildBattle? && native==want.values_at(0,1,2,4,5,6),
        "altar battle has incorrect Dusk Mane or Dawn Wings")
      AlolaPrimaryV01AltarCeremonyProbe.fights+=1
      super
    end
    def pbCommandMenu(*)
      A.need(@battle.disablePokeBalls,"fused Necrozma incorrectly catchable at altar")
      super
    end
  end
  def self.walk(tag)
    $player.autosave_steps=0
    File.readlines("Data/alola-primary-v01-altar-#{tag}.csv",chomp:true).each do |row|
      d,x,y=row.split(",").map { |v| Integer(v) }
      N.step(d,[6080,x,y])
    end
  end
  def self.press(k)
    id,_,st,*_=T::ACTORS.fetch(k)
    at=[6080,*st]
    J::Y.action(id,8,at,at,8,timeout:300)
    T.outcome
  end
  def self.run(phase,nonce,saves,profile)
    AlolaPrimaryV01LillieProbe.ensure_stone_catalog
    A.need(BlueAlolaV01IkiGrandTrial.prepare_catalog! && BlueAlolaV01FirstNihilego.prepare_catalog! &&
      BlueAlolaV01SophoclesTrial.prepare_catalog! && T::F.prepare_catalog! && T::M::B::C::F.prepare_catalog!,
      "altar prior catalog unavailable")
    slot=File.expand_path(SaveData.get_full_path("File A"))
    A.need(File.dirname(slot).casecmp?(saves) && Dir.children(saves)==[File.basename(slot)],"altar save outside QA")
    old=File.binread(slot)
    doc=SaveData.read_from_file(slot)
    A.need(SaveData.valid?(doc),"altar needs the authentic Dragonium checkpoint")
    SaveData.mark_values_as_unloaded
    Game.load(doc)
    AlolaIkiSeamSaveBoundary.install!
    $game_system.encounter_disabled=true
    Input.singleton_class.prepend(J::DialogueInput)
    T.singleton_class.prepend(Dialogue)
    T::W.install!
    BattleCreationHelperMethods.singleton_class.prepend(Scene)
    self.yes=false
    self.fights=H.commands=0
    inv=T::INV.inventory
    wanted=[:NECROZMA,:SOLGALEO,:LUNALA].map { |sp| $player.owned?(sp) }
    box=File.join(profile,phase+"-fence")
    Dir.mkdir(box)
    if ["altar_ceremony_v01","altar_ceremony_v01_win"].include?(phase)
      win=phase.end_with?("_win")
      A.need(A.position==[6109,14,56] && T.state==0,"altar ready with fabricated evolution")
      party=Marshal.dump($player.party)
      H.scene(box) do
        J::Y.action(11,8,[6109,14,56],[6080,26,40],8,timeout:170)
        walk(:lillie)
        A.need(press(:lillie)==:guided && T.state==1,"Lillie did not take the opposite platform")
        walk(:flute)
        A.need(press(:flute)==:declined && T.state==1 && fights.zero?,"flute cutscene ignored refusal")
        self.yes=true
        A.need(press(:flute)==:fused && T.state==2 && fights.zero?,"edition fusion didn't remain a separate encounter")
        walk(:fused)
        pk=Pokemon.new(win ? :MEWTWO : :ROWLET,win ? 98 : 1)
        if win
          pk.moves=[Pokemon::Move.new(:SHADOWBALL)]
          H.move=:SHADOWBALL
        else
          AlolaPrimaryV01SeawardRescueProbe.prep(pk,:GROWL,weak:true)
          H.move=:GROWL
        end
        $player.party.replace([pk])
        A.need(press(:necrozma)==(win ? :ended_victory : :ended_defeat) && T.state==3,
          "Necrozma did not leave on the proper native result")
        $player.party.replace(Marshal.load(party))
        walk(:recon)
        A.need(press(:recon)==:warp_explained && press(:recon)==:already_explained && T.warp_pending?,
          "Ultra Recon did not acknowledge the fusion result")
      end
      A.need(fights==1 && A.position==[6080,30,11],"Native altar did not perform one distinct boss battle")
      mark=win ? WIN : MARK
    elsif phase=="altar_ceremony_v01_cold"
      A.need(T.warp_pending? && $game_self_switches[[6080,4,"D"]] && $game_self_switches[[6080,5,"D"]] &&
        $game_self_switches[[6080,6,"B"]] && fights.zero?,"altar fusion replayed after restart")
      H.scene(box) do
        walk(:back)
        J::Y.action(1,2,[6080,26,40],[6109,14,56],2,timeout:120)
      end
      A.need(A.position==[6109,14,56],"altar return did not reach Dragon's Den")
      mark=COLD
    else
      raise "unknown Alola altar phase"
    end
    A.need(wanted==[:NECROZMA,:SOLGALEO,:LUNALA].map { |sp| $player.owned?(sp) } &&
      T::INV.inventory==inv && File.binread(slot)==old && Dir.empty?(box),"altar caught a non-capturable species or changed the old bag")
    A.need(Game.save("File A",safe:true),"could not save altar state") if mark==MARK
    File.binwrite("Data/alola-home6027-#{phase}.txt",[nonce,mark,6080,8].join(","))
    puts mark
  end
end
