# frozen_string_literal: true
require_relative "alola_primary_v01_sharpedo_native"
require_relative "alola_primary_v01_po_town_corridor_wild"
module AlolaPrimaryV01PoTownCorridorProbe
  T=BlueAlolaV01PoTownCorridor
  W=BlueAlolaV01PoCorridorWild
  P=AlolaPrimaryV01SharpedoProbe
  A=P::A
  J=P::J
  H=P::H
  N=P::N
  MARK="ALOLA_PRIMARY_V01_FABA_MEADOW_ROUTE17_NATIVE_OK"
  COLD="ALOLA_PRIMARY_V01_FABA_MEADOW_ROUTE17_REOPEN_OK"
  class << self
    attr_accessor :period,:lines
  end
  module Dialogue
    def say(line); AlolaPrimaryV01PoTownCorridorProbe.lines<<line; end
  end
  module Clock
    def period; AlolaPrimaryV01PoTownCorridorProbe.period; end
  end
  def self.walk(tag)
    $player.autosave_steps=0
    File.readlines("Data/alola-primary-v01-po-corridor-#{tag}.csv",chomp:true).each do |line|
      m,d,x,y=line.split(",").map { |v| Integer(v) }
      N.step(d,[m,x,y])
    end
  end
  def self.port(key)
    m,_,i,_,at,d,_,dst=T::PORTS.fetch(key)
    J::Y.action(i,d,[m,*at],dst[1,3],dst[4],timeout:115)
  end
  def self.faba
    at=[6068,17,37]
    J::Y.action(3,8,at,at,8,timeout:100)
    T.outcome
  end
  def self.gate
    at=[6026,25,6]
    J::Y.action(2,8,at,at,8,timeout:110)
    T.outcome
  end
  def self.watch_flowers
    $game_system.encounter_disabled=false
    [:day,:night].each do |t|
      self.period=t
      src=W::READ[:meadow][t]+W::COMMON+[W::VARIANT.fetch(BlueAlolaV01MeadowPath.state["edition"])]
      A.need($PokemonEncounters.encounter_type==:Land,"approved red flowers did not use native encounter table")
      valid=src.map { |r| r[0,2] }
      samples=115.times.map do
        id,lv=$PokemonEncounters.choose_wild_pokemon(:Land)
        row=GameData::Species.get(id)
        [row.species,row.form,lv]
      end
      A.need(samples.all? { |sp,f,lv| valid.include?([sp,f]) && (33..36).cover?(lv) } &&
        samples.map { |sp,f,_| [sp,f] }.uniq.sort==valid.sort,"wrong meadow time/edition fauna")
    end
  ensure
    $game_system.encounter_disabled=true
  end
  def self.run(phase,nonce,saves,profile)
    AlolaPrimaryV01LillieProbe.ensure_stone_catalog
    A.need(BlueAlolaV01IkiGrandTrial.prepare_catalog! && BlueAlolaV01FirstNihilego.prepare_catalog! &&
      BlueAlolaV01SophoclesTrial.prepare_catalog!,"Po corridor inherited catalog unavailable")
    slot=File.expand_path(SaveData.get_full_path("File A"))
    A.need(File.dirname(slot).casecmp?(saves) && Dir.children(saves)==[File.basename(slot)],"Meadow save outside QA")
    old=File.binread(slot)
    doc=SaveData.read_from_file(slot)
    A.need(SaveData.valid?(doc),"Meadow needs the genuine Route 16 and Sharpedo receipt")
    SaveData.mark_values_as_unloaded
    Game.load(doc)
    AlolaIkiSeamSaveBoundary.install!
    A.need(T.install! && T.ready?,"Meadow did not inherit Po Town request or Sharpedo receipt")
    $game_system.encounter_disabled=true
    Input.singleton_class.prepend(J::DialogueInput)
    T.singleton_class.prepend(Dialogue)
    W.singleton_class.prepend(Clock)
    W.install!
    self.lines=[]
    self.period=:day
    inv=T::INV.inventory
    box=File.join(profile,phase+"-fence")
    Dir.mkdir(box)
    if phase=="po_corridor_v01"
      A.need(A.position==[6025,11,1] && !T.faba_seen?,"Faba spoke before reaching the meadow")
      H.scene(box) do
        port(:into_meadow)
        walk("meadow-faba")
        A.need(T.faba_seen? && lines.map { |s| s.split(":").first }==%w[Faba Faba] &&
          faba==:already_warned,"Faba warning not owned by the meadow")
        walk("meadow-item")
        watch_flowers
        at=[6068,33,27]
        J.show_for_qa { J::Y.action(4,8,at,at,8,timeout:105) }
        A.need($game_self_switches[[6068,4,"A"]],"Repeat Ball pickup did not set its receipt")
        walk("meadow-north")
        port(:into_seventeen)
        walk("road-police")
        at=[6026,8,30]
        J::Y.action(3,8,at,at,8,timeout:100)
        A.need(T.outcome==:station,"visible police post lost at Route 17")
        walk("road-gate")
        A.need(gate==:sealed,"Po Town opened before its guards")
      end
      A.need(A.position==[6026,25,6] && T::INV.inventory==inv.merge(:REPEATBALL=>inv.fetch(:REPEATBALL,0)+1),
        "corridor did not save at the authentic Po Town approach")
      marker=MARK
    elsif phase=="po_corridor_v01_cold"
      A.need(A.position==[6026,25,6] && T.faba_seen?,"Faba or Route 17 approach not persisted")
      H.scene(box) do
        walk("road-return")
        port(:out_seventeen)
        walk("meadow-return")
        port(:out_meadow)
        port(:into_meadow)
        walk("meadow-faba")
        A.need(faba==:already_warned && lines.empty?,"Faba repeated after save reload")
      end
      A.need(T::INV.inventory==inv,"corridor reread regenerated an item")
      marker=COLD
    else
      raise "unknown meadow phase"
    end
    A.need(!File.exist?("Data/Map6008.rxdata") && !File.exist?("Data/Map6069.rxdata") &&
      File.binread(slot)==old && Dir.empty?(box),"Meadow opened an unmapped branch or rewrote predecessor")
    A.need(Game.save("File A",safe:true),"could not save Route 17 approach") if marker==MARK
    File.binwrite("Data/alola-home6027-#{phase}.txt",[nonce,marker,6026,3].join(","))
    puts marker
  end
end
