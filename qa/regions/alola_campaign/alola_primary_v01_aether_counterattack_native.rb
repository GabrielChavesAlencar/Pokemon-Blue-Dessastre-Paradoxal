# frozen_string_literal: true
require_relative "alola_primary_v01_aether_lab_search_native"
require_relative "alola_primary_v01_aether_counterattack"
module AlolaPrimaryV01AetherCounterattackProbe
  T=BlueAlolaV01AetherCounterattack
  P=AlolaPrimaryV01AetherLabSearchProbe
  A=P::A
  J=P::J
  H=P::H
  N=P::N
  MARK="ALOLA_PRIMARY_V01_AETHER_1F_COUNTERATTACK_NATIVE_OK"
  COLD="ALOLA_PRIMARY_V01_AETHER_1F_COUNTERATTACK_REOPEN_OK"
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
      ally={hau:["Hau",:RAICHU,42],gladion:["Gladion",:TYPENULL,44],faba:["Hau",:RAICHU,43]}.fetch(key)
      partner=b.player.last
      lead=partner && partner.party.first
      enemies=b.pbParty(1).compact.map { |p| [p.species,p.level] }
      wanted={
        hau:[[:ANORITH,41],[:LILEEP,41]],
        gladion:[[:MAGMAR,42],[:HOUNDOOM,42],[:ELECTABUZZ,42],[:MANECTRIC,42]],
        faba:[[:CLAYDOL,44],[:BRUXISH,44],[:HYPNO,45],[:LEDIAN,42],[:PUPITAR,42]]
      }.fetch(key)
      A.need(!b.singleBattle? && b.trainerBattle? && b.player.size==2 && b.opponent.size==2 &&
        lead && [partner.name,lead.species,lead.level]==ally && enemies==wanted,
        "Aether 1F lost its actual two trainers or the canonical ally")
      AlolaPrimaryV01AetherCounterattackProbe.witnesses << key
      super
    end
  end
  def self.walk(tag)
    $player.autosave_steps=0
    File.readlines("Data/alola-primary-v01-aether-counterattack-#{tag}.csv",chomp:true).each do |row|
      d,x,y=row.split(",").map { |v| Integer(v) }
      N.step(d,[6089,x,y])
    end
  end
  def self.press(key)
    i,_,stand,*rest=(key==:wicke ? [4,nil,[19,14]] : T::ACTORS.fetch(key))
    at=[6089,*stand]
    J::Y.action(i,8,at,at,8,timeout:255)
    T.outcome
  end
  def self.run(phase,nonce,saves,profile)
    AlolaPrimaryV01LillieProbe.ensure_stone_catalog
    A.need(BlueAlolaV01IkiGrandTrial.prepare_catalog! && BlueAlolaV01FirstNihilego.prepare_catalog! &&
      BlueAlolaV01SophoclesTrial.prepare_catalog! && T::F.prepare_catalog!,"Aether retaliation catalog unavailable")
    slot=File.expand_path(SaveData.get_full_path("File A"))
    A.need(File.dirname(slot).casecmp?(saves) && Dir.children(saves)==[File.basename(slot)],"Aether 1F save outside QA")
    old=File.binread(slot)
    doc=SaveData.read_from_file(slot)
    A.need(SaveData.valid?(doc),"Aether 1F needs genuine lab search and return")
    SaveData.mark_values_as_unloaded
    Game.load(doc)
    AlolaIkiSeamSaveBoundary.install!
    A.need(T::F::D::T.install! && T::F::D.install! && T::F.install! && T::B.install! && T.install!,
      "Aether 1F actor hooks not installed")
    $game_system.encounter_disabled=true
    Input.singleton_class.prepend(J::DialogueInput)
    T.singleton_class.prepend(Dialogue)
    BattleCreationHelperMethods.singleton_class.prepend(Scene)
    self.witnesses=[]
    H.commands=0
    inv=T::S::INV.inventory
    box=File.join(profile,phase+"-fence")
    Dir.mkdir(box)
    if phase=="aether_counterattack_v01"
      A.need(A.position==[6089,19,6] && T.state==[] && !T.secured?,"Aether courtyard opened before the 1F fights")
      party=Marshal.dump($player.party)
      H.scene(box) do
        walk("hau")
        good=Pokemon.new(:GARDEVOIR,98)
        good.moves=[Pokemon::Move.new(:MOONBLAST)]
        $player.party.replace([good])
        H.move=:MOONBLAST
        A.need(press(:hau)==:won && !$PokemonGlobal.partner && !T.secured?,"Aether 1F first wave not registered")
        walk("wicke")
        good.hp=1
        good.status=:POISON
        good.moves[0].pp=1
        A.need(press(:wicke)==:healed && good.hp==good.totalhp && good.status==:NONE &&
          good.moves[0].pp==good.moves[0].total_pp && press(:wicke)==:already_healed,"Wicke's heal failed or repeated")
        walk("gladion")
        A.need(press(:gladion)==:won && !$PokemonGlobal.partner && !T.secured?,"Gladion's second wave not registered")
        walk("faba")
        good.heal
        A.need(press(:faba)==:won && !$PokemonGlobal.partner && T.secured?,"Faba did not free the northern yard")
        walk("north")
        $player.party.replace(Marshal.load(party))
      end
      A.need(witnesses==[:hau,:gladion,:faba] && T::S::INV.inventory==inv,"Aether 1F waves or inventory shifted")
      mark=MARK
    elsif phase=="aether_counterattack_v01_cold"
      A.need(T.secured? && T.state==T::ORDER && !$PokemonGlobal.partner && witnesses.empty?,
        "1F fights, Wicke or clearance replayed after reopening")
      mark=COLD
    else
      raise "unknown Aether 1F counterattack phase"
    end
    A.need(A.position==[6089,23,3] && File.binread(slot)==old && Dir.empty?(box),"1F proof rewrote a previous save")
    A.need(Game.save("File A",safe:true),"could not save 1F victory") if mark==MARK
    File.binwrite("Data/alola-home6027-#{phase}.txt",[nonce,mark,6089,12].join(","))
    puts mark
  end
end
