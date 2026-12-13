# frozen_string_literal: true
require_relative "alola_primary_v01_aether_gladion_native"
require_relative "alola_primary_v01_nanu_trial"
module AlolaPrimaryV01NanuTrialProbe
  T=BlueAlolaV01NanuGrandTrial
  F=BlueAlolaV01CharizardGlide
  P=AlolaPrimaryV01AetherGladionProbe
  A=P::A
  J=P::J
  H=P::H
  N=P::N
  MARK="ALOLA_PRIMARY_V01_NANU_DARKINIUM_Z_NATIVE_OK"
  COLD="ALOLA_PRIMARY_V01_NANU_DARKINIUM_Z_REOPEN_OK"
  class << self
    attr_accessor :yes,:full,:count,:native_z_eligibility
  end
  module Dialogue
    def say(line); J.show_for_qa { super(line) }; end
    def ask(_); AlolaPrimaryV01NanuTrialProbe.yes; end
  end
  module FlightDialogue
    def say(line); J.show_for_qa { super(line) }; end
  end
  module Bag
    def can_add?(it,*)
      return false if it==T::Z && AlolaPrimaryV01NanuTrialProbe.full
      super
    end
  end
  module Team
    def start_core(tr,*)
      if T.active?
        got=tr.party.map { |p| [p.species,p.form,p.level,p.gender,p.ability_id,p.moves.map(&:id),p.item_id] }
        A.need(tr.trainer_type==T::TYPE && got==T::TEAM && tr.items==[T::RING],"Nanu's USUM team or Z-Ring shifted")
        AlolaPrimaryV01NanuTrialProbe.count+=1
      end
      super
    end
  end
  module Scene
    def create_battle_scene
      s=super
      if T.active?
        s.extend(H::SceneInput)
        s.extend(Eligibility)
      end
      s
    end
  end
  module Eligibility
    def pbFightMenu(idx,*)
      foe=@battle.battlers[1]
      if foe && foe.species==:PERSIAN && foe.form==1
        b=@battle
        AlolaPrimaryV01NanuTrialProbe.native_z_eligibility ||= b.pbHasZRing?(1) &&
          (b.pbCanZMove?(1) || b.pbRegisteredZMove?(1))
      end
      super
    end
  end
  def self.walk(tag)
    $player.autosave_steps=0
    File.readlines("Data/alola-primary-v01-nanu-#{tag}.csv",chomp:true).each do |row|
      d,x,y=row.split(",").map { |v| Integer(v) }
      N.step(d,[6006,x,y])
    end
  end
  def self.act(k)
    m,_,i,_,at,d,*_=T::ACTORS.fetch(k)
    J::Y.action(i,d,[m,*at],[m,*at],d,timeout:255)
    T.outcome
  end
  def self.run(phase,nonce,saves,profile)
    AlolaPrimaryV01LillieProbe.ensure_stone_catalog
    A.need(BlueAlolaV01IkiGrandTrial.prepare_catalog! && BlueAlolaV01FirstNihilego.prepare_catalog! &&
      BlueAlolaV01SophoclesTrial.prepare_catalog!,"Nanu prior catalogs unavailable")
    slot=File.expand_path(SaveData.get_full_path("File A"))
    A.need(File.dirname(slot).casecmp?(saves) && Dir.children(saves)==[File.basename(slot)],"Nanu save outside QA")
    old=File.binread(slot)
    doc=SaveData.read_from_file(slot)
    A.need(SaveData.valid?(doc),"Grand Trial requires authentic Gladion victory and Nanu's invitation")
    SaveData.mark_values_as_unloaded
    Game.load(doc)
    AlolaIkiSeamSaveBoundary.install!
    A.need(T.install!,"Nanu native entrance not bound")
    $game_system.encounter_disabled=true
    Input.singleton_class.prepend(J::DialogueInput)
    T.singleton_class.prepend(Dialogue)
    F.singleton_class.prepend(FlightDialogue)
    TrainerBattle.singleton_class.prepend(Team)
    BattleCreationHelperMethods.singleton_class.prepend(Scene)
    $bag.singleton_class.prepend(Bag)
    self.yes=self.full=self.native_z_eligibility=false
    self.count=H.commands=0
    inv=T::INV.inventory
    box=File.join(profile,phase+"-fence")
    Dir.mkdir(box)
    if phase=="nanu_grand_trial_v01"
      A.need(A.position==[6067,36,19] && T.state==0 && !T.stamp,"Grand Trial started before Malie")
      party=Marshal.dump($player.party)
      H.scene(box) do
        origin=$stats.fly_count
        A.need(F.available.include?(6006) && F.fly(6006) && A.position==[6006,82,47] &&
          $stats.fly_count==origin+1,"native Charizard failed to fly from Aether House to visited Malie")
        walk("nanu")
        A.need(act(:nanu)==:declined && count.zero?,"Nanu forced unwanted trial")
        self.yes=true
        weak=Pokemon.new(:ROWLET,1)
        AlolaPrimaryV01SeawardRescueProbe.prep(weak,:GROWL,weak:true)
        $player.party.replace([weak])
        A.need(act(:nanu)==:retry && !T.stamp && !T.rescue_ferry_ready?,"defeat gave Grand Trial stamp")
        good=Pokemon.new(:GARDEVOIR,94)
        good.moves=[Pokemon::Move.new(:MOONBLAST)]
        good.heal
        $player.party.replace([good])
        H.move=:MOONBLAST
        A.need(act(:nanu)==:won && !T.stamp && good.hp==good.totalhp,"native Nanu victory or healing wrong")
        $player.party.replace(Marshal.load(party))
        self.full=true
        A.need(act(:nanu)==:bag_full && !T.stamp && T::INV.inventory==inv,"full bag lost Darkinium Z or opened ferry")
        self.full=false
        A.need(act(:nanu)==:awarded && act(:nanu)==:already_awarded && T.stamp==:ulaula && !T.rescue_ferry_ready?,
          "Nanu did not award stamp and Darkinium Z exactly once")
        walk("gladion")
        A.need(act(:gladion)==:rescue_requested && act(:gladion)==:already_requested && T.rescue_ferry_ready?,
          "Gladion did not request the rescue ferry")
      end
      A.need(count==2 && native_z_eligibility && T::INV.inventory==inv.merge(T::Z=>[1,inv.fetch(T::Z,0)].max),
        "Nanu battle, Persian native Z eligibility or inventory wrong")
      marker=MARK
    elsif phase=="nanu_grand_trial_v01_cold"
      A.need(A.position==[6006,85,48] && T.stamp==:ulaula && T.rescue_ferry_ready?,"Nanu receipt or ferry request lost")
      H.scene(box) do
        A.need(act(:gladion)==:already_requested,"Gladion repeated Aether rescue dialogue after reload")
      end
      A.need(T::INV.inventory==inv && count.zero?,"Nanu reward or battle replayed after reload")
      marker=COLD
    else
      raise "unknown Nanu trial phase"
    end
    A.need(A.position==[6006,85,48] && File.binread(slot)==old && Dir.empty?(box),"Nanu modified an older save")
    A.need(Game.save("File A",safe:true),"could not save Nanu Grand Trial") if marker==MARK
    File.binwrite("Data/alola-home6027-#{phase}.txt",[nonce,marker,6006,9].join(","))
    puts marker
  ensure
    self.full=false
  end
end
