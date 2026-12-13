# frozen_string_literal: true
require_relative "alola_primary_v01_seaward_rescue_native"
require_relative "alola_primary_v01_route3_hau"

module AlolaPrimaryV01Route3HauProbe
  T=BlueAlolaV01Route3Hau
  S=AlolaPrimaryV01SeawardRescueProbe
  M=S::M
  J=S::J
  H=S::H
  N=S::N
  A=S::A
  MARK="ALOLA_PRIMARY_V01_ROUTE3_HAU_NATIVE_OK"
  COLD="ALOLA_PRIMARY_V01_ROUTE3_HAU_REOPEN_OK"
  class << self
    attr_accessor :started,:rendered
  end
  module Dialogue
    def say(line)
      AlolaPrimaryV01Route3HauProbe::J.show_for_qa { super(line) }
    end
  end
  module Trainer
    def start_core(foe,*)
      if T.active?
        p=AlolaPrimaryV01Route3HauProbe
        team=foe.party.map { |m| [m.species,m.level,m.gender,m.ability_id,m.item_id,m.moves.map(&:id)] }
        A.need(foe.trainer_type==T::TYPE && team==T.features(T.state.fetch("starter")),
          "Route 3 Hau roster does not match the USUM starter-specific roster")
        p.started+=1
      end
      super
    end
  end
  module BattleScene
    def create_battle_scene
      b=super
      if T.active?
        b.extend(H::SceneInput)
        b.extend(Count)
      end
      b
    end
  end
  module Count
    def pbStartBattle(battle)
      A.need(battle.pbParty(1).map(&:species)==T.features(T.state["starter"]).map(&:first),
        "Route 3 Hau was not presented by the real battle engine")
      AlolaPrimaryV01Route3HauProbe.rendered+=1
      super
    end
  end

  def self.walk(tag)
    File.readlines("Data/alola-primary-v01-route3-hau-#{tag}.csv",chomp:true).each do |line|
      dir,x,y=line.split(",").map { |v| Integer(v) }
      N.step(dir,[6012,x,y])
    end
  end

  def self.press(id)
    at=[6012,*T::ROW.fetch(id)[1]]
    J::Y.action(id,8,at,at,8,timeout:110)
    T.outcome
  end

  def self.run(phase,nonce,saves,profile)
    AlolaPrimaryV01LillieProbe.ensure_stone_catalog
    slot=File.expand_path(SaveData.get_full_path("File A"))
    A.need(File.dirname(slot).casecmp?(saves) && Dir.children(saves)==[File.basename(slot)],"Route 3 Hau save outside QA")
    old=File.binread(slot)
    save=SaveData.read_from_file(slot)
    A.need(SaveData.valid?(save),"invalid Route 3 Hau predecessor")
    SaveData.mark_values_as_unloaded
    Game.load(save)
    A.need(A.position==S::BEACH && T.state && !T.actor(3),"Route 3 Hau wrong post-rescue checkpoint")
    AlolaIkiSeamSaveBoundary.install!
    $player.autosave_steps=0
    $game_system.encounter_disabled=true
    Input.singleton_class.prepend(J::DialogueInput)
    T.singleton_class.prepend(Dialogue)
    TrainerBattle.singleton_class.prepend(Trainer)
    BattleCreationHelperMethods.singleton_class.prepend(BattleScene)
    self.started=self.rendered=H.commands=0
    box=File.join(profile,phase+"-fence")
    Dir.mkdir(box)
    before_party=Marshal.dump($player.party)
    case phase
    when "route3_hau_v01"
      A.need(T.state["rival"]=="waiting","Hau encounter not fresh")
      H.scene(box) do
        M.port(:into_route)
        walk("to-hau")
        A.need($game_map.events[3].character_name=="NPC_USUM_Hau" &&
          $game_map.events[4].character_name.empty?,"rival and Kukui did not reveal in order")
        weak=Pokemon.new(:ROWLET,1)
        S.prep(weak,:GROWL,weak:true)
        $player.party.replace([weak])
        A.need(press(3)==:retry && T.state["rival"]=="waiting","Hau loss advanced the stage")
        strong=Pokemon.new(:SWAMPERT,55)
        strong.moves=[Pokemon::Move.new(:ICEBEAM)]
        strong.heal
        H.move=:ICEBEAM
        $player.party.replace([strong])
        A.need(press(3)==:won && T.state["rival"]=="won","Hau win was not recorded by the engine")
        $player.party.replace(Marshal.load(before_party))
        walk("to-kukui")
        A.need(press(4)==:advised && T.state["rival"]=="advised","Kukui did not point to the Hala trial")
        walk("return")
        M.port(:into_meadow)
      end
      A.need(started==2 && rendered==2 && H.commands>=2,"Hau defeat/rematch native evidence missing")
      marker=MARK
    when "route3_hau_v01_cold"
      A.need(T.state["rival"]=="advised","Hau/Kukui state was lost")
      H.scene(box) do
        M.port(:into_route)
        walk("to-hau")
        A.need($game_map.events[3].character_name.empty?,"Hau reappeared after his battle")
        walk("to-kukui")
        A.need(press(4)==:reminder,"Kukui lost his advice dialogue")
        walk("return")
        M.port(:into_meadow)
      end
      A.need(started.zero? && rendered.zero?,"Hau replayed his battle after re-opening")
      marker=COLD
    else
      raise "unknown Route 3 Hau phase"
    end
    A.need(A.position==S::BEACH && File.binread(slot)==old && Dir.empty?(box),"Route 3 Hau changed an earlier save")
    A.need(Game.save("File A",safe:true),"could not persist Hau/Kukui") if marker==MARK
    File.binwrite("Data/alola-home6027-#{phase}.txt",[nonce,marker,6036,2].join(","))
    puts marker
  end
end
