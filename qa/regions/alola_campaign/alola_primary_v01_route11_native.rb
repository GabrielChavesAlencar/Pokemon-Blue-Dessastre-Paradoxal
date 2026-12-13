# frozen_string_literal: true
require_relative "alola_primary_v01_malie_guzma_native"
require_relative "alola_primary_v01_route11_wild"
module AlolaPrimaryV01Route11Probe
  T=BlueAlolaV01Route11
  W=BlueAlolaV01Route11Wild
  P=AlolaPrimaryV01MalieGuzmaProbe
  A=P::A
  J=P::J
  H=P::H
  N=P::N
  MARK="ALOLA_PRIMARY_V01_ROUTE11_TRAINERS_PICKUPS_NATIVE_OK"
  COLD="ALOLA_PRIMARY_V01_ROUTE11_TRAINERS_PICKUPS_REOPEN_OK"
  class << self
    attr_accessor :yes,:fought,:period
  end
  module Dialog
    def say(line); J.show_for_qa { super(line) }; end
    def ask(_); AlolaPrimaryV01Route11Probe.yes; end
  end
  module Clock
    def period; AlolaPrimaryV01Route11Probe.period; end
  end
  module Roster
    def start_core(npc,*)
      if T.active
        name,type,*team=T::TRAINERS.fetch(T.active)
        A.need(npc.trainer_type==type && npc.name==name &&
          npc.party.map { |p| [p.species,p.level,p.gender] }==team,"wrong Route 11 native roster")
        AlolaPrimaryV01Route11Probe.fought<<T.active
      end
      super
    end
  end
  module Arena
    def create_battle_scene
      s=super
      s.extend(H::SceneInput) if T.active
      s
    end
  end
  def self.walk(tag)
    $player.autosave_steps=0
    File.readlines("Data/alola-primary-v01-route11-#{tag}.csv",chomp:true).each do |row|
      m,d,x,y=row.split(",").map { |v| Integer(v) }
      N.step(d,[m,x,y])
    end
  end
  def self.port(key)
    m,_,i,_,at,dir,_,a=T::PORTS.fetch(key)
    J::Y.action(i,dir,[m,*at],a[1,3],a[4],timeout:90)
  end
  def self.act(key)
    i,_,at,d,*_=T::ACTORS.fetch(key)
    J::Y.action(i,d,[6020,*at],[6020,*at],d,timeout:200)
    T.outcome
  end
  def self.pick(id)
    _,_,at,d,_=T::ITEMS.fetch(id)
    J::Y.action(id,d,[6020,*at],[6020,*at],d,timeout:100)
  end
  def self.fields
    $game_system.encounter_disabled=false
    W::SOURCE.each do |time,rows|
      self.period=time
      A.need($PokemonEncounters.encounter_possible_here? && $PokemonEncounters.encounter_type==:Land,
        "approved Route 11 grass does not bind Land")
      census=180.times.map { $PokemonEncounters.choose_wild_pokemon(:Land) }
      A.need(census.all? { |sp,l| rows.map(&:first).include?(sp) && (26..29).cover?(l) } &&
        census.map(&:first).uniq.sort==rows.map(&:first).sort,"wrong Route 11 native ecology table")
    end
  ensure
    $game_system.encounter_disabled=true
  end
  def self.run(phase,nonce,saves,profile)
    AlolaPrimaryV01LillieProbe.ensure_stone_catalog
    A.need(BlueAlolaV01IkiGrandTrial.prepare_catalog! && BlueAlolaV01FirstNihilego.prepare_catalog! &&
      BlueAlolaV01SophoclesTrial.prepare_catalog! && T.prepare_catalog!,"Route 11 item library unavailable")
    slot=File.expand_path(SaveData.get_full_path("File A"))
    A.need(File.dirname(slot).casecmp?(saves) && Dir.children(saves)==[File.basename(slot)],"Route 11 save outside QA")
    old=File.binread(slot)
    doc=SaveData.read_from_file(slot)
    A.need(SaveData.valid?(doc),"Route 11 requires real Guzma victory")
    SaveData.mark_values_as_unloaded
    Game.load(doc)
    AlolaIkiSeamSaveBoundary.install!
    $player.autosave_steps=0
    $game_system.encounter_disabled=true
    Input.singleton_class.prepend(J::DialogueInput)
    T.singleton_class.prepend(Dialog)
    W.singleton_class.prepend(Clock)
    W.install!
    TrainerBattle.singleton_class.prepend(Roster)
    BattleCreationHelperMethods.singleton_class.prepend(Arena)
    self.yes=false
    self.fought=[]
    self.period=:day
    H.commands=0
    box=File.join(profile,phase+"-fence")
    Dir.mkdir(box)
    inv=T::INV.inventory
    if phase=="route11_v01"
      A.need(A.position==[6057,50,28] && T.state=={},"Route 11 missing authentic start")
      team=Marshal.dump($player.party)
      H.scene(box) do
        walk("garden-return")
        P::U.port(:out_garden)
        walk("city-south")
        port(:into_route)
        walk("route-guide")
        $player.party.first.hp=1
        A.need(act(:heal)==:declined && $player.party.first.hp==1,"guide healed despite declining")
        self.yes=true
        A.need(act(:heal)==:healed && $player.party.first.hp==$player.party.first.totalhp,"guide did not heal through native engine")
        walk("route-grass")
        fields
        walk("route-mushroom")
        pick(8)
        A.need($game_self_switches[[6020,8,"A"]] && $bag.quantity(:BIGMUSHROOM)==inv.fetch(:BIGMUSHROOM,0)+1,
          "Route 11 pickup did not go to the bag")
        force=[:TYPHLOSION,:ARCANINE].map do |sp|
          pk=Pokemon.new(sp,92)
          pk.moves=[Pokemon::Move.new(:FLAMETHROWER)]
          pk.heal
          pk
        end
        $player.party.replace(force)
        H.move=:FLAMETHROWER
        %i[siblings hayden alvaro clayton].each do |k|
          walk("route-#{k}")
          force.each(&:heal)
          A.need(act(k)==:won && act(k)==:already_won,"Route 11 trainer did not persist #{k}")
        end
        $player.party.replace(Marshal.load(team))
        walk("route-gate")
        A.need(act(:end_guide)==:sealed && !File.exist?("Data/Map6021.rxdata"),"Route 12 opened before binding")
      end
      A.need(T.state.keys.sort==%i[alvaro clayton hayden payback siblings].sort &&
        fought==%i[siblings hayden alvaro clayton],"wrong Route 11 native trainer itinerary")
      A.need(T::INV.inventory==inv.merge(:BIGMUSHROOM=>inv.fetch(:BIGMUSHROOM,0)+1,T::TM66=>[1,inv.fetch(T::TM66,0)].max),
        "Route 11 item award changed unrelated items")
      marker=MARK
    elsif phase=="route11_v01_cold"
      A.need(A.position==[6020,53,16] && T.state[:payback] && $game_self_switches[[6020,8,"A"]],"lost Route 11 receipts on restart")
      H.scene(box) do
        A.need(act(:end_guide)==:sealed,"Route 12 opened on cold boot")
        walk("route-return")
        port(:out_route)
        port(:into_route)
      end
      A.need(A.position==[6020,6,1] && T::INV.inventory==inv && fought.empty?,"Route 11 re-open altered items or map")
      marker=COLD
    else
      raise "unknown USUM Route 11 proof"
    end
    A.need(File.binread(slot)==old && Dir.empty?(box),"Route 11 altered saved profile outside proof")
    A.need(Game.save("File A",safe:true),"could not save Route 11") if marker==MARK
    File.binwrite("Data/alola-home6027-#{phase}.txt",[nonce,marker,6020,15].join(","))
    puts marker
  end
end
