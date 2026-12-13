# frozen_string_literal: true
require_relative "alola_primary_v01_route3_return_native"
require_relative "alola_primary_v01_iki_grand_trial"

module AlolaPrimaryV01IkiGrandTrialProbe
  T=BlueAlolaV01IkiGrandTrial
  R=AlolaPrimaryV01Route3ReturnProbe
  B=R::B
  J=R::J
  A=R::A
  N=R::N
  H=J::H
  MARK="ALOLA_PRIMARY_V01_IKI_GRAND_TRIAL_NATIVE_OK"
  COLD="ALOLA_PRIMARY_V01_IKI_GRAND_TRIAL_REOPEN_OK"
  class << self
    attr_accessor :fights,:native_fights,:accepted
  end
  module Talk
    def say(line)
      AlolaPrimaryV01IkiGrandTrialProbe::J.show_for_qa { super(line) }
    end
    def ask; AlolaPrimaryV01IkiGrandTrialProbe.accepted; end
  end
  module Team
    def start_core(foe,*)
      p=AlolaPrimaryV01IkiGrandTrialProbe
      if T.active?
        signature=foe.party.map { |mon| [mon.species,mon.level,mon.ability_id,mon.item_id,mon.moves.map(&:id)] }
        A.need(signature==T::TEAM && foe.trainer_type==T::TYPE && foe.items.include?(:ZRING),
          "Hala did not receive the exact USUM team and Z-Ring")
        p.fights+=1
      end
      super
    end
  end
  module SceneArm
    def create_battle_scene
      scene=super
      if T.active?
        scene.extend(H::SceneInput)
        scene.extend(Seen)
      end
      scene
    end
  end
  module Seen
    def pbStartBattle(b)
      A.need(b.pbParty(1).map(&:species)==T::TEAM.map(&:first),
        "native Grand Trial opponent roster was replaced")
      AlolaPrimaryV01IkiGrandTrialProbe.native_fights+=1
      super
    end
  end
  def self.walk(tag)
    $player.autosave_steps=0
    File.readlines("Data/alola-primary-v01-iki-grand-trial-#{tag}.csv",chomp:true).each do |line|
      dir,x,y=line.split(",").map { |v| Integer(v) }
      N.step(dir,[6000,x,y])
    end
  end
  def self.press(id)
    at=[6000,*T::ACTORS.fetch(id)[1]]
    J::Y.action(id,8,at,at,8,timeout:110)
    T.outcome
  end
  def self.with_full_pocket
    sizes=Settings::BAG_MAX_POCKET_SIZE
    bag=$bag
    $bag=Marshal.load(Marshal.dump(bag))
    pocket=GameData::Item.get(T::PAGER).pocket
    slots=$bag.instance_variable_get(:@pockets).fetch(pocket)
    limits=sizes.dup
    limits[pocket-1]=slots.length
    Settings.send(:remove_const,:BAG_MAX_POCKET_SIZE)
    Settings.const_set(:BAG_MAX_POCKET_SIZE,limits.freeze)
    A.need(!$bag.can_add?(T::PAGER,1),"test Ride Pager pocket was not constrained")
    yield
  ensure
    $bag=bag
    if sizes && !Settings::BAG_MAX_POCKET_SIZE.equal?(sizes)
      Settings.send(:remove_const,:BAG_MAX_POCKET_SIZE)
      Settings.const_set(:BAG_MAX_POCKET_SIZE,sizes)
    end
  end

  def self.run(phase,nonce,saves,profile)
    AlolaPrimaryV01LillieProbe.ensure_stone_catalog
    A.need(T.prepare_catalog!,"Ride Pager not native Key Item")
    slot=File.expand_path(SaveData.get_full_path("File A"))
    A.need(File.dirname(slot).casecmp?(saves) && Dir.children(saves)==[File.basename(slot)],"Hala save outside QA")
    original=File.binread(slot)
    save=SaveData.read_from_file(slot)
    A.need(SaveData.valid?(save),"invalid Iki return save")
    SaveData.mark_values_as_unloaded
    Game.load(save)
    A.need(T.install! && T.state && T.candidate?,"grand trial outside the approved Iki return")
    AlolaIkiSeamSaveBoundary.install!
    $player.autosave_steps=0
    $game_system.encounter_disabled=true
    Input.singleton_class.prepend(J::DialogueInput)
    T.singleton_class.prepend(Talk)
    TrainerBattle.singleton_class.prepend(Team)
    BattleCreationHelperMethods.singleton_class.prepend(SceneArm)
    self.fights=self.native_fights=H.commands=0
    self.accepted=false
    box=File.join(profile,phase+"-fence")
    Dir.mkdir(box)
    case phase
    when "iki_grand_trial_v01"
      A.need(A.position==R::IKI && T.state["hala_trial"]=="ready","Grand Trial did not begin at the true return to Iki")
      party=Marshal.dump($player.party)
      H.scene(box) do
        walk("to-hala")
        A.need(press(7)==:declined && T.state["hala_trial"]=="ready","Hala refused to let the player decline")
        self.accepted=true
        p=Pokemon.new(:ROWLET,1)
        B::H::S.prep(p,:GROWL,weak:true)
        $player.party.replace([p])
        A.need(press(7)==:retry && T.state["hala_trial"]=="ready" &&
          $bag.quantity(T::CRYSTAL).zero? && $bag.quantity(T::PAGER).zero?,"defeat granted the grand trial")
        p=Pokemon.new(:GARDEVOIR,55)
        p.moves=[Pokemon::Move.new(:PSYCHIC)]
        p.heal
        H.move=:PSYCHIC
        $player.party.replace([p])
        with_full_pocket do
          before=T::INV.inventory
          A.need(press(7)==:bag_full && T.state["hala_trial"]=="won" && T::INV.inventory==before,
            "full pocket lost Hala's victory or partially granted his reward")
        end
        $player.party.replace(Marshal.load(party))
        A.need(press(7)==:registered && press(7)==:already_awarded && T.state["stamp"]=="melemele" &&
          T.state["ride"]=="tauros-charge","Hala awarded more than once or did not register Tauros")
        walk("to-kukui")
        A.need(press(8)==:finished && press(8)==:already_finished,"Kukui TM54 lost or duplicated")
      end
      A.need(fights==2 && native_fights==2 && H.commands>=2,"Hala defeat/rematch native proof missing")
      marker=MARK
    when "iki_grand_trial_v01_cold"
      A.need(A.position==[6000,19,13] && T.state["hala_trial"]=="finished","Iki Grand Trial not persisted")
      H.scene(box) { A.need(press(8)==:already_finished,"TM54 replayed after the save reopened") }
      A.need(fights.zero? && native_fights.zero?,"Grand Trial battle unexpectedly replayed")
      marker=COLD
    else
      raise "unknown Iki Grand Trial phase"
    end
    A.need($bag.quantity(T::CRYSTAL)==1 && $bag.quantity(T::PAGER)==1 && $bag.quantity(T::TM)==1 &&
      Dir.empty?(box) && File.binread(slot)==original,"Hala/Kukui reward or save boundary differs")
    A.need(Game.save("File A",safe:true),"could not save the Grand Trial completion") if marker==MARK
    File.binwrite("Data/alola-home6027-#{phase}.txt",[nonce,marker,6000,3].join(","))
    puts marker
  end
end
