# frozen_string_literal: true
require_relative "alola_primary_v01_konikoni_shop_native"
require_relative "alola_primary_v01_life_corridor"

module AlolaPrimaryV01LifeCorridorProbe
  T=BlueAlolaV01LifeCorridor
  P=AlolaPrimaryV01KonikoniShopProbe
  J=P::J
  A=P::A
  H=P::H
  N=P::N
  MARK="ALOLA_PRIMARY_V01_MEMORIAL_PLUMERIA_LIFE_NATIVE_OK"
  COLD="ALOLA_PRIMARY_V01_MEMORIAL_PLUMERIA_LIFE_REOPEN_OK"
  class << self
    attr_accessor :battles
  end
  module Dialogue
    def say(line); J.show_for_qa { super(line) }; end
    def ask(_line); true; end
  end
  module Roster
    def start_core(foe,*)
      if T.active
        got=foe.party.map { |p| [p.species,p.form,p.level] }
        A.need(got==T::TEAM.fetch(T.active).map { |p| p[0,3] },"incorrect Akala Skull roster")
        AlolaPrimaryV01LifeCorridorProbe.battles<<T.active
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
    m={"r9"=>6018,"hill"=>6051,"out"=>6052,"life"=>6053}.fetch(tag.split("-").first)
    $player.autosave_steps=0
    File.readlines("Data/alola-primary-v01-life-#{tag}.csv",chomp:true).each do |row|
      d,x,y=row.split(",").map { |v| Integer(v) }
      N.step(d,[m,x,y])
    end
  end
  def self.port(key)
    m,_,i,_,p,dir,_,a,_=T::PORTS.fetch(key)
    J::Y.action(i,dir,[m,*p],a[1,3],a[4],timeout:90)
  end
  def self.act(key)
    m,_,i,_,p,dir,*_=T::ACTORS.fetch(key)
    at=[m,*p]
    J::Y.action(i,dir,at,at,dir,timeout:155)
    T.outcome
  end
  def self.run(phase,nonce,saves,profile)
    AlolaPrimaryV01LillieProbe.ensure_stone_catalog
    A.need(BlueAlolaV01IkiGrandTrial.prepare_catalog! && BlueAlolaV01LushTotem.prepare_catalog!,
      "Memorial Hill proof lacks regional catalog")
    slot=File.expand_path(SaveData.get_full_path("File A"))
    A.need(File.dirname(slot).casecmp?(saves) && Dir.children(saves)==[File.basename(slot)],"Life route save outside QA")
    old=File.binread(slot)
    data=SaveData.read_from_file(slot)
    A.need(SaveData.valid?(data),"Life route needs authenticated jewellery save")
    SaveData.mark_values_as_unloaded
    Game.load(data)
    AlolaIkiSeamSaveBoundary.install!
    $player.autosave_steps=0
    $game_system.encounter_disabled=true
    Input.singleton_class.prepend(J::DialogueInput)
    T.singleton_class.prepend(Dialogue)
    TrainerBattle.singleton_class.prepend(Roster)
    BattleCreationHelperMethods.singleton_class.prepend(Scene)
    bag=T::P::INV.inventory
    self.battles=[]
    H.commands=0
    box=File.join(profile,phase+"-fence")
    Dir.mkdir(box)
    if phase=="life_corridor_v01"
      A.need(A.position==[6100,11,7] && T.state==0,"expected the Olivia letter save")
      party=Marshal.dump($player.party)
      H.scene(box) do
        P.walk("shop-return")
        P.port(:out_shop)
        P.walk("konikoni-return")
        P.port(:into_nine)
        walk("r9-hill")
        port(:into_hill)
        walk("hill-aether")
        A.need(act(:aether)==:asked,"Aether request did not happen")
        walk("hill-skull")
        ground=Pokemon.new(:LUCARIO,69)
        ground.moves=[Pokemon::Move.new(:AURASPHERE)]
        ground.heal
        H.move=:AURASPHERE
        $player.party.replace([ground])
        A.need(act(:grunt)==:won && T.state==2,"failed native Memorial Skull win")
        walk("hill-out")
        port(:into_outskirts)
        walk("out-plumeria")
        strong=Pokemon.new(:ALAKAZAM,69)
        strong.moves=[Pokemon::Move.new(:PSYCHIC)]
        strong.heal
        H.move=:PSYCHIC
        $player.party.replace([strong])
        A.need(act(:plumeria)==:won && T.state==3,"failed native Plumeria battle")
        $player.party.replace(Marshal.load(party))
        walk("out-gate")
        port(:into_life)
        walk("life-lillie")
        mon=$player.able_party.first
        mon.hp=1
        A.need(act(:lillie)==:healed && mon.hp==mon.totalhp,"Lillie did not heal natively")
        walk("life-olivia")
        A.need(act(:olivia)==:awaiting_trial,"Grand Trial activated before its phase")
      end
      A.need(battles==[:grunt,:plumeria],"Memorial battle itinerary was not witnessed")
      marker=MARK
    elsif phase=="life_corridor_v01_cold"
      A.need(A.position==[6053,19,27] && T.state==4,"Ruins checkpoint or victories lost")
      H.scene(box) do
        walk("life-return")
        port(:out_life)
        port(:into_life)
        walk("life-revisit")
      end
      A.need(battles.empty?,"Ruins reopened with old fights reset")
      marker=COLD
    else
      raise "unknown Memorial/Life phase"
    end
    A.need(A.position==[6053,19,27] && T.state==4 && T::P::INV.inventory==bag &&
      File.binread(slot)==old && Dir.empty?(box),"Ruins corridor changed prizes or prior save")
    A.need(Game.save("File A",safe:true),"could not save Olivia's trialhead") if marker==MARK
    File.binwrite("Data/alola-home6027-#{phase}.txt",[nonce,marker,6053,8].join(","))
    puts marker
  end
end
