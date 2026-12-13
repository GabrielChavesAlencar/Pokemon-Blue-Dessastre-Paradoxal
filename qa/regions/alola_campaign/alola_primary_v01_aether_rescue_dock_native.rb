# frozen_string_literal: true
require_relative "alola_primary_v01_nanu_trial_native"
require_relative "alola_primary_v01_aether_rescue_dock"
module AlolaPrimaryV01AetherRescueDockProbe
  D=BlueAlolaV01AetherRescueDock
  T=D::T
  V=D::V
  P=AlolaPrimaryV01NanuTrialProbe
  A=P::A
  J=P::J
  H=P::H
  N=P::N
  MARK="ALOLA_PRIMARY_V01_AETHER_RESCUE_DOCK_NATIVE_OK"
  COLD="ALOLA_PRIMARY_V01_AETHER_RESCUE_DOCK_REOPEN_OK"
  class << self
    attr_accessor :yes,:rosters
  end
  module Choice
    def ask; AlolaPrimaryV01AetherRescueDockProbe.yes; end
  end
  module Team
    def start_core(tr,*)
      AlolaPrimaryV01AetherRescueDockProbe.rosters << tr.party.map { |p| [p.species,p.form,p.level,p.gender] } if D.active?
      super
    end
  end
  module Scene
    def create_battle_scene
      s=super
      s.extend(H::SceneInput) if D.active?
      s
    end
  end
  def self.walk(key)
    $player.autosave_steps=0
    File.readlines("Data/alola-primary-v01-rescue-dock-#{key}.csv",chomp:true).each do |row|
      d,x,y=row.split(",").map { |v| Integer(v) }
      N.step(d,[6088,x,y])
    end
  end
  def self.encounter(key)
    id,_,stand,*_=D::ACTORS.fetch(key)
    at=[6088,*stand]
    J::Y.action(id,8,at,at,8,timeout:255)
    D.outcome
  end
  def self.run(phase,nonce,saves,profile)
    AlolaPrimaryV01LillieProbe.ensure_stone_catalog
    A.need(BlueAlolaV01IkiGrandTrial.prepare_catalog! && BlueAlolaV01FirstNihilego.prepare_catalog! &&
      BlueAlolaV01SophoclesTrial.prepare_catalog!,"Aether rescue prior catalogs unavailable")
    slot=File.expand_path(SaveData.get_full_path("File A"))
    A.need(File.dirname(slot).casecmp?(saves) && Dir.children(saves)==[File.basename(slot)],"Aether rescue save outside QA")
    old=File.binread(slot)
    doc=SaveData.read_from_file(slot)
    A.need(SaveData.valid?(doc),"rescue needs authentic Nanu and completed first visit")
    SaveData.mark_values_as_unloaded
    Game.load(doc)
    AlolaIkiSeamSaveBoundary.install!
    A.need(T.install! && D.install!,"Aether rescue runtime hooks not bound")
    $game_system.encounter_disabled=true
    Input.singleton_class.prepend(J::DialogueInput)
    T.singleton_class.prepend(P::Dialogue)
    D.singleton_class.prepend(Choice)
    TrainerBattle.singleton_class.prepend(Team)
    BattleCreationHelperMethods.singleton_class.prepend(Scene)
    self.yes=false
    self.rosters=[]
    H.commands=0
    box=File.join(profile,phase+"-fence")
    Dir.mkdir(box)
    if phase=="aether_rescue_dock_v01"
      A.need(A.position==[6006,85,48] && D.ready_to_board? && !D.embarked?,"rescue was active on the Nanu checkpoint")
      party=Marshal.dump($player.party)
      H.scene(box) do
        J::Y.action(9,8,[6006,85,48],[6006,85,48],8,timeout:255)
        A.need(T.outcome==:declined && !D.embarked?,"declining Gladion's ferry moved the player")
        self.yes=true
        J::Y.action(9,8,[6006,85,48],[6088,31,19],8,timeout:255)
        A.need(T.outcome==:boarded && D.wins==[] && !D.cleared?,"Gladion's ferry did not initialize the rescue")
        D::ACTORS.each_key do |key|
          walk(key)
          if key==:loading
            weak=Pokemon.new(:ROWLET,1)
            AlolaPrimaryV01SeawardRescueProbe.prep(weak,:GROWL,weak:true)
            $player.party.replace([weak])
            A.need(encounter(key)==:retry && D.wins.empty?,"defeat marked a dock victory")
          end
          good=Pokemon.new(:GARDEVOIR,96)
          good.moves=[Pokemon::Move.new(:MOONBLAST)]
          good.heal
          H.move=:MOONBLAST
          $player.party.replace([good])
          A.need(encounter(key)==:won && encounter(key)==:already_won,"dock trainer did not persist after victory")
          A.need(D.cleared? == (key==:elevator),"dock elevator released without all six wins")
        end
        $player.party.replace(Marshal.load(party))
        walk("lift")
      end
      A.need(rosters==[D::TEAM.fetch(:loading),*D::TEAM.values] && A.position==[6088,16,7] &&
        D.cleared?,"Aether dock rosters or saved exit wrong")
      mark=MARK
    elsif phase=="aether_rescue_dock_v01_cold"
      A.need(A.position==[6088,16,7] && D.cleared? && rosters.empty? &&
        [2,3].all? { |i| $game_self_switches[[6088,i,"C"]] },"Aether rescue dock did not survive reload")
      H.scene(box) { J::Y.action(1,8,[6088,16,7],[6089,19,21],8,timeout:160) }
      mark=COLD
    else
      raise "unknown Aether rescue dock phase"
    end
    A.need(File.binread(slot)==old && Dir.empty?(box),"Aether rescue modified a prior save")
    A.need(Game.save("File A",safe:true),"could not save Aether rescue dock") if mark==MARK
    File.binwrite("Data/alola-home6027-#{phase}.txt",[nonce,mark,6088,9].join(","))
    puts mark
  end
end
