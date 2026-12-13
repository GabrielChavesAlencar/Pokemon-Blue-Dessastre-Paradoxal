# frozen_string_literal: true
require_relative "alola_primary_v01_dimensional_lab_native"
require_relative "alola_primary_v01_diglett_route9"

module AlolaPrimaryV01DiglettRoute9Probe
  T=BlueAlolaV01DiglettRoute9
  P=AlolaPrimaryV01DimensionalLabProbe
  J=P::J
  A=P::A
  H=P::H
  N=P::N
  MARK="ALOLA_PRIMARY_V01_DIGLETT_HAU_DOUBLE_ROUTE9_NATIVE_OK"
  COLD="ALOLA_PRIMARY_V01_DIGLETT_HAU_DOUBLE_ROUTE9_REOPEN_OK"
  class << self
    attr_accessor :yes,:seen
  end
  module Dialogue
    def say(text); J.show_for_qa { super(text) }; end
    def ask; AlolaPrimaryV01DiglettRoute9Probe.yes; end
  end
  module Scene
    def create_battle_scene
      e=super
      if T.active?
        e.extend(H::SceneInput)
        e.extend(Metrics)
      end
      e
    end
  end
  module Metrics
    def pbStartBattle(b)
      party=b.pbParty(1).compact
      A.need(!b.singleBattle? && b.trainerBattle? && b.player.length==2 && b.opponent.length==2 &&
        b.player.last.name=="Hau" && b.player.last.trainer_type==T::HAU && b.player.last.party.length==4 &&
        party.map(&:species)==[:EKANS,:SALANDIT] && $PokemonGlobal.partner[3].map(&:species).take(3)==
          [:EEVEE,:PIKACHU,:NOIBAT],"Diglett did not create a native four-trainer double battle")
      AlolaPrimaryV01DiglettRoute9Probe.seen+=1
      super
    end
  end
  def self.walk(tag)
    id=tag=="city-tunnel" ? 6002 : 6050
    $player.autosave_steps=0
    File.readlines("Data/alola-primary-v01-diglett-#{tag}.csv",chomp:true).each do |row|
      d,x,y=row.split(",").map { |v| Integer(v) }
      N.step(d,[id,x,y])
    end
  end
  def self.port(key)
    m,_,i,_,s,d,_,a=T::PORTS.fetch(key)
    J::Y.action(i,d,[m,*s],a[1,3],a[4],timeout:80)
  end
  def self.press(key)
    m,_,i,_,s,d,*_=T::ACTORS.fetch(key)
    at=[m,*s]
    J::Y.action(i,d,at,at,d,timeout:165)
    T.outcome
  end
  def self.run(phase,nonce,saves,profile)
    AlolaPrimaryV01LillieProbe.ensure_stone_catalog
    A.need(BlueAlolaV01IkiGrandTrial.prepare_catalog! && T::P::M.prepare_catalog!,
      "Diglett needs previous story item catalog")
    slot=File.expand_path(SaveData.get_full_path("File A"))
    A.need(File.dirname(slot).casecmp?(saves) && Dir.children(saves)==[File.basename(slot)],"Diglett proof outside QA")
    old=File.binread(slot)
    data=SaveData.read_from_file(slot)
    A.need(SaveData.valid?(data),"Diglett needs valid Burnet visit save")
    SaveData.mark_values_as_unloaded
    Game.load(data)
    AlolaIkiSeamSaveBoundary.install!
    $player.autosave_steps=0
    $game_system.encounter_disabled=true
    Input.singleton_class.prepend(J::DialogueInput)
    T.singleton_class.prepend(Dialogue)
    BattleCreationHelperMethods.singleton_class.prepend(Scene)
    bag=T::INV.inventory
    self.yes=false
    self.seen=H.commands=0
    box=File.join(profile,phase+"-fence")
    Dir.mkdir(box)
    A.need(T::P.researched? && !$PokemonGlobal.partner,"Diglett trial started without Burnet or leaked a partner")
    if phase=="diglett_route9_v01"
      A.need(A.position==[6099,13,27] && T.state==T::EMPTY,"expected first departure from Dimensional Lab")
      party=Marshal.dump($player.party)
      H.scene(box) do
        P.walk("research-return")
        P.port(:lower)
        P.walk("lobby-return")
        P.port(:out_lab)
        walk("city-tunnel")
        port(:into_tunnel)
        walk("tunnel-olivia")
        A.need(press(:olivia)==:seen && press(:olivia)==:already_seen,"Olivia introduction replayed")
        walk("tunnel-skull")
        A.need(press(:skull)==:declined && !$PokemonGlobal.partner && !T.state[:skull],"declined battle stranded the party")
        strong=Pokemon.new(:ALAKAZAM,65)
        strong.moves=[Pokemon::Move.new(:PSYCHIC)]
        strong.heal
        $player.party.replace([strong])
        self.yes=true
        H.move=:PSYCHIC
        A.need(press(:skull)==:won && !$PokemonGlobal.partner,"native Skull double battle did not resolve")
        $player.party.replace(Marshal.load(party))
        A.need(press(:hau)==:given && press(:hau)==:already_given,"wrong Max Ether gift")
        walk("skull-exit")
        port(:into_nine)
        A.need(press(:looker)==:given && press(:looker)==:already_given,"wrong Thunder Stone gift")
      end
      wanted=bag.merge(MAXETHER:bag.fetch(:MAXETHER,0)+1,THUNDERSTONE:bag.fetch(:THUNDERSTONE,0)+1)
      A.need(T::INV.inventory==wanted && seen==1,"cave witnesses missing or items duplicated")
      marker=MARK
    elsif phase=="diglett_route9_v01_cold"
      A.need(A.position==[6018,34,3] && T.state.values.all? && !$PokemonGlobal.partner,"Diglett handoff did not survive reopen")
      H.scene(box) do
        port(:out_nine)
        port(:into_nine)
        A.need(press(:looker)==:already_given,"Looker reopened the gift")
      end
      A.need(T::INV.inventory==bag && seen.zero?,"cold cave route repeated past events")
      marker=COLD
    else
      raise "unknown Diglett proof"
    end
    A.need(A.position==[6018,34,3] && !$PokemonGlobal.partner && File.binread(slot)==old &&
      Dir.empty?(box) && !File.exist?("Data/Map6005.rxdata"),"Diglett altered earlier save or opened Konikoni")
    A.need(Game.save("File A",safe:true),"could not save safe Route 9 arrival") if marker==MARK
    File.binwrite("Data/alola-home6027-#{phase}.txt",[nonce,marker,6018,8].join(","))
    puts marker
  end
end
