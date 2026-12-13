# frozen_string_literal: true
require_relative "alola_primary_v01_verdant_chamber_native"
require_relative "alola_primary_v01_verdant_totem"

module AlolaPrimaryV01VerdantTotemProbe
  T=BlueAlolaV01VerdantTotem
  C=BlueAlolaV01VerdantChamber
  P=AlolaPrimaryV01VerdantChamberProbe
  A=BlueAlolaFirstHauPrimary
  Y=AlolaPrimaryV01SchoolyardProbe
  H=AlolaPrimaryV01HauProbe
  INV=BlueAlolaPrimaryHalaHandoff::REWARD
  MARK="ALOLA_PRIMARY_V01_VERDANT_TOTEM_NATIVE_OK"
  COLD="ALOLA_PRIMARY_V01_VERDANT_TOTEM_REOPEN_OK"
  class << self
    attr_accessor :attempts,:turns,:winning,:ally_seen,:joins
  end

  module SceneInput
    def pbStartBattle(battle)
      AlolaPrimaryV01VerdantTotemProbe.attempts+=1
      super
    end
    def pbSOSJoin(index)
      AlolaPrimaryV01VerdantTotemProbe.joins+=1
      super
    end
    def pbCommandMenu(*); 0; end
    def pbDisplayConfirmMessage(*); false; end
    def pbDisplayPausedMessage(line,&block); pbDisplayMessage(line,true,&block); end
    def pbFightMenu(index,*)
      p=AlolaPrimaryV01VerdantTotemProbe
      move=p.turns.zero? || !p.winning ? :SPLASH : :SWIFT
      p.observe_ally(@battle) if p.winning && p.turns==1
      slot=@battle.battlers[index].moves.index { |m| m && m.id==move }
      A.need(slot && (yield slot),"Totem fixture did not choose a real move")
      p.turns+=1
    end
    def pbChooseTarget(index,target_data,visible_sprites=nil)
      if target_data.id==:AllNearFoes && index==0 && AlolaPrimaryV01VerdantTotemProbe.ally_seen
        selected=pbFirstTarget(index,target_data)
        A.need(selected.is_a?(Integer) && selected>=0,"Totem native target menu returned no target")
        return selected
      end
      super
    end
  end

  module Adapter
    def create_battle_scene
      scene=super
      scene.extend(SceneInput) if T.active?
      scene
    end
  end

  def self.observe_ally(battle)
    leader=battle.battlers[1]
    partners=battle.battlers.compact.select { |b| b.opposes? && !b.equal?(leader) && !b.fainted? }
    A.need(leader && leader.totemBattler && leader.stages[:DEFENSE]==1 &&
      battle.sosBattle && battle.sos_chain==1 && !battle.canRun && battle.disablePokeBalls && partners.one?,
      "Totem aura, first-turn SOS, or native battle rules missing")
    mate=partners.first
    m=mate.pokemon
    expected=T.legal(T::ROSTER.fetch(T.state["edition"]).last)
    actual=[m.species,m.form,m.level,m.ability_id,m.moves.map(&:id)]
    A.need(mate.wild? && !mate.totemBattler && actual==expected,
      "native Totem ally differs: #{actual.inspect}, expected #{expected.inspect}")
    self.ally_seen=true
  end

  def self.act(want)
    Y.action(T::ID,8,T::AT,T::AT,8,timeout:145)
    A.need(T.outcome==want,"Totem expected #{want}, got #{T.outcome.inspect}")
  end

  def self.run(phase,nonce,saves,profile)
    AlolaPrimaryV01LillieProbe.ensure_stone_catalog
    slot=File.expand_path(SaveData.get_full_path("File A"))
    A.need(File.dirname(slot).casecmp?(saves) && Dir.children(saves)==[File.basename(slot)],"Totem save outside QA")
    bytes=File.binread(slot)
    data=SaveData.read_from_file(slot)
    A.need(SaveData.valid?(data),"Totem predecessor invalid")
    SaveData.mark_values_as_unloaded
    Game.load(data)
    A.need(C.ready? && C.chamber? && !File.exist?("Data/Map6012.rxdata"),"Totem needs native final den; no Route 3")
    AlolaIkiSeamSaveBoundary.install!
    fence=File.join(profile,phase+"-fence")
    Dir.mkdir(fence)
    $player.autosave_steps=0
    $game_system.encounter_disabled=true
    T.install!
    BattleCreationHelperMethods.singleton_class.prepend(Adapter)
    self.attempts=self.turns=self.joins=0
    self.ally_seen=self.winning=false
    items=INV.inventory
    if phase=="verdant_totem_v01"
      A.need(A.position==P::ARRIVAL && T.state && !T.state["won"],"not the untouched native chamber save")
      H.scene(fence) do
        A.need(T.play==:unavailable,"Totem allowed direct activation before approaching the pedestal")
        P.walk("in")
        won=$PokemonGlobal.instance_variable_get(C::D::FIELD)
        begin
          $PokemonGlobal.instance_variable_set(C::D::FIELD,nil)
          act(:unavailable)
          A.need(attempts.zero?,"Totem bypassed the final den")
        ensure
          $PokemonGlobal.instance_variable_set(C::D::FIELD,won)
        end
        original=Marshal.dump($player.party)
        mon=$player.party.first
        $player.party.replace([mon])
        mon.level=3
        mon.calc_stats
        mon.moves=[Pokemon::Move.new(:SPLASH)]
        mon.heal
        mon.hp=1
        act(:retry)
        A.need(T.state && !T.state["won"] && attempts==1 && turns>0 && INV.inventory==items,
          "Totem loss progressed the trial, issued a reward or bypassed battle")
        mon.level=55
        mon.iv[:SPECIAL_ATTACK]=31
        mon.ev[:SPECIAL_ATTACK]=252
        mon.calc_stats
        mon.moves=[:SPLASH,:SWIFT].map { |m| Pokemon::Move.new(m) }
        mon.heal
        self.turns=self.joins=0
        self.winning=true
        act(:won)
        A.need(T.state["won"] && attempts==2 && turns>=2 && joins==1 && ally_seen,
          "Totem retry did not witness its aura and a single real SOS ally")
        act(:already_won)
        A.need(attempts==2 && INV.inventory==items,"Totem repeated or gave an unstaged item")
        $player.party.replace(Marshal.load(original))
      end
      A.need(File.binread(slot)==bytes && Dir.empty?(fence) && Game.save("File A",safe:true),
        "Totem wrote the wrong save")
      marker=MARK
    else
      A.need(phase=="verdant_totem_v01_cold" && A.position==T::AT && T.state["won"],"Totem win did not persist")
      H.scene(fence) do
        act(:already_won)
        P.walk("out")
        P.leave
      end
      A.need(A.position==P::FRONT && T.state["won"] && attempts.zero? && joins.zero? && turns.zero? && INV.inventory==items &&
        File.binread(slot)==bytes && Dir.empty?(fence),"Totem repeated or wrote on cold reload")
      marker=COLD
    end
    File.binwrite("Data/alola-home6027-#{phase}.txt",[nonce,marker,C::MAP,1].join(","))
    puts marker
  end
end
