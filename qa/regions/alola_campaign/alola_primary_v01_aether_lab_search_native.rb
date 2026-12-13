# frozen_string_literal: true
require_relative "alola_primary_v01_aether_rescue_labs_native"
require_relative "alola_primary_v01_aether_lab_search"
module AlolaPrimaryV01AetherLabSearchProbe
  T=BlueAlolaV01AetherLabSearch
  B=T::B
  P=AlolaPrimaryV01AetherRescueLabsProbe
  A=P::A
  J=P::J
  H=P::H
  N=P::N
  MARK="ALOLA_PRIMARY_V01_AETHER_LAB_SEARCH_NATIVE_OK"
  COLD="ALOLA_PRIMARY_V01_AETHER_LAB_SEARCH_REOPEN_OK"
  class << self
    attr_accessor :witnesses
  end
  module Dialogue
    def say(text); J.show_for_qa { super(text) }; end
  end
  module Scene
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
      key=T.battle_key
      got=b.pbParty(1).compact.map { |p| [p.species,p.form,p.level,p.gender] }
      A.need(got==T::TEAMS.fetch(key) && b.trainerBattle?,"B2F did not start the canonical opponent")
      if key==:duo
        A.need(!b.singleBattle? && b.player.size==2 && b.opponent.size==2 &&
          b.player.last.name=="Hau" && b.player.last.party.map { |p| [p.species,p.form,p.level] }==[[:RAICHU,1,42]],
          "Laboratório B proof needs the real native partnership with Hau")
      else
        A.need(b.singleBattle? && !$PokemonGlobal.partner,"B2F corridor used a partner outside Lab B")
      end
      AlolaPrimaryV01AetherLabSearchProbe.witnesses << key
      super
    end
  end
  def self.walk(k)
    $player.autosave_steps=0
    File.readlines("Data/alola-primary-v01-aether-search-#{k}.csv",chomp:true).each do |row|
      d,x,y=row.split(",").map { |v| Integer(v) }
      N.step(d,[6090,x,y])
    end
  end
  def self.press(key)
    id,_,stand,*_=T::ACTORS.fetch(key)
    at=[6090,*stand]
    J::Y.action(id,8,at,at,8,timeout:255)
    T.outcome
  end
  def self.run(phase,nonce,saves,profile)
    AlolaPrimaryV01LillieProbe.ensure_stone_catalog
    f=B::F
    A.need(BlueAlolaV01IkiGrandTrial.prepare_catalog! && BlueAlolaV01FirstNihilego.prepare_catalog! &&
      BlueAlolaV01SophoclesTrial.prepare_catalog! && f.prepare_catalog!,"Aether B2F prior catalog unavailable")
    slot=File.expand_path(SaveData.get_full_path("File A"))
    A.need(File.dirname(slot).casecmp?(saves) && Dir.children(saves)==[File.basename(slot)],"B2F search save outside QA")
    old=File.binread(slot)
    doc=SaveData.read_from_file(slot)
    A.need(SaveData.valid?(doc),"B2F needs authentic departure from Hau")
    SaveData.mark_values_as_unloaded
    Game.load(doc)
    AlolaIkiSeamSaveBoundary.install!
    A.need(B::F::D::T.install! && B::F::D.install! && f.install! && B.install!,"Aether lab search hooks not bound")
    $game_system.encounter_disabled=true
    Input.singleton_class.prepend(J::DialogueInput)
    T.singleton_class.prepend(Dialogue)
    BattleCreationHelperMethods.singleton_class.prepend(Scene)
    self.witnesses=[]
    H.commands=0
    before=T::INV.inventory
    box=File.join(profile,phase+"-fence")
    Dir.mkdir(box)
    if phase=="aether_lab_search_v01"
      A.need(A.position==[6090,6,8] && T.state==[] && !T.door_access?(:to_b),"B2F door opened without its three guards")
      party=Marshal.dump($player.party)
      H.scene(box) do
        walk(:muk)
        weak=Pokemon.new(:ROWLET,1)
        AlolaPrimaryV01SeawardRescueProbe.prep(weak,:GROWL,weak:true)
        $player.party.replace([weak])
        H.move=:GROWL
        A.need(press(:muk)==:retry && T.state==[],"B2F defeat advanced the corridor")
        strong=Pokemon.new(:GARDEVOIR,96)
        strong.moves=[Pokemon::Move.new(:PSYCHIC),Pokemon::Move.new(:THUNDERBOLT),Pokemon::Move.new(:MOONBLAST)]
        $player.party.replace([strong])
        H.move=:MOONBLAST
        A.need(press(:muk)==:won,"Alolan Muk did not lose the real battle")
        walk(:magneton)
        A.need(press(:magneton)==:won && !T.door_access?(:to_b),"Lab B unlocked without Porygon2")
        walk(:porygon)
        A.need(press(:porygon)==:won && T.door_access?(:to_b) && !T.door_access?(:to_a),"B2F doors opened out of order")
        walk(:door_b)
        J::Y.action(3,8,[6090,33,8],[6090,36,38],8,timeout:160)
        walk(:duo)
        A.need(press(:duo)==:won && !$PokemonGlobal.partner,"Hau's temporary battle partnership leaked")
        walk(:cosmog)
        A.need(press(:cosmog)==:read && press(:cosmog)==:already_read && T.documents_found?,"Cosmog evidence not recorded")
        walk(:research)
        A.need(press(:research)==:read,"Ultra Beast records not found in Lab B")
        walk(:leave_b)
        J::Y.action(5,2,[6090,36,38],[6090,33,8],2,timeout:160)
        walk(:door_a)
        J::Y.action(2,8,[6090,15,8],[6090,11,37],8,timeout:160)
        walk(:restore)
        A.need(press(:restore)==:obtained,"Full Restore not available behind Lab A computer")
        walk(:leave_a)
        J::Y.action(4,2,[6090,11,37],[6090,15,8],2,timeout:160)
        walk(:lift)
        J::Y.action(1,8,[6090,4,8],[6089,19,6],2,timeout:160)
        $player.party.replace(Marshal.load(party))
      end
      A.need(witnesses==[:muk,:muk,:magneton,:porygon,:duo] &&
        T::INV.inventory==before.merge(FULLRESTORE:before.fetch(:FULLRESTORE,0)+1),"lab battles or item did not occur")
      mark=MARK
    elsif phase=="aether_lab_search_v01_cold"
      A.need(T.documents_found? && T.state.include?(:research) && T.state.include?(:restore) &&
        [7,8,9,10,11,14].all? { |id| $game_self_switches[[6090,id,"A"]] } &&
        T::INV.inventory==before && witnesses.empty?,"lab passage, evidence or wins did not survive reload")
      mark=COLD
    else
      raise "unknown Aether lab search phase"
    end
    A.need(A.position==[6089,19,6] && !$PokemonGlobal.partner && File.binread(slot)==old && Dir.empty?(box),
      "Aether Lab proof rewrote a prior save or stranded a partner")
    A.need(Game.save("File A",safe:true),"could not save completed Lab Search") if mark==MARK
    File.binwrite("Data/alola-home6027-#{phase}.txt",[nonce,mark,6089,6].join(","))
    puts mark
  end
end
