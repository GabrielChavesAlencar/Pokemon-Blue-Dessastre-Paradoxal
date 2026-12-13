# frozen_string_literal: true
require_relative "alola_primary_v01_shady_guzma_native"
require_relative "alola_primary_v01_aether_gladion"
module AlolaPrimaryV01AetherGladionProbe
  T=BlueAlolaV01AetherHouseGladion
  P=AlolaPrimaryV01ShadyGuzmaProbe
  POG=AlolaPrimaryV01PoTownGateProbe
  ROAD=AlolaPrimaryV01PoTownCorridorProbe
  SEA=AlolaPrimaryV01SharpedoProbe
  APPROACH=AlolaPrimaryV01AetherApproachProbe
  HOUSE=AlolaPrimaryV01AetherHouseProbe
  A=P::A
  J=P::J
  H=P::H
  N=P::N
  MARK="ALOLA_PRIMARY_V01_AETHER_GLADION_NANU_REQUEST_NATIVE_OK"
  COLD="ALOLA_PRIMARY_V01_AETHER_GLADION_NANU_REQUEST_REOPEN_OK"
  class << self
    attr_accessor :yes,:fights,:lines
  end
  module Dialogue
    def say(line); AlolaPrimaryV01AetherGladionProbe.lines<<line; end
    def ask(_); AlolaPrimaryV01AetherGladionProbe.yes; end
  end
  module Team
    def start_core(tr,*)
      if T.active?
        got=tr.party.map { |p| [p.species,p.form,p.level,p.gender,p.ability_id,p.moves.map(&:id),p.item_id] }
        A.need(tr.trainer_type==T::TYPE && got==T.team,"Aether Gladion did not use his USUM team")
        AlolaPrimaryV01AetherGladionProbe.fights+=1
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
    File.readlines("Data/alola-primary-v01-aether-gladion-#{tag}.csv",chomp:true).each do |row|
      m,d,x,y=row.split(",").map { |v| Integer(v) }
      N.step(d,[m,x,y])
    end
  end
  def self.act(key)
    m,_,i,_,at,d,*_=T::ACTORS.fetch(key)
    J::Y.action(i,d,[m,*at],[m,*at],d,timeout:220)
    T.outcome
  end
  def self.return_to_house
    P.walk("po-exit")
    POG.port(:out_town)
    ROAD.walk("road-return")
    ROAD.port(:out_seventeen)
    ROAD.walk("meadow-return")
    ROAD.port(:out_meadow)
    SEA.walk("sixteen-back")
    SEA.port(:out_sixteen)
    SEA.walk("upper-back")
    SEA.mount(2,[6024,17,8])
    SEA.walk("water-back")
    N.step(2,[6024,34,27])
    BlueAlolaV01SharpedoJet.sync!
    walk("shore-to-house")
    APPROACH.port(:into_yard)
    APPROACH.walk("yard-door")
    HOUSE.port(:into_house)
    walk("reunion")
  end
  def self.run(phase,nonce,saves,profile)
    AlolaPrimaryV01LillieProbe.ensure_stone_catalog
    A.need(BlueAlolaV01IkiGrandTrial.prepare_catalog! && BlueAlolaV01FirstNihilego.prepare_catalog! &&
      BlueAlolaV01SophoclesTrial.prepare_catalog!,"Aether reunion inherited catalog unavailable")
    slot=File.expand_path(SaveData.get_full_path("File A"))
    A.need(File.dirname(slot).casecmp?(saves) && Dir.children(saves)==[File.basename(slot)],"Gladion save outside QA")
    old=File.binread(slot)
    doc=SaveData.read_from_file(slot)
    A.need(SaveData.valid?(doc),"Aether reunion requires authentic Yungoos rescue")
    SaveData.mark_values_as_unloaded
    Game.load(doc)
    AlolaIkiSeamSaveBoundary.install!
    A.need(T.install! && BlueAlolaV01SharpedoJet.install!,"Aether reunion or physical return unavailable")
    $game_system.encounter_disabled=true
    Input.singleton_class.prepend(J::DialogueInput)
    T.singleton_class.prepend(Dialogue)
    TrainerBattle.singleton_class.prepend(Team)
    BattleCreationHelperMethods.singleton_class.prepend(Arena)
    self.yes=false
    self.fights=H.commands=0
    self.lines=[]
    inv=T::INV.inventory
    box=File.join(profile,phase+"-fence")
    Dir.mkdir(box)
    if phase=="aether_gladion_v01"
      A.need(A.position==[6008,28,11] && T.state==0,"reunion did not begin from Nanu's authentic handoff")
      team=Marshal.dump($player.party)
      H.scene(box) do
        return_to_house
        A.need(T.state==1 && lines.map { |s| s.split(":").first }==%w[Acerola Hau Gladion],"wrong official return order")
        A.need(act(:gladion)==:declined && fights.zero?,"Gladion fought without assent")
        self.yes=true
        weak=Pokemon.new(:ROWLET,1)
        AlolaPrimaryV01SeawardRescueProbe.prep(weak,:GROWL,weak:true)
        $player.party.replace([weak])
        A.need(act(:gladion)==:retry && !T.grand_trial_requested?,"defeat opened the Grand Trial")
        pk=Pokemon.new(:GARDEVOIR,91)
        pk.moves=[Pokemon::Move.new(:MOONBLAST)]
        pk.heal
        $player.party.replace([pk])
        H.move=:MOONBLAST
        A.need(act(:gladion)==:won && act(:gladion)==:already_won && !T.grand_trial_requested?,"Gladion did not leave Nanu's separate invitation")
        $player.party.replace(Marshal.load(team))
        walk("interior-exit")
        HOUSE.port(:out_house)
        walk("nanu")
        A.need(act(:nanu)==:invited && act(:nanu)==:already_invited && T.grand_trial_requested?,"Nanu didn't invite player to Malie")
      end
      A.need(fights==2,"Gladion proof did not run both native battles")
      marker=MARK
    elsif phase=="aether_gladion_v01_cold"
      A.need(A.position==[6067,36,19] && T.grand_trial_requested?,"Nanu invitation not persisted")
      H.scene(box) do
        A.need(act(:nanu)==:already_invited && fights.zero? && lines.empty?,"Aether reunion repeated on reopen")
      end
      marker=COLD
    else
      raise "unknown Aether Gladion phase"
    end
    A.need(A.position==[6067,36,19] && T::INV.inventory==inv && File.binread(slot)==old && Dir.empty?(box),
      "Aether reunion damaged previous save or changed rewards")
    A.need(Game.save("File A",safe:true),"could not save Gladion win and Nanu invitation") if marker==MARK
    File.binwrite("Data/alola-home6027-#{phase}.txt",[nonce,marker,6067,8].join(","))
    puts marker
  end
end
