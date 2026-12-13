# frozen_string_literal: true
require_relative "alola_primary_v01_first_nihilego_native"
require_relative "alola_primary_v01_ulaula_arrival"
module AlolaPrimaryV01UlaulaArrivalProbe
  T=BlueAlolaV01UlaulaArrival
  P=AlolaPrimaryV01FirstNihilegoProbe
  J=P::J
  H=P::H
  N=P::N
  A=P::A
  MARK="ALOLA_PRIMARY_V01_MALIE_HAU_ULAULA_NATIVE_OK"
  COLD="ALOLA_PRIMARY_V01_MALIE_HAU_ULAULA_REOPEN_OK"
  class << self
    attr_accessor :yes,:count
  end
  module Dialogue
    def say(line); J.show_for_qa { super(line) }; end
    def ask(_line); AlolaPrimaryV01UlaulaArrivalProbe.yes; end
  end
  module Roster
    def start_core(npc,*)
      if T.active?
        source=T.source_team(BlueAlolaV01Route5Story.state["starter"])
        got=npc.party.map { |p| [p.species,p.form,p.level,p.gender,p.ability_id,p.moves.map(&:id),p.item_id] }
        A.need(got==source && npc.trainer_type==T::TYPE,"Malie Hau regional lineup is not exact")
        AlolaPrimaryV01UlaulaArrivalProbe.count+=1
      end
      super
    end
  end
  module Scene
    def create_battle_scene
      e=super
      e.extend(H::SceneInput) if T.active?
      e
    end
  end
  def self.walk(t)
    m={"city"=>6006,"garden"=>6057,"cape"=>6058}.fetch(t.split("-").first)
    $player.autosave_steps=0
    File.readlines("Data/alola-primary-v01-ulaula-#{t}.csv",chomp:true).each do |row|
      d,x,y=row.split(",").map { |v| Integer(v) }
      N.step(d,[m,x,y])
    end
  end
  def self.board(v)
    J::Y.action(3,4,[6088,31,18],v ? [6006,82,47] : [6088,31,18],v ? 8 : 4,timeout:145)
    T::P.outcome
  end
  def self.act(key)
    m,_,i,_,p,d,*_=T::NPCS.fetch(key)
    at=[m,*p]
    J::Y.action(i,d,at,at,d,timeout:175)
    T.outcome
  end
  def self.port(key)
    m,_,i,_,p,d,_,a,_=T::PORTS.fetch(key)
    J::Y.action(i,d,[m,*p],a[1,3],a[4],timeout:80)
  end
  def self.run(phase,nonce,saves,profile)
    AlolaPrimaryV01LillieProbe.ensure_stone_catalog
    A.need(BlueAlolaV01IkiGrandTrial.prepare_catalog! && T::P.prepare_catalog!,"Aether/Ula'ula item catalog unavailable")
    slot=File.expand_path(SaveData.get_full_path("File A"))
    A.need(File.dirname(slot).casecmp?(saves) && Dir.children(saves)==[File.basename(slot)],"Malie save outside QA")
    old=File.binread(slot)
    data=SaveData.read_from_file(slot)
    A.need(SaveData.valid?(data),"Malie needs authentic Aether defense")
    SaveData.mark_values_as_unloaded
    Game.load(data)
    AlolaIkiSeamSaveBoundary.install!
    $player.autosave_steps=0
    $game_system.encounter_disabled=true
    Input.singleton_class.prepend(J::DialogueInput)
    T.singleton_class.prepend(Dialogue)
    TrainerBattle.singleton_class.prepend(Roster)
    BattleCreationHelperMethods.singleton_class.prepend(Scene)
    self.count=H.commands=0
    bag=T::INV.inventory
    box=File.join(profile,phase+"-fence")
    Dir.mkdir(box)
    if phase=="ulaula_arrival_v01"
      A.need(A.position==[6088,31,18] && T.state==0,"Malie did not start from Aether's dock")
      team=Marshal.dump($player.party)
      H.scene(box) do
        self.yes=false
        A.need(board(false)==:declined && T.state==0,"declined Ula'ula boat moved the player")
        self.yes=true
        A.need(board(true)==:boarded && T.state==1,"ferry did not reach Malie")
        walk("city-hau")
        self.yes=false
        A.need(act(:hau)==:declined && count.zero?,"Malie Hau forced an unwanted battle")
        self.yes=true
        weak=Pokemon.new(:ROWLET,1)
        AlolaPrimaryV01SeawardRescueProbe.prep(weak,:GROWL,weak:true)
        $player.party.replace([weak])
        A.need(act(:hau)==:retry && T.state==1,"defeat unlocked Malie Garden")
        strong=Pokemon.new(:LUCARIO,78)
        strong.moves=[Pokemon::Move.new(:AURASPHERE)]
        strong.heal
        $player.party.replace([strong])
        H.move=:AURASPHERE
        A.need(act(:hau)==:won && T.state==2,"Hau did not record actual victory")
        $player.party.replace(Marshal.load(team))
        A.need(act(:hau)==:awarded && act(:hau)==:already_awarded,"Lycanium Z repeated or lost")
        walk("city-garden")
        port(:into_garden)
        walk("garden-kukui")
        A.need(act(:kukui)==:guided && T.route10_requested?,"Kukui did not guide player after Hau")
      end
      A.need(count==2 && T::INV.inventory==bag.merge(T::Z=>[1,bag.fetch(T::Z,0)].max),"Malie prize or native battle count wrong")
      marker=MARK
    elsif phase=="ulaula_arrival_v01_cold"
      A.need(A.position==[6057,50,28] && T.route10_requested?,"Kukui garden receipt lost")
      H.scene(box) do
        walk("garden-return")
        port(:out_garden)
        walk("city-cape")
        port(:into_cape)
        walk("cape-one")
        walk("cape-return")
        port(:out_cape)
        walk("city-return")
        port(:into_garden)
        walk("garden-kukui")
        A.need(act(:kukui)==:already_guided,"Kukui replayed first talk")
      end
      A.need(count.zero? && T::INV.inventory==bag,"Garden reentry replayed battle or prize")
      marker=COLD
    else
      raise "unknown Ula'ula arrival"
    end
    A.need(A.position==[6057,50,28] && T.route10_requested? && File.binread(slot)==old &&
      Dir.empty?(box) && !File.exist?("Data/Map6019.rxdata"),"Malie modified earlier save or opened next route")
    A.need(Game.save("File A",safe:true),"could not save Ula'ula introduction") if marker==MARK
    File.binwrite("Data/alola-home6027-#{phase}.txt",[nonce,marker,6057,6].join(","))
    puts marker
  end
end
