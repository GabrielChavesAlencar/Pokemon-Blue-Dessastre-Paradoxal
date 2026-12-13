# frozen_string_literal: true
require_relative "alola_primary_v01_mantine_crossing_native"
require_relative "alola_primary_v01_heahea_story"

module AlolaPrimaryV01HeaheaStoryProbe
  T=BlueAlolaV01HeaheaStory
  M=AlolaPrimaryV01MantineCrossingProbe
  H=M::H
  J=M::J
  A=M::A
  N=M::N
  MARK="ALOLA_PRIMARY_V01_HEAHEA_USUM_STORY_NATIVE_OK"
  COLD="ALOLA_PRIMARY_V01_HEAHEA_USUM_STORY_REOPEN_OK"
  class << self
    attr_accessor :accept,:fights,:native_fights
  end
  module Narration
    def say(line)
      AlolaPrimaryV01HeaheaStoryProbe::J.show_for_qa { super(line) }
    end
    def ask(_); AlolaPrimaryV01HeaheaStoryProbe.accept; end
  end
  module ItemMessages
    def pbItemBall(item,*args)
      return super unless item==:SODAPOP && $game_map.map_id==6041
      AlolaPrimaryV01HeaheaStoryProbe::J.show_for_qa { super }
    end
  end
  module Setup
    def start_core(foe,*)
      if T.active?
        data=T::TEAM.fetch(T.state.fetch("edition"))
        rows=foe.party.map { |p| [p.species,p.gender,p.ability_id,p.moves.map(&:id)] }
        A.need(foe.name==data[0] && foe.trainer_type==T::TYPE && rows==data[2] &&
          foe.party.all? { |p| p.level==15 && p.item_id.nil? },"wrong edition-specific Heahea opponent")
        AlolaPrimaryV01HeaheaStoryProbe.fights+=1
      end
      super
    end
  end
  module SceneProbe
    def create_battle_scene
      s=super
      if T.active?
        s.extend(H::SceneInput)
        s.extend(Observe)
      end
      s
    end
  end
  module Observe
    def pbStartBattle(b)
      A.need(b.pbParty(1).map(&:species)==T::TEAM.fetch(T.state["edition"])[2].map(&:first),
        "engine did not render the edition-specific guest team")
      AlolaPrimaryV01HeaheaStoryProbe.native_fights+=1
      super
    end
  end
  def self.walk(tag)
    $player.autosave_steps=0
    m=%w[beach-back-start hau bottle soda south].include?(tag) ? 6041 : 6002
    File.readlines("Data/alola-primary-v01-heahea-story-#{tag}.csv",chomp:true).each do |line|
      dir,x,y=line.split(",").map { |v| Integer(v) }
      N.step(dir,[m,x,y])
    end
  end
  def self.press(tag)
    m,_,id,_,stand,dir,_,_=T::ROWS.fetch(tag)
    at=[m,*stand]
    J::Y.action(id,dir,at,at,dir,timeout:105)
    T.outcome
  end
  def self.run(phase,nonce,saves,profile)
    AlolaPrimaryV01LillieProbe.ensure_stone_catalog
    A.need(BlueAlolaV01IkiGrandTrial.prepare_catalog!,"Ride Pager missing from predecessor")
    slot=File.expand_path(SaveData.get_full_path("File A"))
    A.need(File.dirname(slot).casecmp?(saves) && Dir.children(saves)==[File.basename(slot)],"Heahea save outside QA")
    orig=File.binread(slot)
    st=SaveData.read_from_file(slot)
    A.need(SaveData.valid?(st),"invalid Mantine arrival")
    SaveData.mark_values_as_unloaded
    Game.load(st)
    A.need(T.state,"Heahea story lacks a real Mantine crossing")
    AlolaIkiSeamSaveBoundary.install!
    $player.autosave_steps=0
    $game_system.encounter_disabled=true
    Input.singleton_class.prepend(J::DialogueInput)
    T.singleton_class.prepend(Narration)
    Object.prepend(ItemMessages)
    TrainerBattle.singleton_class.prepend(Setup)
    BattleCreationHelperMethods.singleton_class.prepend(SceneProbe)
    self.fights=self.native_fights=H.commands=0
    self.accept=false
    box=File.join(profile,phase+"-fence")
    Dir.mkdir(box)
    score=$player.battle_points
    case phase
    when "heahea_story_v01"
      A.need(A.position==[6002,16,21] && T.state["heahea"]=="landing","Heahea start out of order")
      bag=T::INV.inventory
      real_party=Marshal.dump($player.party)
      H.scene(box) do
        M.port(:into_beach)
        M.port(:into_city,blocked:true)
        walk("beach-back-start")
        walk("hau")
        A.need(press(:beach_hau)==:beach,"Hau did not greet the player at Heahea")
        walk("bottle")
        A.need(press(:bottle)==:bottle,"Heahea bottle was not collected")
        walk("soda")
        J::Y.action(5,8,[6041,36,9],[6041,36,9],8,timeout:80)
        walk("south")
        M.port(:into_city)
        walk("docks")
        A.need(press(:docks)==:docks,"Kukui/Olivia/Mallow welcome missing")
        walk("appointment")
        A.need(press(:appointment)==:appointment,"Lillie did not point to her hotel")
        walk("duel")
        A.need(press(:kalos_guest)==:declined,"Heahea entry duel could not be declined")
        self.accept=true
        weak=Pokemon.new(:ROWLET,1)
        AlolaPrimaryV01SeawardRescueProbe.prep(weak,:GROWL,weak:true)
        $player.party.replace([weak])
        A.need(press(:kalos_guest)==:retry && T.state["heahea"]=="appointment","Heahea loss opened the next phase")
        strong=Pokemon.new(:UMBREON,55)
        strong.moves=[Pokemon::Move.new(:DARKPULSE)]
        strong.heal
        H.move=:DARKPULSE
        $player.party.replace([strong])
        A.need(press(:kalos_guest)==:rewarded && press(:kalos_guest)==:already_won,
          "Heahea guest win or single Full Restore missing")
        $player.party.replace(Marshal.load(real_party))
        walk("guide")
        A.need(press(:guide)==:route4,"Lillie did not point to Paniola")
      end
      wanted=bag.merge({HEARTSCALE:1,SODAPOP:1,FULLRESTORE:1}) { |_,a,b| a+b }
      A.need(T::INV.inventory==wanted && fights==2 && native_fights==2,"Heahea encounters or item deliveries differ")
      marker=MARK
    when "heahea_story_v01_cold"
      A.need(A.position==[6002,25,16] && T.state["heahea"]=="route4" &&
        $PokemonGlobal.instance_variable_get(T::BOTTLE),"Heahea story or bottle handoff lost on reopen")
      H.scene(box) { A.need(press(:guide)==:unavailable,"Heahea directions replayed progression") }
      A.need(fights.zero? && native_fights.zero?,"Heahea replayed a fight after reopening")
      marker=COLD
    else
      raise "unknown Heahea story phase"
    end
    A.need(File.binread(slot)==orig && Dir.empty?(box) && $player.battle_points==score &&
      !File.exist?("Data/Map6013.rxdata"),"Heahea changed an older save, Surf points or opened a new route")
    A.need(Game.save("File A",safe:true),"could not save Heahea narrative state") if marker==MARK
    File.binwrite("Data/alola-home6027-#{phase}.txt",[nonce,marker,6002,6].join(","))
    puts marker
  end
end
