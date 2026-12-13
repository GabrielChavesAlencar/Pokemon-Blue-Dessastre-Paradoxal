# frozen_string_literal: true
require_relative "alola_primary_v01_brooklet_trial_native"
require_relative "alola_primary_v01_route6_corridor"

module AlolaPrimaryV01Route6CorridorProbe
  T=BlueAlolaV01Route6Corridor
  Q=AlolaPrimaryV01BrookletTrialProbe
  R=AlolaPrimaryV01Route5StoryProbe
  J=Q::J
  H=Q::H
  N=Q::N
  A=Q::A
  MARK="ALOLA_PRIMARY_V01_HAPU_ROYAL_NATIVE_OK"
  COLD="ALOLA_PRIMARY_V01_HAPU_ROYAL_REOPEN_OK"
  class << self
    attr_accessor :approve,:calls
  end
  module Dialogue
    def say(line); J.show_for_qa { super(line) }; end
    def ask; AlolaPrimaryV01Route6CorridorProbe.approve; end
  end
  module Roster
    def start_core(foe,*)
      if T.active?
        p=foe.party
        A.need(p.one? && [p.first.species,p.first.level,p.first.gender,p.first.moves.map(&:id),p.first.item_id]==
          [:DROWZEE,17,0,T::MOVES,nil],"wrong Route 6 native Drowzee roster")
        AlolaPrimaryV01Route6CorridorProbe.calls+=1
      end
      super
    end
  end
  module Scene
    def create_battle_scene
      scene=super
      scene.extend(H::SceneInput) if T.active?
      scene
    end
  end

  def self.walk(tag)
    mid=tag.start_with?("royal") ? 6004 : (tag.start_with?("ranch") ? 6043 : 6015)
    $player.autosave_steps=0
    File.readlines("Data/alola-primary-v01-route6-#{tag}.csv",chomp:true).each do |row|
      dir,x,y=row.split(",").map { |v| Integer(v) }
      N.step(dir,[mid,x,y])
    end
  end
  def self.press(key)
    mid,_,id,_,point,dir,_,_=T::ACTORS.fetch(key)
    from=[mid,*point]
    J::Y.action(id,dir,from,from,dir,timeout:120)
    T.outcome
  end
  def self.port(key,blocked:false)
    m,_,id,_,point,dir,_,data=T::PORTS.fetch(key)
    from=[m,*point]
    J::Y.action(id,dir,from,blocked ? from : data[1,3],blocked ? dir : data[4],timeout:70)
  end

  def self.run(phase,nonce,saves,profile)
    AlolaPrimaryV01LillieProbe.ensure_stone_catalog
    A.need(BlueAlolaV01IkiGrandTrial.prepare_catalog!,"Ride Pager missing")
    slot=File.expand_path(SaveData.get_full_path("File A"))
    A.need(File.dirname(slot).casecmp?(saves) && Dir.children(saves)==[File.basename(slot)],"Route 6 save outside QA")
    old=File.binread(slot)
    data=SaveData.read_from_file(slot)
    A.need(SaveData.valid?(data),"invalid Brooklet trial predecessor")
    SaveData.mark_values_as_unloaded
    Game.load(data)
    A.need(T::B.trial_complete? && T.ready? && !$PokemonGlobal.surfing,"bad Lana or new corridor state")
    AlolaIkiSeamSaveBoundary.install!
    $player.autosave_steps=0
    $game_system.encounter_disabled=true
    Input.singleton_class.prepend(J::DialogueInput)
    T.singleton_class.prepend(Dialogue)
    TrainerBattle.singleton_class.prepend(Roster)
    BattleCreationHelperMethods.singleton_class.prepend(Scene)
    self.approve=false
    self.calls=H.commands=0
    bag=T::B::INV.inventory
    box=File.join(profile,phase+"-fence")
    Dir.mkdir(box)
    if phase=="route6_corridor_v01"
      A.need(A.position==[6045,27,45] && T.state==[],"expected verified Lana trial exit")
      party=Marshal.dump($player.party)
      H.scene(box) do
        walk_brooklet_return
        R.port(:out_hill)
        walk_route5_return
        R.port(:into_ranch)
        walk("ranch-south")
        A.need(press(:sudowoodo)==:cleared,"Sudowoodo gate did not open after Lana")
        port(:into_route6)
        walk("route6-gate")
        port(:into_royal,blocked:true)
        walk("route6-hapu")
        A.need(press(:hapu)==:before,"Hapu skipped the endangered Drifloon")
        walk("route6-grunt")
        A.need(press(:grunt)==:declined,"Route 6 imposed battle after declining")
        self.approve=true
        weak=Pokemon.new(:ROWLET,1)
        AlolaPrimaryV01SeawardRescueProbe.prep(weak,:GROWL,weak:true)
        $player.party.replace([weak])
        A.need(press(:grunt)==:retry && T.state==[:sudowoodo],"loss opened the Royal Avenue path")
        strong=Pokemon.new(:ABSOL,70)
        strong.moves=[Pokemon::Move.new(:CRUNCH)]
        strong.heal
        H.move=:CRUNCH
        $player.party.replace([strong])
        A.need(press(:grunt)==:won,"Drowzee native win did not progress Hapu")
        $player.party.replace(Marshal.load(party))
        N.step(4,[6015,23,19])
        A.need(press(:hapu)==:after,"Hapu did not direct player to the Dome")
        N.step(6,[6015,24,19])
        walk("route6-royal")
        port(:into_royal)
        walk("royal-dome")
        A.need(press(:dome_hint)==:sealed,"unapproved Dome interior opened")
      end
      A.need(calls==2 && T.state==[:sudowoodo,:grunt],"missing native Route 6 outcome")
      marker=MARK
    elsif phase=="route6_corridor_v01_cold"
      A.need(A.position==[6004,28,17] && T.state==[:sudowoodo,:grunt],"Royal Avenue receipt did not survive closing")
      H.scene(box) do
        walk("royal-return")
        port(:out_royal)
        port(:into_royal)
        walk("royal-dome")
      end
      A.need(calls.zero?,"Royal Avenue cold return replayed the Grunt")
      marker=COLD
    else
      raise "unknown Route 6 phase"
    end
    A.need(A.position==[6004,28,17] && T::B::INV.inventory==bag &&
      File.binread(slot)==old && Dir.empty?(box) && !File.exist?("Data/Map6056.rxdata"),
      "Route 6 touched prior saves, items, or the sealed Dome")
    A.need(Game.save("File A",safe:true),"could not save Royal Avenue arrival") if marker==MARK
    File.binwrite("Data/alola-home6027-#{phase}.txt",[nonce,marker,6004,4].join(","))
    puts marker
  end

  def self.walk_brooklet_return
    File.readlines("Data/alola-primary-v01-route6-from-lana.csv",chomp:true).each do |row|
      d,x,y=row.split(",").map { |v| Integer(v) }
      N.step(d,[6045,x,y])
    end
  end
  def self.walk_route5_return
    File.readlines("Data/alola-primary-v01-route6-route5-south.csv",chomp:true).each do |row|
      d,x,y=row.split(",").map { |v| Integer(v) }
      N.step(d,[6014,x,y])
    end
  end
end
