# frozen_string_literal: true
require_relative "alola_primary_v01_shady_clues_native"
require_relative "alola_primary_v01_shady_roof"
module AlolaPrimaryV01ShadyRoofProbe
  T=BlueAlolaV01ShadyRoof
  P=AlolaPrimaryV01ShadyCluesProbe
  A=P::A
  J=P::J
  H=P::H
  N=P::N
  MARK="ALOLA_PRIMARY_V01_SHADY_ROOF_GUZMA_ROOM_NATIVE_OK"
  COLD="ALOLA_PRIMARY_V01_SHADY_ROOF_GUZMA_ROOM_REOPEN_OK"
  class << self
    attr_accessor :yes,:battles
  end
  module Dialogue
    def say(line); J.show_for_qa { super(line) }; end
    def ask(_); AlolaPrimaryV01ShadyRoofProbe.yes; end
  end
  module Team
    def start_core(tr,*)
      if T.active?
        A.need(tr.trainer_type==T::TYPE && tr.party.map { |p| [p.species,p.level,p.gender] }==
          T::TEAM.map { |sp| [sp,38,1] },"roof Grunt did not use the correct USUM team")
        AlolaPrimaryV01ShadyRoofProbe.battles+=1
      end
      super
    end
  end
  module Arena
    def create_battle_scene
      s=super
      s.extend(H::SceneInput) if T.active?
      s
    end
  end
  def self.walk(tag)
    $player.autosave_steps=0
    File.readlines("Data/alola-primary-v01-shady-roof-#{tag}.csv",chomp:true).each do |row|
      m,d,x,y=row.split(",").map { |v| Integer(v) }
      N.step(d,[m,x,y])
    end
  end
  def self.port(k)
    m,_,i,_,at,d,_,dst=T::PORTS.fetch(k)
    J::Y.action(i,d,[m,*at],dst[1,3],dst[4],timeout:100)
  end
  def self.guard
    m,_,i,_,at,d,*_=T::ACTORS[:roof_guard]
    J::Y.action(i,d,[m,*at],[m,*at],d,timeout:200)
    T.outcome
  end
  def self.run(phase,nonce,saves,profile)
    AlolaPrimaryV01LillieProbe.ensure_stone_catalog
    A.need(BlueAlolaV01IkiGrandTrial.prepare_catalog! && BlueAlolaV01FirstNihilego.prepare_catalog! &&
      BlueAlolaV01SophoclesTrial.prepare_catalog!,"Shady roof earlier item catalogs missing")
    slot=File.expand_path(SaveData.get_full_path("File A"))
    A.need(File.dirname(slot).casecmp?(saves) && Dir.children(saves)==[File.basename(slot)],"roof save outside QA")
    old=File.binread(slot)
    doc=SaveData.read_from_file(slot)
    A.need(SaveData.valid?(doc),"roof needs authentic USUM passwords")
    SaveData.mark_values_as_unloaded
    Game.load(doc)
    AlolaIkiSeamSaveBoundary.install!
    $game_system.encounter_disabled=true
    Input.singleton_class.prepend(J::DialogueInput)
    T.singleton_class.prepend(Dialogue)
    TrainerBattle.singleton_class.prepend(Team)
    BattleCreationHelperMethods.singleton_class.prepend(Arena)
    self.yes=false
    self.battles=H.commands=0
    inv=T::INV.inventory
    box=File.join(profile,phase+"-fence")
    Dir.mkdir(box)
    if phase=="shady_roof_v01"
      A.need(A.position==[6070,28,41] && T.ready? && !T.lair_ready?,"roof access preceded the real quiz")
      team=Marshal.dump($player.party)
      H.scene(box) do
        walk("upper-end")
        port(:into_roof)
        walk("guard")
        A.need(guard==:declined && battles.zero?,"roof optional battle was forced")
        pk=Pokemon.new(:TYPHLOSION,89)
        pk.moves=[Pokemon::Move.new(:FLAMETHROWER)]
        pk.heal
        $player.party.replace([pk])
        self.yes=true
        H.move=:FLAMETHROWER
        A.need(guard==:won && guard==:already_won,"roof Grunt was not persisted")
        $player.party.replace(Marshal.load(team))
        walk("rope")
        at=[6105,37,14]
        J.show_for_qa { J::Y.action(4,6,at,at,6,timeout:115) }
        A.need($game_self_switches[[6105,4,"A"]],"Escape Rope pickup not persisted")
        walk("window")
        port(:into_lair)
        walk("lair")
      end
      A.need(A.position==[6070,16,57] && T.lair_ready? && battles==1 &&
        T::INV.inventory==inv.merge(:ESCAPEROPE=>inv.fetch(:ESCAPEROPE,0)+1),"roof did not reach the real Guzma room")
      marker=MARK
    elsif phase=="shady_roof_v01_cold"
      A.need(A.position==[6070,16,57] && T.lair_ready? && T.state[:guard],"roof receipt did not restore")
      H.scene(box) do
        # Walk the reciprocal literal path, not a coordinate warp.
        leg=File.readlines("Data/alola-primary-v01-shady-roof-lair.csv",chomp:true).map { |x| x.split(",").map(&:to_i) }
        points=[[6070,16,65],*leg.map { |m,d,x,y| [m,x,y] }]
        inverse={2=>8,4=>6,6=>4,8=>2}
        leg.each_with_index.to_a.reverse_each { |(_,d,_,_),i| N.step(inverse.fetch(d),points[i]) }
        port(:out_lair)
        walk("roof-return")
        port(:out_roof)
        port(:into_roof)
      end
      A.need(A.position==[6105,10,12] && T.lair_ready? && battles.zero? && T::INV.inventory==inv,"roof reopen replayed a reward/guard")
      marker=COLD
    else
      raise "unknown Shady roof phase"
    end
    A.need(File.binread(slot)==old && Dir.empty?(box),"roof modified the predecessor save")
    A.need(Game.save("File A",safe:true),"could not save real Guzma entrance") if marker==MARK
    File.binwrite("Data/alola-home6027-#{phase}.txt",[nonce,marker,6105,4].join(","))
    puts marker
  end
end
