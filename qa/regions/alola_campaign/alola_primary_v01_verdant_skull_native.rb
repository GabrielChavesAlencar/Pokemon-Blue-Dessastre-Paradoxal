# frozen_string_literal: true
require_relative "alola_primary_v01_verdant_bridge_runtime_native"
require_relative "alola_primary_v01_verdant_skull"

module AlolaPrimaryV01VerdantSkullProbe
  K=BlueAlolaV01VerdantSkull
  D=BlueAlolaV01VerdantSecondDen
  O=BlueAlolaV01VerdantOffer
  B=AlolaPrimaryV01VerdantBridgeRuntimeProbe
  A=BlueAlolaFirstHauPrimary
  H=AlolaPrimaryV01HauProbe
  N=AlolaHomeNative
  T=AlolaPrimaryV01HauoliBattlesProbe
  Y=AlolaPrimaryV01SchoolyardProbe
  INV=BlueAlolaPrimaryHalaHandoff::REWARD
  WEST=[6032,5,15].freeze
  MARK="ALOLA_PRIMARY_V01_VERDANT_SKULL_NATIVE_OK"
  COLD="ALOLA_PRIMARY_V01_VERDANT_SKULL_REOPEN_OK"

  class << self
    attr_accessor :authored,:native
  end

  module Roster
    def start_core(foe,*)
      if K.active?
        m=foe.party.fetch(0)
        A.need(foe.trainer_type==K::TYPE && foe.party.one? &&
          [m.species,m.level,m.gender,m.item_id,m.ability_id,m.moves.map(&:id)]==[:DROWZEE,11,0,nil,:INSOMNIA,[:POUND]],"wrong authored Verdant Drowzee")
        AlolaPrimaryV01VerdantSkullProbe.authored+=1
      end
      super
    end
  end
  module Input
    def create_battle_scene
      scene=super
      if K.active?
        scene.extend(H::SceneInput)
        scene.extend(Evidence)
      end
      scene
    end
  end
  module Evidence
    def pbStartBattle(battle)
      foe=battle.pbParty(1).compact
      A.need(foe.one? && !battle.wildBattle? &&
        [foe.first.species,foe.first.ability_id,foe.first.moves.map(&:id)]==[:DROWZEE,:INSOMNIA,[:POUND]],
        "Verdant never started a native trainer battle against Drowzee")
      AlolaPrimaryV01VerdantSkullProbe.native+=1
      puts "VERDANT_SKULL_NATIVE_DROWZEE_LEVEL=#{foe.first.level}"
      super
    end
  end

  def self.cross_into_loss
    B.walk(6,6.upto(19))
    A.need(A.position==K::LAST_DECK && N.idle? && $game_player.passable?(19,15,6),"Verdant Skull bank is not walkable")
    due=System.uptime+110
    stable=0
    $game_player.move_generic(6,true)
    while stable<3
      Graphics.update
      ::Input.update
      $scene.update
      A.need(System.uptime<due,"Verdant Skull crossing never returned: #{A.position.inspect}, outcome=#{K.outcome.inspect}")
      stable=(A.position==K::AT && N.idle? && K.outcome==:retry) ? stable+1 : 0
    end
  end

  def self.skull_switches?(v)
    K::ACTORS.keys.all? { |id| !!$game_self_switches[[6032,id,"A"]]==v }
  end

  def self.run(phase,nonce,saves,profile)
    AlolaPrimaryV01LillieProbe.ensure_stone_catalog
    slot=File.expand_path(SaveData.get_full_path("File A"))
    A.need(File.dirname(slot).casecmp?(saves) && Dir.children(saves)==[File.basename(slot)],"Verdant Skull fixture outside QA")
    bytes=File.binread(slot)
    save=SaveData.read_from_file(slot)
    A.need(SaveData.valid?(save),"Verdant Skull predecessor invalid")
    SaveData.mark_values_as_unloaded
    Game.load(save)
    A.need(D.state && D.state["won"] && !File.exist?("Data/Map6012.rxdata"),"Verdant Skull lacked both den wins")
    fence=File.join(profile,phase+"-fence")
    Dir.mkdir(fence)
    AlolaIkiSeamSaveBoundary.install!
    $player.autosave_steps=0
    $game_system.encounter_disabled=true
    TrainerBattle.singleton_class.prepend(Roster)
    BattleCreationHelperMethods.singleton_class.prepend(Input)
    spoken=[]
    K.define_singleton_method(:say) { |line| spoken << line }
    self.authored=self.native=H.commands=0
    K.install!
    A.need(K.stage? && O.verified_gallery?,"Verdant Skull map event signature changed")
    items=INV.inventory
    second=D.state
    if phase=="verdant_skull_v01"
      A.need(A.position==WEST && K.state["crossings"]==0 && skull_switches?(false),"Skull intro did not start from the west fixture")
      money=$player.money
      H.scene(fence) do
        A.need(K.challenge==:unavailable && K.play(Object.new)==:unavailable,"Skull accepted a direct call")
        B.walk(6,6.upto(20))
        A.need(K.state["crossings"]==1 && native.zero? && skull_switches?(false) && spoken.empty?,
          "Skull appeared on the first crossing")
        B.walk(4,19.downto(5))
        original=Marshal.dump($player.party)
        mon=$player.party.first
        $player.party.replace([mon])
        T.prep(mon,:GROWL,true)
        cross_into_loss
        lost_money=$player.money
        A.need(K.state["crossings"]==2 && !K.state["won"] && skull_switches?(true),
          "Skull loss changed story: outcome=#{K.outcome.inspect} crossings=#{K.state["crossings"]} won=#{K.state["won"]}")
        A.need(native==1 && authored==1 && H.commands>0 && spoken.size==2,
          "Skull loss scene mismatch: native=#{native} authored=#{authored} commands=#{H.commands} lines=#{spoken.size}")
        A.need(INV.inventory==items,"Skull loss altered the bag")
        # Native trainer defeat may deduct money; it must never pay the player.
        A.need(lost_money<=money,"Skull loss paid a prize: #{money} -> #{lost_money}")
        puts "VERDANT_SKULL_NATIVE_LOSS_DEDUCTION=#{money-lost_money}"
        T.prep(mon,:CRUNCH)
        mon.level=35
        mon.iv[:ATTACK]=31
        mon.ev[:ATTACK]=252
        mon.calc_stats
        mon.heal
        Y.action(4,8,K::AT,K::AT,8,timeout:110)
        A.need(K.outcome==:won && K.state["won"] && native==2 && authored==2 && spoken.size==3 &&
          $player.money>lost_money,"Verdant Skull retry did not win or pay its native reward: outcome=#{K.outcome.inspect} native=#{native} authored=#{authored} money=#{$player.money} prior=#{lost_money}")
        payout=$player.money-lost_money
        Y.action(4,8,K::AT,K::AT,8)
        A.need(K.outcome==:already_won && native==2 && $player.money==lost_money+payout,"Verdant Skull battle or reward repeated")
        puts "VERDANT_SKULL_NATIVE_PAYOUT=#{payout}"
        $player.party.replace(Marshal.load(original))
      end
      A.need(D.state==second && INV.inventory==items && File.binread(slot)==bytes && Dir.empty?(fence) &&
        A.position==K::AT && Game.save("File A",safe:true),"Verdant Skull save containment failed")
      marker=MARK
    else
      A.need(phase=="verdant_skull_v01_cold" && A.position==K::AT && K.state["won"] &&
        skull_switches?(true),"Verdant Skull did not persist")
      money=$player.money
      H.scene(fence) do
        B.walk(4,19.downto(5))
        B.walk(6,6.upto(20))
        A.need(spoken.empty?,"Verdant Skull intro repeated after reload")
        Y.action(4,8,K::AT,K::AT,8)
      end
      A.need(K.outcome==:already_won && native.zero? && authored.zero? && H.commands.zero? &&
        K.state["won"] && D.state==second && $player.money==money && INV.inventory==items &&
        File.binread(slot)==bytes && Dir.empty?(fence),"Verdant Skull replayed or wrote after reload")
      marker=COLD
    end
    File.binwrite("Data/alola-home6027-#{phase}.txt",[nonce,marker,6032,1].join(","))
    puts marker
  end
end
