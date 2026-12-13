# frozen_string_literal: true
require_relative "alola_primary_v01_stoutland_search_native"
require_relative "alola_primary_v01_route5_story"

module AlolaPrimaryV01Route5StoryProbe
  T=BlueAlolaV01Route5Story
  Q=AlolaPrimaryV01StoutlandSearchProbe
  J=Q::J
  A=Q::A
  N=Q::N
  H=Q::H
  MARK="ALOLA_PRIMARY_V01_GLADION_BROOKLET_NATIVE_OK"
  COLD="ALOLA_PRIMARY_V01_GLADION_BROOKLET_REOPEN_OK"
  class << self
    attr_accessor :yes,:started,:seen
  end
  module Dialogue
    def say(line)
      AlolaPrimaryV01Route5StoryProbe::J.show_for_qa { super(line) }
    end
    def ask; AlolaPrimaryV01Route5StoryProbe.yes; end
  end
  module Roster
    def start_core(foe,*)
      if T.active?
        got=foe.party.map { |m| [m.species,m.level,m.gender,m.ability_id,m.moves.map(&:id)] }
        A.need(foe.trainer_type==T::TYPE && foe.party.all? { |m| m.item_id.nil? } && got==T::TEAM,
          "Gladion USUM roster or Illusion order differs")
        AlolaPrimaryV01Route5StoryProbe.started+=1
      end
      super
    end
  end
  module SceneHook
    def create_battle_scene
      scene=super
      if T.active?
        scene.extend(H::SceneInput)
        scene.extend(Evidence)
      end
      scene
    end
  end
  module Evidence
    def pbStartBattle(battle)
      A.need(battle.pbParty(1).map(&:species)==T::TEAM.map(&:first),"Gladion did not enter the native battle")
      AlolaPrimaryV01Route5StoryProbe.seen+=1
      super
    end
  end

  def self.walk(tab)
    $player.autosave_steps=0
    id=tab.start_with?("ranch") ? 6043 : (%w[first-bridge brooklet-return].include?(tab) ? 6045 : 6014)
    File.readlines("Data/alola-primary-v01-route5-#{tab}.csv",chomp:true).each do |line|
      dir,x,y=line.split(",").map { |v| Integer(v) }
      N.step(dir,[id,x,y])
    end
  end
  def self.port(key,blocked:false)
    m,_,i,_,stand,face,_,a=T::PORTS.fetch(key)
    from=[m,*stand]
    J::Y.action(i,face,from,blocked ? from : a[1,3],blocked ? face : a[4],timeout:75)
  end
  def self.press(key)
    id,_,spot,_,_=T::ACTORS.fetch(key)
    at=[6014,*spot]
    J::Y.action(id,8,at,at,8,timeout:110)
    T.outcome
  end
  def self.run(phase,nonce,saves,profile)
    AlolaPrimaryV01LillieProbe.ensure_stone_catalog
    A.need(BlueAlolaV01IkiGrandTrial.prepare_catalog!,"Ride Pager missing")
    slot=File.expand_path(SaveData.get_full_path("File A"))
    A.need(File.dirname(slot).casecmp?(saves) && Dir.children(saves)==[File.basename(slot)],"Route 5 save outside QA")
    old=File.binread(slot)
    data=SaveData.read_from_file(slot)
    A.need(SaveData.valid?(data),"invalid Rancho predecessor")
    SaveData.mark_values_as_unloaded
    Game.load(data)
    A.need(T.ready? && T.state && !T.into_hill?,"invalid route proof start")
    AlolaIkiSeamSaveBoundary.install!
    $player.autosave_steps=0
    $game_system.encounter_disabled=true
    Input.singleton_class.prepend(J::DialogueInput)
    T.singleton_class.prepend(Dialogue)
    TrainerBattle.singleton_class.prepend(Roster)
    BattleCreationHelperMethods.singleton_class.prepend(SceneHook)
    self.yes=false
    self.started=self.seen=H.commands=0
    box=File.join(profile,phase+"-fence")
    Dir.mkdir(box)
    bag=T::INV.inventory
    if phase=="route5_story_v01"
      A.need(A.position==[6043,7,14],"Gladion proof did not start at Rancho")
      saved_party=Marshal.dump($player.party)
      H.scene(box) do
        walk("ranch-north")
        port(:into_route5)
        walk("before-duel")
        port(:into_hill,blocked:true)
        walk("find-gladion")
        A.need(press(:meet_gladion)==:declined,"could not decline Gladion")
        self.yes=true
        weak=Pokemon.new(:ROWLET,1)
        AlolaPrimaryV01SeawardRescueProbe.prep(weak,:GROWL,weak:true)
        $player.party.replace([weak])
        A.need(press(:meet_gladion)==:retry && T.state["gladion"]=="new","Gladion loss released Brooklet")
        strong=Pokemon.new(:LUCARIO,60)
        strong.moves=[Pokemon::Move.new(:AURASPHERE)]
        strong.heal
        H.move=:AURASPHERE
        $player.party.replace([strong])
        A.need(press(:meet_gladion)==:won,"Gladion did not register native victory")
        $player.party.replace(Marshal.load(saved_party))
        walk("to-hau")
        A.need(press(:meet_hau)==:gift && press(:meet_hau)==:already_given,"Hau's three Revives duplicated")
        walk("to-hill")
        port(:into_hill)
        walk("first-bridge")
      end
      A.need(T::INV.inventory==bag.merge(REVIVE:bag.fetch(:REVIVE,0)+3) && started==2 && seen==2,
        "wrong Gladion or Hau evidence")
      marker=MARK
    elsif phase=="route5_story_v01_cold"
      A.need(A.position==[6045,55,8] && T.state["gladion"]=="won" && T.state["hau_revives"],
        "Gladion/Hau receipts lost after reopening")
      H.scene(box) do
        walk("brooklet-return")
        port(:out_hill)
        port(:into_hill)
        walk("first-bridge")
      end
      A.need(T::INV.inventory==bag && started.zero? && seen.zero?,"Gladion/Hau replayed after reopening")
      marker=COLD
    else
      raise "unknown Route 5 phase"
    end
    A.need(A.position==[6045,55,8] && File.binread(slot)==old && Dir.empty?(box) &&
      !File.exist?("Data/Map6048.rxdata"),"Route 5 changed a save or opened Lush Jungle")
    A.need(Game.save("File A",safe:true),"could not save Brooklet approach") if marker==MARK
    File.binwrite("Data/alola-home6027-#{phase}.txt",[nonce,marker,6045,5].join(","))
    puts marker
  end
end
