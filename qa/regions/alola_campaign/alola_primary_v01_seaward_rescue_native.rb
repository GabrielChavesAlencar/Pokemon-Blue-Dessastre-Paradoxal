# frozen_string_literal: true
require_relative "alola_primary_v01_meadow_path_native"
require_relative "alola_primary_v01_seaward_rescue"

module AlolaPrimaryV01SeawardRescueProbe
  T=BlueAlolaV01SeawardRescue
  M=AlolaPrimaryV01MeadowPathProbe
  J=M::J
  A=M::A
  H=J::H
  N=M::N
  BEACH=[6036,46,10].freeze
  SPOT=[6037,25,20].freeze
  MARK="ALOLA_PRIMARY_V01_SEAWARD_RESCUE_NATIVE_OK"
  COLD="ALOLA_PRIMARY_V01_SEAWARD_RESCUE_REOPEN_OK"
  class << self
    attr_accessor :source_count,:native_count
  end
  module Narration
    def say(line)
      AlolaPrimaryV01SeawardRescueProbe::J.show_for_qa { super(line) }
    end
  end
  module TrainerEvidence
    def start_core(foe,*)
      p=AlolaPrimaryV01SeawardRescueProbe
      if T.active?
        name,_,gender=T::CAST.fetch(T.state.fetch("edition"))
        dog=foe.party.first
        A.need([foe.name,foe.trainer_type,foe.party.length,dog.species,dog.level,dog.gender,dog.ability_id,dog.moves.map(&:id),dog.item_id]==
          [name,T::TYPE,1,:FURFROU,13,gender,:FURCOAT,T::MOVES,nil],"wrong authored USUM Seaward roster")
        p.source_count+=1
      end
      super
    end
  end
  module SceneEvidence
    def create_battle_scene
      scene=super
      if T.active?
        scene.extend(H::SceneInput)
        scene.extend(RealDog)
      end
      scene
    end
  end
  module RealDog
    def pbStartBattle(battle)
      dogs=battle.pbParty(1)
      A.need(dogs.length==1 && dogs[0].species==:FURFROU && dogs[0].ability_id==:FURCOAT,
        "engine projection changed the Seaward trainer's Furfrou")
      AlolaPrimaryV01SeawardRescueProbe.native_count+=1
      super
    end
  end
  def self.walk(tag)
    $player.autosave_steps=0
    File.readlines("Data/alola-primary-v01-seaward-rescue-#{tag}.csv",chomp:true).each do |line|
      dir,id,x,y=line.split(",").map { |v| Integer(v) }
      N.step(dir,[id,x,y])
    end
  end
  def self.enter
    M.walk("skip-lillie")
    M.port(:into_cave)
    walk("enter")
  end
  def self.leave
    walk("leave")
    M.port(:out_cave)
    M.walk("back-meadow")
  end
  def self.talk(which)
    id,_,_,face,_,_=T::ROWS.fetch(which)
    J::Y.action(id,face,SPOT,SPOT,face,timeout:100)
    T.outcome
  end
  def self.prep(mon,move,weak:false)
    mon.level=weak ? 1 : 20
    mon.calc_stats
    mon.moves=[Pokemon::Move.new(move)]
    mon.heal
    mon.hp=1 if weak
    H.move=move
  end
  def self.run(phase,nonce,saves,profile)
    AlolaPrimaryV01LillieProbe.ensure_stone_catalog
    slot=File.expand_path(SaveData.get_full_path("File A"))
    A.need(File.dirname(slot).casecmp?(saves) && Dir.children(saves)==[File.basename(slot)],"Seaward save outside QA")
    original=File.binread(slot)
    save=SaveData.read_from_file(slot)
    A.need(SaveData.valid?(save),"invalid Meadow predecessor")
    SaveData.mark_values_as_unloaded
    Game.load(save)
    AlolaIkiSeamSaveBoundary.install!
    $player.autosave_steps=0
    $game_system.encounter_disabled=true
    A.need(A.position==BEACH && T.state && !T.actor?(:fight),"wrong or unauthenticated Seaward start")
    Input.singleton_class.prepend(J::DialogueInput)
    T.singleton_class.prepend(Narration)
    TrainerBattle.singleton_class.prepend(TrainerEvidence)
    BattleCreationHelperMethods.singleton_class.prepend(SceneEvidence)
    self.source_count=self.native_count=H.commands=0
    box=File.join(profile,phase+"-fence")
    Dir.mkdir(box)
    cash=$player.money
    case phase
    when "seaward_rescue_v01"
      A.need(T.state["seaward"]=="search","Seaward story was completed before this probe")
      party=Marshal.dump($player.party)
      H.scene(box) do
        enter
        A.need(talk(:nebby)==:unavailable && T.state["seaward"]=="search","Nebby rescued before the battle")
        mon=$player.party.first
        $player.party.replace([mon])
        prep(mon,:GROWL,weak:true)
        A.need(talk(:fight)==:retry && T.state["seaward"]=="search" && $player.money<=cash,
          "defeat registered a Seaward win")
        A.need(talk(:nebby)==:unavailable,"defeat released Nebby")
        prep(mon,:AURASPHERE)
        A.need(talk(:fight)==:won && T.state["seaward"]=="won","authored Seaward battle did not clear")
        $player.party.replace(Marshal.load(party))
        $player.party.first.hp=1
        A.need(talk(:nebby)==:rescued && T.state["seaward"]=="rescued" &&
          $player.party.first.hp==$player.party.first.totalhp,"Lillie did not give the story heal")
        leave
      end
      A.need(source_count==2 && native_count==2 && H.commands>=2,
        "Seaward must include native defeat and rematch")
      marker=MARK
    when "seaward_rescue_v01_cold"
      A.need(T.state["seaward"]=="rescued","Seaward rescue missing on reopen")
      H.scene(box) do
        enter
        A.need([3,4,5].all? { |id| $game_self_switches[[6037,id,"A"]]==true &&
          $game_map.events[id].character_name.empty? },"NPCs returned after re-opening the rescue save")
        leave
      end
      A.need(source_count.zero? && native_count.zero? && $player.money==cash,
        "cold Seaward replay triggered battle or prize")
      marker=COLD
    else
      raise "unknown Seaward phase"
    end
    A.need(A.position==BEACH && File.binread(slot)==original && Dir.empty?(box) &&
      !File.exist?("Data/Map6038.rxdata"),"Seaward wrote prior save or opened Kala'e")
    A.need(Game.save("File A",safe:true),"could not save the Seaward rescue") if marker==MARK
    File.binwrite("Data/alola-home6027-#{phase}.txt",[nonce,marker,6036,3].join(","))
    puts marker
  end
end
