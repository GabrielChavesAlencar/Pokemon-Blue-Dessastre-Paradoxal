# frozen_string_literal: true
require_relative "alola_primary_v01_brooklet_lana_native"
require_relative "alola_primary_v01_brooklet_trial"

module AlolaPrimaryV01BrookletTrialProbe
  T=BlueAlolaV01BrookletTrial
  P=AlolaPrimaryV01BrookletLanaProbe
  J=P::J
  A=P::A
  H=P::H
  N=P::N
  MARK="ALOLA_PRIMARY_V01_BROOKLET_TRIAL_NATIVE_OK"
  COLD="ALOLA_PRIMARY_V01_BROOKLET_TRIAL_REOPEN_OK"
  class << self
    attr_accessor :leaders,:awards
  end

  module Evidence
    def pbStartBattle(battle)
      foe=battle.pbParty(1).first
      AlolaPrimaryV01BrookletTrialProbe.leaders<<[T.key,foe.species,foe.level,foe.item_id]
      A.need(battle.disablePokeBalls && !battle.canRun,"native Brooklet ball/flee policy differs")
      if T.key==:totem
        A.need(battle.totemBattle==[:SPEED,1] && battle.sosBattle && battle.field.weather==:Rain,
          "Araquanid did not use speed aura, SOS, and rain settings")
      end
      super
    end
  end
  module Scene
    def create_battle_scene
      scene=super
      if T.active?
        scene.extend(H::SceneInput)
        scene.extend(Evidence)
      end
      scene
    end
  end

  def self.walk(tag)
    $player.autosave_steps=0
    File.readlines("Data/alola-primary-v01-trial-#{tag}.csv",chomp:true).each do |row|
      dir,x,y=row.split(",").map { |v| Integer(v) }
      N.step(dir,[6045,x,y])
    end
  end
  def self.act(id,dir,from,to=from,face=dir)
    J::Y.action(id,dir,[6045,*from],[6045,*to],face,timeout:130)
    T.outcome
  end
  def self.fight(key,expected)
    id,_,stand,dir,*_=T::ACTORS.fetch(key)
    A.need(act(id,dir,stand)==expected,"Brooklet #{key} did not produce #{expected}")
  end
  def self.gate(key,blocked:false)
    id,_,stand,dir,_,data=T::GATES.fetch(key)
    act(id,dir,stand,blocked ? stand : data[2,2],blocked ? dir : data[4])
  end

  def self.run(phase,nonce,saves,profile)
    AlolaPrimaryV01LillieProbe.ensure_stone_catalog
    A.need(BlueAlolaV01IkiGrandTrial.prepare_catalog!,"Ride Pager missing")
    slot=File.expand_path(SaveData.get_full_path("File A"))
    A.need(File.dirname(slot).casecmp?(saves) && Dir.children(saves)==[File.basename(slot)],"trial save outside QA")
    old=File.binread(slot)
    data=SaveData.read_from_file(slot)
    A.need(SaveData.valid?(data),"invalid Lapras predecessor")
    SaveData.mark_values_as_unloaded
    Game.load(data)
    AlolaIkiSeamSaveBoundary.install!
    $player.autosave_steps=0
    $game_system.encounter_disabled=true
    Input.singleton_class.prepend(J::DialogueInput)
    BattleCreationHelperMethods.singleton_class.prepend(Scene)
    self.leaders=[]
    H.commands=0
    bag=T::INV.inventory
    box=File.join(profile,phase+"-fence")
    Dir.mkdir(box)
    if phase=="brooklet_trial_v01"
      A.need(A.position==[6045,31,21] && T.state==[] && !$PokemonGlobal.surfing,"trial needs cold Lapras file")
      party=Marshal.dump($player.party)
      weak=Pokemon.new(:ROWLET,1)
      AlolaPrimaryV01SeawardRescueProbe.prep(weak,:GROWL,weak:true)
      strong=Pokemon.new(:RAICHU,75)
      strong.moves=[Pokemon::Move.new(:THUNDERBOLT)]
      strong.heal
      H.scene(box) do
        walk("pier-gate")
        gate(:into_den,blocked:true)
        walk("gate-pier")
        P.press(:launch_second,:paddling,moved:true)
        $player.party.replace([weak])
        fight(:second,:retry)
        A.need(!T.state.include?(:second),"loss marked required Wishiwashi")
        $player.party.replace([strong])
        H.move=:THUNDERBOLT
        fight(:second,:won)
        N.step(6,[6045,31,21])
        walk("pier-third")
        P.press(:launch_third,:paddling,moved:true)
        fight(:third,:won)
        A.need($game_screen.weather_type==:Rain,"second required Wishiwashi did not start rain")
        N.step(6,[6045,43,35])
        walk("third-gate")
        gate(:into_den)
        A.need(act(14,6,[20,41])==:unavailable,"Lana granted Waterium before Araquanid")
        walk("den-pier")
        A.need(act(12,4,[19,41],[18,41])==:paddling,"Totem pond did not use Lapras")
        N.step(8,[6045,18,40])
        N.step(4,[6045,17,40])
        fight(:totem,:won)
        N.step(6,[6045,18,40])
        N.step(2,[6045,18,41])
        N.step(6,[6045,19,41])
        N.step(6,[6045,20,41])
        $player.party.replace(Marshal.load(party))
        A.need(act(14,6,[20,41])==:granted && act(14,6,[20,41])==:already_granted,
          "Waterium Z, rod, and Dive Balls were missing or repeated")
        gate(:out_den)
      end
      expected=bag.merge(T::BALL=>bag.fetch(T::BALL,0)+10,T::CRYSTAL=>[bag.fetch(T::CRYSTAL,0),1].max,
        T::ROD=>[bag.fetch(T::ROD,0),1].max)
      A.need(T::INV.inventory==expected && T.trial_complete? &&
        leaders==[[:second,:WISHIWASHI,17,nil],[:second,:WISHIWASHI,17,nil],
                   [:third,:WISHIWASHI,18,nil],[:totem,:ARAQUANID,20,:WACANBERRY]],"wrong Brooklet native receipt")
      marker=MARK
    elsif phase=="brooklet_trial_v01_cold"
      A.need(A.position==[6045,27,45] && T.trial_complete? && !$PokemonGlobal.surfing,"lost Lana trial receipt")
      H.scene(box) do
        gate(:into_den)
        A.need(act(14,6,[20,41])==:already_granted,"Lana replayed reward after reopening")
        gate(:out_den)
      end
      A.need(T::INV.inventory==bag && leaders.empty?,"reopening replayed Brooklet battles or loot")
      marker=COLD
    else
      raise "unknown Brooklet trial phase"
    end
    A.need(A.position==[6045,27,45] && File.binread(slot)==old && Dir.empty?(box),
      "Brooklet trial escaped the disposable save boundary")
    A.need(Game.save("File A",safe:true),"could not save Lana's trial") if marker==MARK
    File.binwrite("Data/alola-home6027-#{phase}.txt",[nonce,marker,6045,12].join(","))
    puts marker
  end
end
