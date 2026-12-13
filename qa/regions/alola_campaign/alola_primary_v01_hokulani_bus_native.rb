# frozen_string_literal: true
require_relative "alola_primary_v01_malie_library_native"
require_relative "alola_primary_v01_hokulani_bus"

module AlolaPrimaryV01HokulaniBusProbe
  T=BlueAlolaV01HokulaniBus
  P=AlolaPrimaryV01MalieLibraryProbe
  A=P::A
  J=P::J
  H=P::H
  N=P::N
  MARK="ALOLA_PRIMARY_V01_HOKULANI_BUS_MOLAYNE_NATIVE_OK"
  COLD="ALOLA_PRIMARY_V01_HOKULANI_BUS_MOLAYNE_REOPEN_OK"
  class << self
    attr_accessor :yes,:witness
  end
  module Dialogue
    def say(text); J.show_for_qa { super(text) }; end
    def ask(_prompt); AlolaPrimaryV01HokulaniBusProbe.yes; end
  end
  module Roster
    def start_core(npc,*)
      if T.active
        n,t,row=T::TRAINERS.fetch(T.active)
        A.need(npc.trainer_type==t && npc.party.one? && [npc.party.first.species,npc.party.first.level]==[row[0],row[2]],
          "Route 10 roster differs")
        AlolaPrimaryV01HokulaniBusProbe.witness<<T.active
      end
      super
    end
  end
  module Scene
    def create_battle_scene
      e=super
      e.extend(H::SceneInput) if T.active
      e
    end
  end
  def self.walk(tag)
    m={"malie"=>6006,"ten"=>6019,"summit"=>6059}.fetch(tag.split("-").first)
    $player.autosave_steps=0
    File.readlines("Data/alola-primary-v01-hokulani-#{tag}.csv",chomp:true).each do |row|
      d,x,y=row.split(",").map { |v| Integer(v) }
      N.step(d,[m,x,y])
    end
  end
  def self.port(key,blocked:false)
    m,_,i,_,p,d,_,a,_=T::PORTS.fetch(key)
    at=[m,*p]
    J::Y.action(i,d,at,blocked ? at : a[1,3],blocked ? d : a[4],timeout:95)
  end
  def self.act(key)
    m,_,i,_,p,d,*_=T::ACTORS.fetch(key)
    at=[m,*p]
    J::Y.action(i,d,at,at,d,timeout:155)
    T.outcome
  end

  def self.run(phase,nonce,saves,profile)
    AlolaPrimaryV01LillieProbe.ensure_stone_catalog
    A.need(BlueAlolaV01IkiGrandTrial.prepare_catalog! && BlueAlolaV01FirstNihilego.prepare_catalog!,
      "Hokulani needs story items from earlier phases")
    slot=File.expand_path(SaveData.get_full_path("File A"))
    A.need(File.dirname(slot).casecmp?(saves) && Dir.children(saves)==[File.basename(slot)],"Hokulani bus outside QA profile")
    old=File.binread(slot)
    data=SaveData.read_from_file(slot)
    A.need(SaveData.valid?(data),"Hokulani needs the authentic Malie Library receipt")
    SaveData.mark_values_as_unloaded
    Game.load(data)
    AlolaIkiSeamSaveBoundary.install!
    $player.autosave_steps=0
    $game_system.encounter_disabled=true
    Input.singleton_class.prepend(J::DialogueInput)
    T.singleton_class.prepend(Dialogue)
    TrainerBattle.singleton_class.prepend(Roster)
    BattleCreationHelperMethods.singleton_class.prepend(Scene)
    self.yes=true
    self.witness=[]
    H.commands=0
    stash=T::INV.inventory
    box=File.join(profile,phase+"-fence")
    Dir.mkdir(box)
    if phase=="hokulani_bus_v01"
      A.need(A.position==[6102,14,31] && T.state==0,"Hokulani not starting at Malie reading room")
      party=Marshal.dump($player.party)
      H.scene(box) do
        P.walk("upper-return")
        P.port(:out_study)
        P.walk("lower-return")
        P.port(:out_library)
        walk("malie-west")
        port(:into_ten)
        walk("ten-hound")
        strong=Pokemon.new(:LUCARIO,78)
        strong.moves=[Pokemon::Move.new(:AURASPHERE)]
        strong.heal
        H.move=:AURASPHERE
        $player.party.replace([strong])
        A.need(act(:hound)==:won && T.state==1,"Houndour did not unlock second grunt")
        walk("ten-golbat")
        strong2=Pokemon.new(:ALAKAZAM,76)
        strong2.moves=[Pokemon::Move.new(:PSYCHIC)]
        strong2.heal
        H.move=:PSYCHIC
        $player.party.replace([strong2])
        A.need(act(:golbat)==:won && T.state==2,"Golbat did not clear the bus stop")
        $player.party.replace(Marshal.load(party))
        walk("ten-kukui")
        A.need(act(:kukui_bus)==:ready && T.state==3,"Kukui did not prepare the stop")
        walk("ten-bus")
        self.yes=false
        port(:bus_up,blocked:true)
        self.yes=true
        port(:bus_up)
        walk("summit-kukui")
        A.need(act(:kukui_top)==:guided,"summit Kukui story missing")
        walk("summit-molayne")
        A.need(act(:molayne)==:awarded && act(:molayne)==:already_awarded && T.observatory_ready?,
          "Molayne did not give Steelium once")
      end
      A.need(witness==[:hound,:golbat] && T::INV.inventory==stash.merge(T::STEEL=>[1,stash.fetch(T::STEEL,0)].max),
        "wrong two-battle itinerary or Steelium")
      marker=MARK
    elsif phase=="hokulani_bus_v01_cold"
      A.need(A.position==[6059,20,12] && T.observatory_ready?,"Hokulani summit or Molayne gift lost")
      H.scene(box) do
        walk("summit-return")
        port(:bus_top)
        port(:bus_up)
        walk("summit-kukui")
        walk("summit-molayne")
        A.need(act(:molayne)==:already_awarded,"Molayne replayed after reload")
      end
      A.need(witness.empty? && T::INV.inventory==stash,"cold bus replayed previous prizes/battles")
      marker=COLD
    else
      raise "unknown Hokulani bus phase"
    end
    A.need(A.position==[6059,20,12] && T.observatory_ready? && File.binread(slot)==old &&
      Dir.empty?(box) && !File.exist?("Data/Map6060.rxdata"),"Hokulani touched prior profile or opened Observatory early")
    A.need(Game.save("File A",safe:true),"could not save Hokulani arrival") if marker==MARK
    File.binwrite("Data/alola-home6027-#{phase}.txt",[nonce,marker,6059,7].join(","))
    puts marker
  end
end
