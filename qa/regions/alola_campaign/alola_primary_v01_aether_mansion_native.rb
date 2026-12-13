# frozen_string_literal: true
require_relative "alola_primary_v01_aether_guzma_native"
require_relative "alola_primary_v01_aether_mansion"
module AlolaPrimaryV01AetherMansionProbe
  T=BlueAlolaV01AetherMansion
  P=AlolaPrimaryV01AetherGuzmaProbe
  A=P::A
  J=P::J
  H=P::H
  N=P::N
  MARK="ALOLA_PRIMARY_V01_AETHER_MANSION_RECON_NATIVE_OK"
  COLD="ALOLA_PRIMARY_V01_AETHER_MANSION_RECON_REOPEN_OK"
  class << self
    attr_accessor :rosters
  end
  module Dialogue
    def say(text); J.show_for_qa { super(text) }; end
  end
  module Team
    def start_core(tr,*)
      if T.active?
        opp=tr.party.map { |p| [p.species,p.form,p.level,p.gender,p.ability_id,p.moves.map(&:id),p.item_id] }
        A.need(opp==[T::FOE] && T.challenger==tr.name && tr.trainer_type==T::TYPE,
          "the named edition-specific Recon guard did not enter with Poipole 47")
        AlolaPrimaryV01AetherMansionProbe.rosters << tr.name
      end
      super
    end
  end
  module Scene
    def create_battle_scene
      s=super
      s.extend(H::SceneInput) if T.active?
      s
    end
  end
  def self.walk(k,m)
    $player.autosave_steps=0
    File.readlines("Data/alola-primary-v01-aether-mansion-#{k}.csv",chomp:true).each do |row|
      d,x,y=row.split(",").map { |v| Integer(v) }
      N.step(d,[m,x,y])
    end
  end
  def self.press
    J::Y.action(3,8,[6106,12,12],[6106,12,12],8,timeout:255)
    T.outcome
  end
  def self.run(phase,nonce,saves,profile)
    AlolaPrimaryV01LillieProbe.ensure_stone_catalog
    A.need(BlueAlolaV01IkiGrandTrial.prepare_catalog! && BlueAlolaV01FirstNihilego.prepare_catalog! &&
      BlueAlolaV01SophoclesTrial.prepare_catalog! && T::B::C::F.prepare_catalog!,"Aether Mansion prior catalogs unavailable")
    slot=File.expand_path(SaveData.get_full_path("File A"))
    A.need(File.dirname(slot).casecmp?(saves) && Dir.children(saves)==[File.basename(slot)],"Aether Mansion save outside QA")
    old=File.binread(slot)
    doc=SaveData.read_from_file(slot)
    A.need(SaveData.valid?(doc),"Aether Mansion needs authentic prior Guzma victory")
    SaveData.mark_values_as_unloaded
    Game.load(doc)
    AlolaIkiSeamSaveBoundary.install!
    $game_system.encounter_disabled=true
    Input.singleton_class.prepend(J::DialogueInput)
    T.singleton_class.prepend(Dialogue)
    TrainerBattle.singleton_class.prepend(Team)
    BattleCreationHelperMethods.singleton_class.prepend(Scene)
    self.rosters=[]
    H.commands=0
    box=File.join(profile,phase+"-fence")
    Dir.mkdir(box)
    if phase=="aether_mansion_v01"
      A.need(A.position==[6091,26,11] && T.ready? && !T.won?,"mansion imported without authentic Guzma")
      party=Marshal.dump($player.party)
      H.scene(box) do
        J::Y.action(9,8,[6091,26,11],[6106,12,17],8,timeout:160)
        walk("recon",6106)
        weak=Pokemon.new(:ROWLET,1)
        AlolaPrimaryV01SeawardRescueProbe.prep(weak,:GROWL,weak:true)
        $player.party.replace([weak])
        H.move=:GROWL
        A.need(press==:retry && !T.won?,"losing to Recon opened Lusamine's chamber")
        good=Pokemon.new(:GARDEVOIR,96)
        good.moves=[Pokemon::Move.new(:PSYCHIC)]
        $player.party.replace([good])
        H.move=:PSYCHIC
        A.need(press==:won && T.won?,"Poipole victory did not clear the mansion foyer")
        $player.party.replace(Marshal.load(party))
        walk("chamber",6106)
        J::Y.action(2,8,[6106,12,9],[6107,14,17],8,timeout:160)
      end
      A.need(rosters==[T.challenger,T.challenger] && A.position==[6107,14,17],"unexpected Recon witness or physical chamber entry")
      mark=MARK
    elsif phase=="aether_mansion_v01_cold"
      A.need(A.position==[6107,14,17] && T.won? && $game_self_switches[[6106,3,"A"]],
        "Recon victory did not survive reopening in Lusamine's chamber")
      H.scene(box) do
        J::Y.action(1,2,[6107,14,17],[6106,12,9],2,timeout:160)
        walk("lobby_back",6106)
        J::Y.action(1,2,[6106,12,17],[6091,26,11],2,timeout:160)
      end
      A.need(A.position==[6091,26,11] && rosters.empty?,"mansion return did not reach the approved garden door")
      mark=COLD
    else
      raise "unknown Aether Mansion phase"
    end
    A.need(File.binread(slot)==old && Dir.empty?(box),"Aether Mansion proof rewrote an earlier save")
    A.need(Game.save("File A",safe:true),"could not save the mansion checkpoint") if mark==MARK
    File.binwrite("Data/alola-home6027-#{phase}.txt",[nonce,mark,6107,3].join(","))
    puts mark
  end
end
