# frozen_string_literal: true
require_relative "alola_primary_v01_sophocles_trial_native"
require_relative "alola_primary_v01_malie_guzma"

module AlolaPrimaryV01MalieGuzmaProbe
  T=BlueAlolaV01MalieGuzma
  P=AlolaPrimaryV01SophoclesTrialProbe
  O=P::P
  B=O::P
  U=AlolaPrimaryV01UlaulaArrivalProbe
  A=P::A
  J=P::J
  H=P::H
  N=P::N
  MARK="ALOLA_PRIMARY_V01_MALIE_GUZMA_MASK_NATIVE_OK"
  COLD="ALOLA_PRIMARY_V01_MALIE_GUZMA_MASK_REOPEN_OK"
  class << self
    attr_accessor :yes,:battles
  end
  module Dialogue
    def say(line); J.show_for_qa { super(line) }; end
    def ask; AlolaPrimaryV01MalieGuzmaProbe.yes; end
  end
  module Roster
    def start_core(npc,*)
      if T.active?
        got=npc.party.map { |p| [p.species,p.form,p.level,p.gender,p.ability_id,p.moves.map(&:id),p.item_id] }
        A.need(npc.trainer_type==T::TYPE && got==T::ROSTER,"Malie Guzma did not use the exact USUM team")
        AlolaPrimaryV01MalieGuzmaProbe.battles+=1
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
  def self.walk(tag)
    $player.autosave_steps=0
    File.readlines("Data/alola-primary-v01-guzma-#{tag}.csv",chomp:true).each do |row|
      m,d,x,y=row.split(",").map { |v| Integer(v) }
      N.step(d,[m,x,y])
    end
  end

  def self.return_to_malie
    P.walk("panel")
    O.walk("room-return")
    O.port(:out_room)
    walk("hall-exit")
    O.port(:out_hall)
    O.walk("lobby-return")
    O.port(:out_obs)
    walk("summit-bus")
    B.port(:bus_top)
    walk("ten-to-malie")
    B.port(:into_city)
    walk("city-to-garden")
    U.port(:into_garden)
    walk("garden-kukui")
  end

  def self.boss
    at=[6057,52,28]
    J::Y.action(3,8,at,at,8,timeout:175)
    T.outcome
  end

  def self.run(phase,nonce,saves,profile)
    AlolaPrimaryV01LillieProbe.ensure_stone_catalog
    A.need(BlueAlolaV01IkiGrandTrial.prepare_catalog! && BlueAlolaV01FirstNihilego.prepare_catalog! && T::S.prepare_catalog!,
      "Guzma requires prior story item catalogs")
    slot=File.expand_path(SaveData.get_full_path("File A"))
    A.need(File.dirname(slot).casecmp?(saves) && Dir.children(saves)==[File.basename(slot)],"Guzma save outside QA")
    old=File.binread(slot)
    doc=SaveData.read_from_file(slot)
    A.need(SaveData.valid?(doc),"Guzma needs authentic Sophocles victory and mask")
    SaveData.mark_values_as_unloaded
    Game.load(doc)
    AlolaIkiSeamSaveBoundary.install!
    $player.autosave_steps=0
    $game_system.encounter_disabled=true
    Input.singleton_class.prepend(J::DialogueInput)
    B::T.singleton_class.prepend(B::Dialogue)
    T.singleton_class.prepend(Dialogue)
    TrainerBattle.singleton_class.prepend(Roster)
    BattleCreationHelperMethods.singleton_class.prepend(Scene)
    B.yes=true
    H.commands=0
    self.battles=0
    box=File.join(profile,phase+"-fence")
    Dir.mkdir(box)
    old_bag=T::INV.inventory
    if phase=="malie_guzma_v01"
      A.need(A.position==[6060,17,66] && T.state==0 && $bag.has?(T::MASK) && !T.route11_ready?,
        "Guzma did not follow the mask from the Observatory")
      saved_team=Marshal.dump($player.party)
      H.scene(box) do
        return_to_malie
        A.need(U.act(:kukui)==:mask_returned && !$bag.has?(T::MASK) && !T.route11_ready?,
          "mask handoff lost or opened Route 11 before Guzma")
        walk("garden-boss")
        self.yes=false
        A.need(boss==:declined && battles.zero?,"Guzma forced an unwanted fight")
        self.yes=true
        pk=Pokemon.new(:ROWLET,1)
        AlolaPrimaryV01SeawardRescueProbe.prep(pk,:GROWL,weak:true)
        $player.party.replace([pk])
        A.need(boss==:retry && T.state==1 && !T.route11_ready?,"defeat removed Guzma or opened next route")
        pk=Pokemon.new(:AMPHAROS,80)
        pk.moves=[Pokemon::Move.new(:POWERGEM)]
        pk.heal
        $player.party.replace([pk])
        H.move=:POWERGEM
        A.need(boss==:won && T.route11_ready?,"victory does not open next step")
        $player.party.replace(Marshal.load(saved_team))
        walk("garden-back")
        A.need(U.act(:kukui)==:awarded && U.act(:kukui)==:already_awarded,"Kukui starter crystal duplicated or not awarded")
      end
      want=old_bag.reject { |k,_| k==T::MASK }.merge(T.gift=>[1,old_bag.fetch(T.gift,0)].max)
      A.need(battles==2 && T::INV.inventory==want,"wrong number of battles or an unrelated item changed")
      marker=MARK
    elsif phase=="malie_guzma_v01_cold"
      A.need(A.position==[6057,50,28] && T.state==3 && T.route11_ready? && !$bag.has?(T::MASK),"Guzma win/mask not persisted")
      H.scene(box) do
        A.need(U.act(:kukui)==:already_awarded,"Kukui duplicated crystal after reopening")
      end
      A.need(battles.zero? && T::INV.inventory==old_bag,"Guzma repeat or changed save inventory")
      marker=COLD
    else
      raise "unknown Malie Guzma phase"
    end
    A.need(A.position==[6057,50,28] && T::SCENE_IDS.none? { |i| $game_self_switches[[6057,i,"B"]] } &&
      File.binread(slot)==old && Dir.empty?(box) && !File.exist?("Data/Map6020.rxdata"),
      "Guzma altered earlier proof, replayed the cast, or mounted Route 11 early")
    A.need(Game.save("File A",safe:true),"could not save Guzma victory") if marker==MARK
    File.binwrite("Data/alola-home6027-#{phase}.txt",[nonce,marker,6057,8].join(","))
    puts marker
  end
end
