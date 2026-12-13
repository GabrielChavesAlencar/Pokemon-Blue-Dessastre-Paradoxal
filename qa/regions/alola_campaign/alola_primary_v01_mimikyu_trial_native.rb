# frozen_string_literal: true
require_relative "alola_primary_v01_megamart_trial_native"
require_relative "alola_primary_v01_megamart_wild"
module AlolaPrimaryV01MimikyuProbe
  T=BlueAlolaV01MimikyuTrial
  W=BlueAlolaV01MegamartWild
  P=AlolaPrimaryV01MegamartTrialProbe
  A=P::A
  J=P::J
  H=P::H
  N=P::N
  MARK="ALOLA_PRIMARY_V01_MIMIKYU_GHOSTIUM_NATIVE_OK"
  COLD="ALOLA_PRIMARY_V01_MIMIKYU_GHOSTIUM_REOPEN_OK"
  class << self
    attr_accessor :yes,:full,:fights,:joined
  end
  module Dialogue
    def say(line); J.show_for_qa { super(line) }; end
    def ask(_line); AlolaPrimaryV01MimikyuProbe.yes; end
  end
  module FullBag
    def can_add?(item,*)
      return false if item==T::BALL && AlolaPrimaryV01MimikyuProbe.full
      super
    end
  end
  module Scene
    def create_battle_scene
      s=super
      if T::W.active? && T::W.tag==[:mimikyu,:totem]
        s.extend(H::SceneInput)
        s.extend(Metrics)
      end
      s
    end
  end
  module Metrics
    def pbStartBattle(b)
      mon=b.pbParty(1).first
      A.need([mon.species,mon.form,mon.level,mon.gender,mon.ability_id,mon.item_id]==T::TOTEM.values_at(0,1,2,3,4,6) &&
        b.totemBattle==T::AURA && b.sosBattle,"Mimikyu native Totem profile differs")
      AlolaPrimaryV01MimikyuProbe.fights+=1
      super
    end
    def pbSOSJoin(i)
      q=AlolaPrimaryV01MimikyuProbe
      m=@battle.battlers[1]
      ally=@battle.battlers[i]
      A.need(T::AURA.each_slice(2).all? { |id,v| m.stages[id]==v } && @battle.disablePokeBalls,
        "Totem aura or capture lock missing")
      want=T::ALLIES.fetch(q.joined.length)
      A.need([ally.species,ally.level,ally.ability_id]==want.values_at(:species,:level,:ability) &&
        (!want.key?(:gender) || ally.pokemon.gender==want[:gender]),"Megamart SOS roster differs")
      q.joined<<ally.species
      super
    end
    def target_ally
      @battle.battlers.find { |b| b && b.index.odd? && b.index!=1 && !b.fainted? }
    end
    def pbChooseTarget(*); (target_ally || @battle.battlers[1]).index; end
    def pbFightMenu(index,*)
      foe=@battle.battlers[1]
      joined=AlolaPrimaryV01MimikyuProbe.joined
      H.move=if target_ally
        :SHADOWBALL
      elsif joined.empty?
        :THIEF
      elsif joined.length==1 && 3*foe.hp>=2*foe.totalhp
        :NATURESMADNESS
      else
        :IRONHEAD
      end
      super
    end
  end
  def self.walk(k)
    $player.autosave_steps=0
    File.readlines("Data/alola-primary-v01-mimikyu-#{k}.csv",chomp:true).each do |row|
      d,x,y=row.split(",").map { |v| Integer(v) }
      N.step(d,[6066,x,y])
    end
  end
  def self.totem(win)
    at=[6104,17,35]
    J::Y.action(8,2,at,win ? [6066,28,18] : at,2,timeout:290)
    T::P.outcome
  end
  def self.acerola
    at=[6066,30,18]
    J::Y.action(3,8,at,at,8,timeout:155)
    T.outcome
  end
  def self.run(phase,nonce,saves,profile)
    AlolaPrimaryV01LillieProbe.ensure_stone_catalog
    A.need(BlueAlolaV01IkiGrandTrial.prepare_catalog! && BlueAlolaV01FirstNihilego.prepare_catalog! &&
      BlueAlolaV01SophoclesTrial.prepare_catalog!,"Mimikyu item catalogs unavailable")
    slot=File.expand_path(SaveData.get_full_path("File A"))
    A.need(File.dirname(slot).casecmp?(saves) && Dir.children(saves)==[File.basename(slot)],"Toltem save outside QA")
    old=File.binread(slot)
    doc=SaveData.read_from_file(slot)
    A.need(SaveData.valid?(doc),"Mimikyu needs authentic photos and false Acerola")
    SaveData.mark_values_as_unloaded
    Game.load(doc)
    AlolaIkiSeamSaveBoundary.install!
    $game_system.encounter_disabled=true
    Input.singleton_class.prepend(J::DialogueInput)
    T.singleton_class.prepend(Dialogue)
    T::W.install!
    W.install!
    BattleCreationHelperMethods.singleton_class.prepend(Scene)
    $bag.singleton_class.prepend(FullBag)
    self.yes=self.full=false
    self.joined=[]
    self.fights=H.commands=0
    inv=T::INV.inventory
    box=File.join(profile,phase+"-fence")
    Dir.mkdir(box)
    if phase=="mimikyu_v01"
      A.need(A.position==[6104,17,35] && T.state==0 && !T.can_open_haina?,"Mimikyu phase started too early")
      party=Marshal.dump($player.party)
      H.scene(box) do
        A.need(totem(false)==:declined && fights.zero?,"declining camera triggered a battle")
        self.yes=true
        pk=Pokemon.new(:METAGROSS,83)
        pk.moves=%i[THIEF SHADOWBALL NATURESMADNESS IRONHEAD].map { |i| Pokemon::Move.new(i) }
        pk.heal
        $player.party.replace([pk])
        A.need(totem(true)==:won && T.state==1 && !T.can_open_haina?,"native Mimikyu win did not return to Acerola")
        $player.party.replace(Marshal.load(party))
        walk("acerola")
        self.full=true
        A.need(acerola==:balls_pending && T.cleared? && T.can_open_haina? &&
          $bag.quantity(T::BALL)==inv.fetch(T::BALL,0),"deferred Dusk Balls blocked Ghostium progression")
        self.full=false
        A.need(acerola==:awarded && acerola==:already_awarded,"Acerola reward repeated or missing")
      end
      want=inv.merge(T::CRYSTAL=>[1,inv.fetch(T::CRYSTAL,0)].max,T::BALL=>inv.fetch(T::BALL,0)+10)
      A.need(fights==1 && joined==%i[BANETTE JELLICENT] && T::INV.inventory==want,"Totem and both native allies or prizes were incorrect")
      marker=MARK
    elsif phase=="mimikyu_v01_cold"
      A.need(A.position==[6066,30,18] && T.state==3 && T.can_open_haina?,"Mimikyu prize not persisted")
      H.scene(box) do
        A.need(acerola==:already_awarded,"Ghostium reward repeated")
        walk("door")
        P.port(:into_aisles)
        P.walk("conveyor")
        $game_system.encounter_disabled=false
        A.need($PokemonEncounters.encounter_type==:Cave,"Megamart regular encounters unavailable after trial")
        valid=W::SOURCE.map(&:first)
        census=180.times.map { $PokemonEncounters.choose_wild_pokemon(:Cave) }
        A.need(census.all? { |sp,lv| valid.include?(sp) && (31..34).cover?(lv) } &&
          census.map(&:first).uniq.sort==valid.sort,"Megamart post-trial ecology differs")
        $game_system.encounter_disabled=true
      end
      A.need(fights.zero? && T::INV.inventory==inv,"old trial or prize replayed")
      marker=COLD
    else
      raise "unknown Mimikyu phase"
    end
    A.need(!File.exist?("Data/Map6064.rxdata") && File.binread(slot)==old && Dir.empty?(box),"Mimikyu mounted an unproved Haina route or changed prior profile")
    A.need(Game.save("File A",safe:true),"could not save Mimikyu trial") if marker==MARK
    File.binwrite("Data/alola-home6027-#{phase}.txt",[nonce,marker,6066,3].join(","))
    puts marker
  ensure
    self.full=false
  end
end
