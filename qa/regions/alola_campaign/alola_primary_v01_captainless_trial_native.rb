# frozen_string_literal: true
require_relative "alola_primary_v01_vast_poni_final_valley_native"
require_relative "alola_primary_v01_captainless_trial"
module AlolaPrimaryV01CaptainlessTrialProbe
  T=BlueAlolaV01CaptainlessTrial
  P=AlolaPrimaryV01VastPoniFinalValleyProbe
  A=P::A
  J=P::J
  H=P::H
  N=P::N
  MARK="ALOLA_PRIMARY_V01_CAPTAINLESS_DRAGONIUM_NATIVE_OK"
  COLD="ALOLA_PRIMARY_V01_CAPTAINLESS_DRAGONIUM_REOPEN_OK"
  class << self
    attr_accessor :yes,:full,:fights,:joined
  end
  module Dialogue
    def say(line); J.show_for_qa { super(line) }; end
    def ask(_); AlolaPrimaryV01CaptainlessTrialProbe.yes; end
  end
  module Bag
    def can_add?(id,*)
      return false if id==T::CRYSTAL && AlolaPrimaryV01CaptainlessTrialProbe.full
      super
    end
  end
  module Scene
    def create_battle_scene
      s=super
      if T::W.active? && T::W.tag.is_a?(Array) && T::W.tag[0]==:captainless
        s.extend(H::SceneInput)
        s.extend(Metrics)
      end
      s
    end
  end
  module Metrics
    def pbStartBattle(b)
      key=T::W.tag[1]; spec=key==:totem ? T::TOTEM : T::STARTERS.fetch(key)
      p=b.pbParty(1).first
      A.need(b.wildBattle? && [p.species,p.form,p.level,p.ability_id,p.moves.map(&:id),p.item_id]==spec.values_at(0,1,2,4,5,6),
        "Ancient Dragon trial native profile shifted")
      A.need(b.totemBattle==T::AURA && b.sosBattle,"Kommo-o lost its 5-stat aura or SOS") if key==:totem
      AlolaPrimaryV01CaptainlessTrialProbe.fights << key
      super
    end
    def pbSOSJoin(i)
      t=AlolaPrimaryV01CaptainlessTrialProbe
      foe=@battle.battlers[1]
      ally=@battle.battlers[i]
      want=T::ALLIES.fetch(t.joined.length)
      A.need(T::AURA.each_slice(2).all? { |id,v| foe.stages[id]==v } && @battle.disablePokeBalls &&
        [ally.species,ally.level,ally.ability_id]==want.values_at(:species,:level,:ability),
        "Kommo-o aura, no capture, or SOS roster differs")
      t.joined << ally.species
      super
    end
    def current_ally
      @battle.battlers.find { |p| p && p.index.odd? && p.index!=1 && !p.fainted? }
    end
    def pbChooseTarget(*args)
      return super unless T::W.tag==[:captainless,:totem]
      (current_ally || @battle.battlers[1]).index
    end
    def pbFightMenu(index,*)
      if T::W.tag==[:captainless,:totem]
        ally=current_ally
        foe=@battle.battlers[1]
        count=AlolaPrimaryV01CaptainlessTrialProbe.joined.size
        H.move=if ally
          ally.species==:SCIZOR ? :FLAMETHROWER : :MOONBLAST
        elsif count==0
          :SPLASH
        elsif count==1 && 3*foe.hp>=2*foe.totalhp
          :NATURESMADNESS
        else
          :MOONBLAST
        end
      end
      super
    end
  end
  def self.walk(tag)
    $player.autosave_steps=0
    File.readlines("Data/alola-primary-v01-captainless-#{tag}.csv",chomp:true).each do |line|
      d,x,y=line.split(",").map { |v| Integer(v) }
      N.step(d,[6109,x,y])
    end
  end
  def self.press(key)
    id,_,st,*_=T::ACTORS.fetch(key)
    at=[6109,*st]
    J::Y.action(id,8,at,at,8,timeout:255)
    T.outcome
  end
  def self.bump(key)
    i,xy,st,*_=T::ACTORS.fetch(key)
    e=$game_map.events.fetch(i)
    at=[6109,*st]
    A.need(A.position==at && [e.x,e.y]==xy && e.trigger==1 && !e.through,
      "Dragon trial wild event is not at the actual footstep")
    $game_player.turn_generic(8)
    A.need(!$game_player.passable?(*st,8),"Dragon trial wild could be passed without challenge")
    $game_player.move_generic(8,true)
    end_time=System.uptime+255
    stable=0
    loop do
      Graphics.update
      Input.update
      $scene.update
      A.need(System.uptime<end_time,"Dragon trial wild touch timed out")
      stable=A.position==at && !pbMapInterpreter.running? && !e.starting && !$game_player.moving? ? stable+1 : 0
      break if stable>=3
    end
    T.outcome
  end
  def self.run(phase,nonce,saves,profile)
    AlolaPrimaryV01LillieProbe.ensure_stone_catalog
    A.need(BlueAlolaV01IkiGrandTrial.prepare_catalog! && BlueAlolaV01FirstNihilego.prepare_catalog! &&
      BlueAlolaV01SophoclesTrial.prepare_catalog! && T::V::T::C::E::M::B::C::F.prepare_catalog! &&
      T::V::T::C::E::G::F.prepare_catalog!,"Dragon trial or earlier item catalog not available")
    slot=File.expand_path(SaveData.get_full_path("File A"))
    A.need(File.dirname(slot).casecmp?(saves) && Dir.children(saves)==[File.basename(slot)],"Dragon trial save outside QA")
    old=File.binread(slot)
    doc=SaveData.read_from_file(slot)
    A.need(SaveData.valid?(doc),"trial requires the authentic valley fighters")
    SaveData.mark_values_as_unloaded
    Game.load(doc)
    AlolaIkiSeamSaveBoundary.install!
    $game_system.encounter_disabled=true
    Input.singleton_class.prepend(J::DialogueInput)
    T.singleton_class.prepend(Dialogue)
    T::W.install!
    BattleCreationHelperMethods.singleton_class.prepend(Scene)
    $bag.singleton_class.prepend(Bag)
    self.yes=self.full=false
    self.fights=[]
    self.joined=[]
    H.commands=0
    inv=T::INV.inventory
    box=File.join(profile,phase+"-fence")
    Dir.mkdir(box)
    if phase=="captainless_trial_v01"
      A.need(A.position==[6079,43,6] && T.state==0,"Dragon trial started without tablet")
      party=Marshal.dump($player.party)
      H.scene(box) do
        J::Y.action(15,8,[6079,43,6],[6109,14,78],8,timeout:170)
        walk(:tablet)
        A.need(press(:tablet)==:declined && T.state==0,"Declining the trial still activated it")
        self.yes=true
        A.need(press(:tablet)==:started && T.state==1,"Tablet did not record the actual trial")
        walk(:jangmo)
        weak=Pokemon.new(:ROWLET,1)
        AlolaPrimaryV01SeawardRescueProbe.prep(weak,:GROWL,weak:true)
        $player.party.replace([weak])
        H.move=:GROWL
        A.need(bump(:jangmo)==:retry && T.state==1,"Dragon trial defeat bypassed Jangmo-o")
        good=Pokemon.new(:MEWTWO,96)
        good.moves=%i[SPLASH MOONBLAST FLAMETHROWER NATURESMADNESS].map { |id| Pokemon::Move.new(id) }
        $player.party.replace([good])
        H.move=:MOONBLAST
        A.need(bump(:jangmo)==:won && T.state==2,"Jangmo-o ambush did not finish through native battle")
        walk(:hakamo)
        A.need(bump(:hakamo)==:won && T.state==3,"Hakamo-o ambush did not finish")
        walk(:pedestal)
        good.heal
        A.need(press(:pedestal)==:won && !T.altar_ready? && T.state==4,"Kommo-o win skipped crystal")
        $player.party.replace(Marshal.load(party))
        self.full=true
        A.need(press(:pedestal)==:bag_full && T::INV.inventory==inv && !T.altar_ready?,
          "full bag lost Dragonium Z or opened the altar early")
        self.full=false
        A.need(press(:pedestal)==:awarded && press(:pedestal)==:already_awarded && T.altar_ready?,
          "Dragonium Z did not unlock the altar only once")
        walk(:end)
      end
      A.need(fights==[:jangmo,:jangmo,:hakamo,:totem] && joined==[:NOIVERN,:SCIZOR] &&
        T::INV.inventory==inv.merge(T::CRYSTAL=>1),"trial native fights, SOS ordering, or item differed")
      mark=MARK
    elsif phase=="captainless_trial_v01_cold"
      A.need(T.altar_ready? && !$PokemonGlobal.partner && fights.empty? && T::INV.inventory==inv,
        "Dragonium Z or Captainless Trial did not persist")
      mark=COLD
    else
      raise "unknown Captainless Trial phase"
    end
    A.need(A.position==[6109,14,56] && File.binread(slot)==old && Dir.empty?(box),"Dragon trial modified older save")
    A.need(Game.save("File A",safe:true),"could not save Dragonium checkpoint") if mark==MARK
    File.binwrite("Data/alola-home6027-#{phase}.txt",[nonce,mark,6109,10].join(","))
    puts mark
  ensure
    self.full=false
  end
end
