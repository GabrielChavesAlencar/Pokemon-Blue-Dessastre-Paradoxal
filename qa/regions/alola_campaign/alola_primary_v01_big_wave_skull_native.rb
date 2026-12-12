# frozen_string_literal: true
require_relative "alola_primary_v01_route2_beach_native"
require_relative "alola_primary_v01_big_wave_skull"

module AlolaPrimaryV01BigWaveSkullProbe
  G=BlueAlolaV01BigWaveSkull
  P=AlolaPrimaryV01Route2BeachProbe
  A=BlueAlolaFirstHauPrimary
  H=AlolaPrimaryV01HauProbe
  T=AlolaPrimaryV01HauoliBattlesProbe
  N=AlolaHomeNative
  Y=AlolaPrimaryV01SchoolyardProbe
  B=BlueAlolaPrimaryHalaHandoff::REWARD
  MARK="ALOLA_PRIMARY_V01_BIG_WAVE_SKULL_NATIVE_OK"
  COLD="ALOLA_PRIMARY_V01_BIG_WAVE_SKULL_REOPEN_OK"
  class << self
    attr_accessor :authored,:native
  end

  module Roster
    def start_core(foe,*)
      if G.active?
        m=foe.party.fetch(0)
        A.need(foe.trainer_type==G::TYPE && foe.party.size==1 &&
          [m.species,m.level,m.gender,m.item_id]==[:DROWZEE,9,0,nil],"wrong authored Big Wave Drowzee")
        AlolaPrimaryV01BigWaveSkullProbe.authored+=1
      end
      super
    end
  end
  module Input
    def create_battle_scene
      scene=super
      if G.active?
        scene.extend(H::SceneInput)
        scene.extend(Evidence)
      end
      scene
    end
  end
  module Evidence
    def pbStartBattle(battle)
      party=battle.pbParty(1).compact
      A.need(party.length==1 && party[0].species==:DROWZEE,"Big Wave encounter never reached native Drowzee")
      AlolaPrimaryV01BigWaveSkullProbe.native+=1
      super
    end
  end

  def self.walk(tag)
    File.readlines("Data/alola-primary-v01-big-wave-skull-#{tag}.csv",chomp:true).each do |line|
      d,id,x,y=line.split(",").map { |v| Integer(v) }
      N.step(d,[id,x,y])
    end
  end

  def self.fight(want)
    Y.action(1,6,P::B,P::B,6,timeout:105)
    A.need(G.outcome==want,"expected Big Wave #{want}, got #{G.outcome.inspect}")
  end
  def self.gift(want)
    at=[6035,*G::GIFT_STAND]
    Y.action(G::GIFT_ID,8,at,at,8)
    A.need(G.outcome==want,"expected Fresh Water #{want}, got #{G.outcome.inspect}")
  end
  def self.locked?
    !G.state["won"] && !$game_self_switches[[6011,21,"A"]] &&
      !$game_self_switches[[6035,1,"A"]]
  end
  def self.enter
    Y.action(20,4,P::R,P::B,4)
  end
  def self.leave
    Y.action(1,6,P::B,P::R,6)
  end

  def self.with_full_pocket
    original=$bag
    limits=Settings::BAG_MAX_POCKET_SIZE
    $bag=Marshal.load(Marshal.dump(original))
    index=GameData::Item.get(G::GIFT).pocket
    cap=Settings::BAG_MAX_PER_SLOT
    qty=cap-$bag.quantity(G::GIFT)
    A.need(qty>=0 && (qty.zero? || $bag.add(G::GIFT,qty)),"Fresh Water fill failed")
    pocket=$bag.instance_variable_get(:@pockets).fetch(index)
    fake=limits.dup
    fake[index-1]=pocket.length
    Settings.send(:remove_const,:BAG_MAX_POCKET_SIZE)
    Settings.const_set(:BAG_MAX_POCKET_SIZE,fake.freeze)
    A.need(G.state && !$bag.can_add?(G::GIFT,1),"full pocket lost ownership or can still accept Fresh Water")
    yield
    A.need($bag.quantity(G::GIFT)==cap,"full-bag trial modified Fresh Water")
  ensure
    $bag=original
    if limits && Settings::BAG_MAX_POCKET_SIZE!=limits
      Settings.send(:remove_const,:BAG_MAX_POCKET_SIZE)
      Settings.const_set(:BAG_MAX_POCKET_SIZE,limits)
    end
  end

  def self.run(phase,nonce,saves,profile)
    AlolaPrimaryV01LillieProbe.ensure_stone_catalog
    slot=File.expand_path(SaveData.get_full_path("File A"))
    A.need(File.dirname(slot).casecmp?(saves) && Dir.children(saves)==[File.basename(slot)],"Big Wave save outside QA")
    before=File.binread(slot)
    data=SaveData.read_from_file(slot)
    A.need(SaveData.valid?(data),"invalid Big Wave save")
    SaveData.mark_values_as_unloaded
    Game.load(data)
    A.need(A.position==P::R && G.state && !File.exist?("Data/Map6032.rxdata"),"Big Wave story predecessor missing")
    fence=File.join(profile,phase+"-fence")
    Dir.mkdir(fence)
    AlolaIkiSeamSaveBoundary.install!
    TrainerBattle.singleton_class.prepend(Roster)
    BattleCreationHelperMethods.singleton_class.prepend(Input)
    self.authored=self.native=H.commands=0
    G.define_singleton_method(:say) { |_| nil }
    accepted=false
    G.define_singleton_method(:accept?) { accepted }
    inv=B.inventory
    $player.autosave_steps=0
    $game_system.encounter_disabled=true
    if phase=="big_wave_skull_v01"
      A.need(locked? && !G.state["gift"],"beach reward or exit unlocked ahead of first fight")
      party=Marshal.dump($player.party)
      H.scene(fence) do
        enter
        walk("gift-out")
        gift(:not_yet)
        walk("gift-back")
        fight(:declined)
        mon=$player.party.first
        $player.party.replace([mon])
        T.prep(mon,:GROWL,true)
        accepted=true
        fight(:retry)
        A.need(locked? && !G.state["gift"] && B.inventory==inv,"defeat cleared the route or granted a reward")
        T.prep(mon,:CRUNCH)
        with_full_pocket do
          fight(:won)
          A.need(G.state["won"] && !G.state["gift"],"victory incorrectly depends on reward or fails to release the exit")
          leave
          walk("route-north")
          walk("route-north-back")
          enter
          walk("gift-out")
          gift(:bag_full)
        end
        gift(:granted)
        gift(:already_given)
        walk("gift-back")
        leave
        $player.party.replace(Marshal.load(party))
      end
      A.need(authored==2 && native==2 && H.commands>=2 && B.inventory==inv.merge(G::GIFT=>inv.fetch(G::GIFT,0)+1) &&
        Dir.empty?(fence) && File.binread(slot)==before && A.position==P::R &&
        Game.save("File A",safe:true),"Big Wave native retry, gift or persist failed")
      marker=MARK
    else
      A.need(phase=="big_wave_skull_v01_cold" && G.state["won"] && G.state["gift"],"Big Wave victory/reward not restored")
      H.scene(fence) do
        walk("route-north")
        walk("route-north-back")
        enter
        walk("gift-out")
        gift(:already_given)
        walk("gift-back")
        leave
      end
      A.need(authored.zero? && native.zero? && B.inventory==inv && Dir.empty?(fence) &&
        File.binread(slot)==before && A.position==P::R,"Big Wave repeated battle/gift or the QA save was changed")
      marker=COLD
    end
    File.binwrite("Data/alola-home6027-#{phase}.txt",[nonce,marker,6011,1].join(","))
    puts marker
  end
end
