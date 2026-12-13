# frozen_string_literal: true
require_relative "alola_primary_v01_wela_summit_native"
require_relative "alola_primary_v01_wela_trial"

module AlolaPrimaryV01WelaTrialProbe
  T=BlueAlolaV01WelaTrial
  P=AlolaPrimaryV01WelaSummitProbe
  J=P::J
  A=P::A
  H=P::H
  MARK="ALOLA_PRIMARY_V01_KIAWE_MAROWAK_NATIVE_OK"
  COLD="ALOLA_PRIMARY_V01_KIAWE_MAROWAK_REOPEN_OK"
  class << self
    attr_accessor :yes,:answers,:fights,:assist
  end

  module Controls
    def ready_prompt; AlolaPrimaryV01WelaTrialProbe.yes; end
    def choose(n)
      q=AlolaPrimaryV01WelaTrialProbe
      q.answers.empty? ? T::QUIZZES.fetch(n)[2] : q.answers.shift
    end
  end
  module Scene
    def create_battle_scene
      e=super
      if T.active?
        e.extend(H::SceneInput)
        e.extend(Metrics)
      end
      e
    end
  end
  module Metrics
    def pbStartBattle(b)
      q=AlolaPrimaryV01WelaTrialProbe
      mon=b.pbParty(1).first
      q.fights<<[mon.species,mon.form,mon.level]
      if T.round==2
        A.need(b.totemBattle==[:SPEED,2] && b.sosBattle && mon.item_id==:THICKCLUB,
          "Kiawe Totem speed, SOS, or item missing")
      end
      super
    end
    def pbSOSJoin(index)
      ally=@battle.battlers[index]
      A.need(ally.species==:SALAZZLE && @battle.battlers[1].stages[:SPEED]==2,
        "native Salazzle or Marowak aura was not witnessed")
      AlolaPrimaryV01WelaTrialProbe.assist+=1
      super
    end
  end
  module HikerRoster
    def start_core(foe,*)
      if T.active? && T.round==1
        A.need(foe.trainer_type==T::HIKER && foe.name=="David" && foe.party.one? && foe.party.first.level==19,
          "incorrect USUM Hiker David record")
      end
      super
    end
  end

  def self.run(phase,nonce,saves,profile)
    AlolaPrimaryV01LillieProbe.ensure_stone_catalog
    A.need(BlueAlolaV01IkiGrandTrial.prepare_catalog!,"Ride Pager missing")
    slot=File.expand_path(SaveData.get_full_path("File A"))
    A.need(File.dirname(slot).casecmp?(saves) && Dir.children(saves)==[File.basename(slot)],"Kiawe proof outside QA")
    old=File.binread(slot)
    data=SaveData.read_from_file(slot)
    A.need(SaveData.valid?(data),"Kiawe proof needs the authenticated summit")
    SaveData.mark_values_as_unloaded
    Game.load(data)
    AlolaIkiSeamSaveBoundary.install!
    $player.autosave_steps=0
    $game_system.encounter_disabled=true
    Input.singleton_class.prepend(J::DialogueInput)
    P::T.singleton_class.prepend(P::Dialogue)
    T.singleton_class.prepend(Controls)
    # Install production battle wrappers ahead of the QA Scene wrapper so the
    # real scene first records the same native encounter, never a QA outcome.
    T.install!
    BattleCreationHelperMethods.singleton_class.prepend(Scene)
    TrainerBattle.singleton_class.prepend(HikerRoster)
    self.yes=false
    self.answers=[]
    self.fights=[]
    self.assist=H.commands=0
    box=File.join(profile,phase+"-fence")
    Dir.mkdir(box)
    bag=T::INV.inventory
    A.need(A.position==[6046,51,10] && !$PokemonGlobal.surfing,"trial began away from Kiawe")
    if phase=="wela_trial_v01"
      A.need(T.state==0 && !T.completed?,"Kiawe required an unplayed trial")
      party=Marshal.dump($player.party)
      H.scene(box) do
        A.need(P.press(:kiawe)==:declined && T.state==0,"refusing began the dances")
        self.yes=true
        self.answers=[0]
        A.need(P.press(:kiawe)==:try_dance_again && T.state==0 && fights.empty?,"wrong answer triggered a battle")
        weak=Pokemon.new(:ROWLET,1)
        AlolaPrimaryV01SeawardRescueProbe.prep(weak,:GROWL,weak:true)
        $player.party.replace([weak])
        A.need(P.press(:kiawe)==:retry && T.state==0,"Marowak loss advanced the first dance")
        strong=Pokemon.new(:GYARADOS,75)
        strong.moves=[Pokemon::Move.new(:SURF)]
        strong.heal
        H.move=:SURF
        $player.party.replace([strong])
        3.times do |i|
          strong.heal
          A.need(P.press(:kiawe)==:won && T.state==i+1,"Kiawe dance #{i+1} victory did not advance")
        end
        A.need(assist==1 && !T.completed?,"missing Salazzle or accepted reward before interaction")
        $player.party.replace(Marshal.load(party))
        A.need(P.press(:kiawe)==:awarded && P.press(:kiawe)==:already_awarded && T.completed?,
          "Firium Z or Charizard receipt was missing or duplicable")
      end
      expected=bag.merge(T::FIRE=>[bag.fetch(T::FIRE,0),1].max,T::BALL=>bag.fetch(T::BALL,0)+10)
      A.need(T::INV.inventory==expected && fights.map { |v| v[0,2] }==
        [[:MAROWAK,1],[:MAROWAK,1],[:MAGMAR,0],[:MAROWAK,1]],"Wela battle count or reward receipt mismatch")
      marker=MARK
    elsif phase=="wela_trial_v01_cold"
      A.need(T.completed? && T.state==3,"Firium Z/Charizard registration did not survive reopening")
      H.scene(box) do
        A.need(P.press(:kiawe)==:already_awarded,"reward replay after reopening")
      end
      A.need(T::INV.inventory==bag && fights.empty?,"reopening replayed trial or Quick Balls")
      marker=COLD
    else
      raise "unknown Wela dance proof"
    end
    A.need(A.position==[6046,51,10] && File.binread(slot)==old && Dir.empty?(box) &&
      !File.exist?("Data/Map6047.rxdata"),"Kiawe modified earlier save or automatically opened the tunnel")
    A.need(Game.save("File A",safe:true),"could not save Wela completed trial") if marker==MARK
    File.binwrite("Data/alola-home6027-#{phase}.txt",[nonce,marker,6046,16].join(","))
    puts marker
  end
end
