# frozen_string_literal: true
require_relative "alola_primary_v01_route4_corridor_native"
require_relative "alola_primary_v01_paniola"

module AlolaPrimaryV01PaniolaProbe
  T=BlueAlolaV01Paniola
  R=AlolaPrimaryV01Route4CorridorProbe
  J=R::J
  N=R::N
  A=R::A
  H=J::H
  MARK="ALOLA_PRIMARY_V01_PANIOLA_HAU_RANCH_NATIVE_OK"
  COLD="ALOLA_PRIMARY_V01_PANIOLA_HAU_RANCH_REOPEN_OK"
  class << self
    attr_accessor :yes,:source_fights,:real_fights
  end
  module Dialogue
    def say(line)
      AlolaPrimaryV01PaniolaProbe::J.show_for_qa { super(line) }
    end
    def ask; AlolaPrimaryV01PaniolaProbe.yes; end
  end
  module Setup
    def start_core(foe,*)
      if T.active?
        party=foe.party.map { |m| [m.species,m.level,m.gender,m.ability_id,m.item_id,m.moves.map(&:id)] }
        A.need(party==T.source_team(T.state["starter"]) && foe.trainer_type==T::TYPE && foe.items.include?(:ZRING),
          "Paniola rival roster or Z-Power Ring differs from USUM")
        AlolaPrimaryV01PaniolaProbe.source_fights+=1
      end
      super
    end
  end
  module Visits
    def create_battle_scene
      b=super
      if T.active?
        b.extend(H::SceneInput)
        b.extend(Counts)
      end
      b
    end
  end
  module Counts
    def pbStartBattle(b)
      A.need(b.pbParty(1).map(&:species)==T.source_team(T.state["starter"]).map(&:first),
        "Paniola rival roster was not rendered by the battle engine")
      AlolaPrimaryV01PaniolaProbe.real_fights+=1
      super
    end
  end
  def self.walk(tag)
    $player.autosave_steps=0
    mid=%w[to-hau to-ranch].include?(tag) ? 6003 : 6043
    File.readlines("Data/alola-primary-v01-paniola-#{tag}.csv",chomp:true).each do |line|
      dir,x,y=line.split(",").map { |v| Integer(v) }
      N.step(dir,[mid,x,y])
    end
  end
  def self.port(tag,blocked:false)
    m,_,i,_,at,d,_,args=T::PORTS.fetch(tag)
    world=[m,*at]
    J::Y.action(i,d,world,blocked ? world : args[1,3],blocked ? d : args[4],timeout:80)
  end
  def self.talk(tag)
    m,_,i,_,at,d,_,_=T::ACTORS.fetch(tag)
    world=[m,*at]
    J::Y.action(i,d,world,world,d,timeout:115)
    T.outcome
  end
  def self.run(phase,nonce,saves,profile)
    AlolaPrimaryV01LillieProbe.ensure_stone_catalog
    A.need(T::K.prepare_catalog!,"Ride Pager missing")
    slot=File.expand_path(SaveData.get_full_path("File A"))
    A.need(File.dirname(slot).casecmp?(saves) && Dir.children(saves)==[File.basename(slot)],"Paniola save outside QA")
    old=File.binread(slot)
    data=SaveData.read_from_file(slot)
    A.need(SaveData.valid?(data),"invalid Route 4 predecessor")
    SaveData.mark_values_as_unloaded
    Game.load(data)
    AlolaIkiSeamSaveBoundary.install!
    $player.autosave_steps=0
    $game_system.encounter_disabled=true
    A.need(T.state && T.ready?,"Paniola not properly loaded")
    Input.singleton_class.prepend(J::DialogueInput)
    T.singleton_class.prepend(Dialogue)
    TrainerBattle.singleton_class.prepend(Setup)
    BattleCreationHelperMethods.singleton_class.prepend(Visits)
    self.yes=false
    self.source_fights=self.real_fights=H.commands=0
    box=File.join(profile,phase+"-fence")
    Dir.mkdir(box)
    case phase
    when "paniola_story_v01"
      A.need(A.position==R::NORTH && T.state["paniola_hau"]=="new","Paniola did not start after its native gate")
      party=Marshal.dump($player.party)
      bag=T::INV.inventory
      H.scene(box) do
        port(:into_ranch,blocked:true)
        walk("to-hau")
        weak=Pokemon.new(:ROWLET,1)
        weak.moves=[Pokemon::Move.new(:GROWL)]
        weak.hp=1
        $player.party.replace([weak])
        H.move=:GROWL
        A.need(talk(:meet_hau)==:declined && T.state["paniola_hau"]=="healed" &&
          weak.hp==weak.totalhp,"Hau pre-battle cure not applied before refusal")
        weak.hp=1
        self.yes=true
        A.need(talk(:meet_hau)==:retry && T.state["paniola_hau"]=="healed","Hau loss progressed Paniola")
        strong=Pokemon.new(:GARDEVOIR,55)
        strong.moves=[Pokemon::Move.new(:THUNDERBOLT)]
        strong.heal
        $player.party.replace([strong])
        H.move=:THUNDERBOLT
        A.need(talk(:meet_hau)==:rewarded,"Paniola Hau did not give the native victory reward")
        $player.party.replace(Marshal.load(party))
        walk("to-ranch")
        port(:into_ranch)
        walk("to-mallow")
        A.need(talk(:mallow)==:stoutland && talk(:mallow)==:already_registered,"Stoutland registration missing or duplicated")
      end
      A.need(source_fights==2 && real_fights==2 && T::INV.inventory==
        bag.merge(DIREHIT:bag.fetch(:DIREHIT,0)+1),"Paniola gift or engine evidence differs")
      marker=MARK
    when "paniola_story_v01_cold"
      A.need(A.position==[6043,19,16] && T.state["paniola_hau"]=="rewarded" && T.state["stoutland"],
        "Paniola story/ride registration lost after reopening")
      H.scene(box) do
        A.need(talk(:mallow)==:already_registered,"Mallow reopened registration")
        walk("back-ranch")
        port(:into_town)
        port(:into_ranch)
        walk("to-mallow")
      end
      A.need(source_fights.zero? && real_fights.zero?,"Paniola rival fight replayed")
      marker=COLD
    else
      raise "unknown Paniola phase"
    end
    A.need(A.position==[6043,19,16] && File.binread(slot)==old && Dir.empty?(box) &&
      !File.exist?("Data/Map6014.rxdata"),"Paniola edited an earlier save or opened Route 5 unexpectedly")
    A.need(Game.save("File A",safe:true),"could not save Paniola/Ranch state") if marker==MARK
    File.binwrite("Data/alola-home6027-#{phase}.txt",[nonce,marker,6043,3].join(","))
    puts marker
  end
end
