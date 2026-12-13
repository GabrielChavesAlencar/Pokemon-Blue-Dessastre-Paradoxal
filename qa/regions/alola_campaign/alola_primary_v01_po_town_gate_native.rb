# frozen_string_literal: true
require_relative "alola_primary_v01_po_town_corridor_native"
require_relative "alola_primary_v01_po_town_gate"
module AlolaPrimaryV01PoTownGateProbe
  T=BlueAlolaV01PoTownGate
  P=AlolaPrimaryV01PoTownCorridorProbe
  A=P::A
  J=P::J
  H=P::H
  N=P::N
  MARK="ALOLA_PRIMARY_V01_PO_TOWN_GUARDS_NANU_NATIVE_OK"
  COLD="ALOLA_PRIMARY_V01_PO_TOWN_GUARDS_NANU_REOPEN_OK"
  class << self
    attr_accessor :yes,:fights,:doubles
  end
  module Dialogue
    def say(line); J.show_for_qa { super(line) }; end
    def ask(_); AlolaPrimaryV01PoTownGateProbe.yes; end
  end
  module Pair
    def start_core(*foes)
      if T.active?
        got=foes.map do |npc|
          A.need(npc.party.one?,"Po Town rival was not separate trainer")
          p=npc.party.first
          [npc.trainer_type,p.species,p.level,p.gender]
        end
        A.need(got==T::GUARD_TEAM,"Po Town guard doubles incorrect")
        AlolaPrimaryV01PoTownGateProbe.fights+=1
      end
      super
    end
  end
  module Arena
    def create_battle_scene
      s=super
      if T.active?
        s.extend(H::SceneInput)
        s.extend(Metrics)
      end
      s
    end
  end
  module Metrics
    def pbStartBattle(b)
      A.need(!b.singleBattle? && b.opponent.size==2,"Po Town guard battle collapsed into a single")
      AlolaPrimaryV01PoTownGateProbe.doubles+=1
      super
    end
    def pbChooseTarget(*)
      @battle.battlers.find { |b| b && b.index.odd? && !b.fainted? }&.index || -1
    end
  end
  def self.walk(tag)
    $player.autosave_steps=0
    File.readlines("Data/alola-primary-v01-po-gate-#{tag}.csv",chomp:true).each do |row|
      m,d,x,y=row.split(",").map { |v| Integer(v) }
      N.step(d,[m,x,y])
    end
  end
  def self.port(key,blocked:false)
    m,_,i,_,at,d,_,dst=T::PORTS.fetch(key)
    J::Y.action(i,d,[m,*at],blocked ? [m,*at] : dst[1,3],blocked ? d : dst[4],timeout:120)
  end
  def self.act(key)
    i,_,at,d,*_=T::ACTORS.fetch(key)
    J::Y.action(i,d,[6026,*at],[6026,*at],d,timeout:230)
    T.outcome
  end
  def self.shady
    at=[6008,26,10]
    J::Y.action(2,8,at,at,8,timeout:100)
    T.outcome
  end
  def self.run(phase,nonce,saves,profile)
    AlolaPrimaryV01LillieProbe.ensure_stone_catalog
    A.need(BlueAlolaV01IkiGrandTrial.prepare_catalog! && BlueAlolaV01FirstNihilego.prepare_catalog! &&
      BlueAlolaV01SophoclesTrial.prepare_catalog!,"Po Town inherited catalog unavailable")
    slot=File.expand_path(SaveData.get_full_path("File A"))
    A.need(File.dirname(slot).casecmp?(saves) && Dir.children(saves)==[File.basename(slot)],"Po Town save outside QA")
    old=File.binread(slot)
    doc=SaveData.read_from_file(slot)
    A.need(SaveData.valid?(doc),"Po Town needs authentic Route 17 checkpoint")
    SaveData.mark_values_as_unloaded
    Game.load(doc)
    AlolaIkiSeamSaveBoundary.install!
    $game_system.encounter_disabled=true
    Input.singleton_class.prepend(J::DialogueInput)
    T.singleton_class.prepend(Dialogue)
    TrainerBattle.singleton_class.prepend(Pair)
    BattleCreationHelperMethods.singleton_class.prepend(Arena)
    self.yes=false
    self.fights=self.doubles=H.commands=0
    inv=T::INV.inventory
    box=File.join(profile,phase+"-fence")
    Dir.mkdir(box)
    if phase=="po_gate_v01"
      A.need(A.position==[6026,25,6] && !T.open? && T.state==0,"Po Town started without its closed gate")
      team=Marshal.dump($player.party)
      H.scene(box) do
        port(:into_town,blocked:true)
        walk("left")
        weak=[:ROWLET,:LITTEN].map { |sp| Pokemon.new(sp,1) }
        weak.each { |pk| AlolaPrimaryV01SeawardRescueProbe.prep(pk,:GROWL,weak:true) }
        $player.party.replace(weak.first(1))
        A.need(act(:left_guard)==:needs_pair && fights.zero?,"Po Town guard accepts one Pokémon")
        $player.party.replace(weak)
        A.need(act(:left_guard)==:declined && fights.zero?,"Po Town guard ignored refusal")
        self.yes=true
        A.need(act(:left_guard)==:retry && T.state==0 && !T.open?,"guard defeat opened Po Town")
        strong=[:LUCARIO,:MIENSHAO].map do |sp|
          p=Pokemon.new(sp,90)
          p.moves=[Pokemon::Move.new(:AURASPHERE)]
          p.heal
          p
        end
        $player.party.replace(strong)
        H.move=:AURASPHERE
        A.need(act(:left_guard)==:won && !T.open? && $game_self_switches[[6026,6,"B"]],
          "double victory skipped Nanu or failed to show him")
        $player.party.replace(Marshal.load(team))
        walk("nanu")
        A.need(act(:nanu)==:opened && act(:nanu)==:already_open && T.open?,"Nanu's gate receipt is wrong")
        walk("gate")
        port(:into_town)
        walk("shady")
        A.need(shady==:sealed,"Shady House opened before its authentic sectors")
      end
      A.need(fights==2 && doubles==2,"Po Town double battle did not run loss and victory")
      marker=MARK
    elsif phase=="po_gate_v01_cold"
      A.need(A.position==[6008,26,10] && T.open?,"Po Town gate did not reopen")
      H.scene(box) do
        walk("town-return")
        port(:out_town)
        A.need($game_self_switches[[6026,4,"A"]] && $game_self_switches[[6026,5,"A"]],"guards returned")
        port(:into_town)
        walk("shady")
        A.need(shady==:sealed,"Shady House changed gate after save")
      end
      A.need(fights.zero? && doubles.zero?,"the gate battle repeated")
      marker=COLD
    else
      raise "unknown Po Town gate phase"
    end
    A.need(A.position==[6008,26,10] && T.open? && T::INV.inventory==inv &&
      !File.exist?("Data/Map6070.rxdata") && File.binread(slot)==old && Dir.empty?(box),"Po Town damaged a save or activated the wrong interior")
    A.need(Game.save("File A",safe:true),"could not save Po Town gate") if marker==MARK
    File.binwrite("Data/alola-home6027-#{phase}.txt",[nonce,marker,6008,2].join(","))
    puts marker
  end
end
