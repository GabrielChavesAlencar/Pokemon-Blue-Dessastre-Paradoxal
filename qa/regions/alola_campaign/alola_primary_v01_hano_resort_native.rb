# frozen_string_literal: true
require_relative "alola_primary_v01_charizard_glide_native"
require_relative "alola_primary_v01_hano_resort"

module AlolaPrimaryV01HanoResortProbe
  T=BlueAlolaV01HanoResort
  P=AlolaPrimaryV01CharizardGlideProbe
  A=P::A
  J=P::J
  H=P::H
  N=AlolaPrimaryV01LifeCorridorProbe::N
  MARK="ALOLA_PRIMARY_V01_HANO_FABA_NATIVE_OK"
  COLD="ALOLA_PRIMARY_V01_HANO_FABA_REOPEN_OK"
  module Dialogue
    def say(text); J.show_for_qa { super(text) }; end
  end
  def self.walk(tag)
    map={"heahea"=>6002,"resort"=>6054,"beach"=>6055,"lobby"=>6101}.fetch(tag.split("-").first)
    $player.autosave_steps=0
    File.readlines("Data/alola-primary-v01-hano-#{tag}.csv",chomp:true).each do |row|
      d,x,y=row.split(",").map { |v| Integer(v) }
      N.step(d,[map,x,y])
    end
  end
  def self.port(key)
    m,_,i,_,p,d,_,a=T::PORTS.fetch(key)
    J::Y.action(i,d,[m,*p],a[1,3],a[4],timeout:80)
  end
  def self.faba
    at=[6101,18,8]
    J::Y.action(2,8,at,at,8,timeout:140)
    T.outcome
  end
  def self.run(phase,nonce,saves,profile)
    AlolaPrimaryV01LillieProbe.ensure_stone_catalog
    A.need(BlueAlolaV01IkiGrandTrial.prepare_catalog! && BlueAlolaV01LushTotem.prepare_catalog!,
      "Hano missing Key Item catalog")
    slot=File.expand_path(SaveData.get_full_path("File A"))
    A.need(File.dirname(slot).casecmp?(saves) && Dir.children(saves)==[File.basename(slot)],"Hano save outside QA")
    old=File.binread(slot)
    data=SaveData.read_from_file(slot)
    A.need(SaveData.valid?(data),"Hano needs authentic Heahea after Akala")
    SaveData.mark_values_as_unloaded
    Game.load(data)
    AlolaIkiSeamSaveBoundary.install!
    $player.autosave_steps=0
    $game_system.encounter_disabled=true
    Input.singleton_class.prepend(J::DialogueInput)
    T.singleton_class.prepend(Dialogue)
    box=File.join(profile,phase+"-fence")
    Dir.mkdir(box)
    bag=T::O::INV.inventory
    A.need(T::O.hano_requested? && !$PokemonGlobal.surfing,"Hano authorization or vehicle wrong")
    if phase=="hano_resort_v01"
      A.need(A.position==[6002,47,22] && !T.invited?,"expected Heahea, not an Aether boarding save")
      H.scene(box) do
        walk("heahea-bridge")
        port(:into_resort)
        walk("resort-beach")
        port(:into_beach)
        walk("beach-sand")
        walk("beach-return")
        port(:out_beach)
        walk("resort-facade")
        port(:into_lobby)
        walk("lobby-faba")
        A.need(faba==:invited && T.invited? && faba==:already_invited,"Faba invitation duplicated or missing")
      end
      marker=MARK
    elsif phase=="hano_resort_v01_cold"
      A.need(A.position==[6101,18,8] && T.invited?,"Hano invitation did not survive reopen")
      H.scene(box) do
        walk("lobby-return")
        port(:out_lobby)
        port(:into_lobby)
        walk("lobby-faba")
        A.need(faba==:already_invited,"Faba repeated meeting")
      end
      marker=COLD
    else
      raise "unknown Hano phase"
    end
    A.need(A.position==[6101,18,8] && T.invited? && T::O::INV.inventory==bag &&
      File.binread(slot)==old && Dir.empty?(box) && !File.exist?("Data/Map6088.rxdata"),
      "Hano moved to an unmounted ferry or altered earlier save")
    A.need(Game.save("File A",safe:true),"could not save Hano visit") if marker==MARK
    File.binwrite("Data/alola-home6027-#{phase}.txt",[nonce,marker,6101,4].join(","))
    puts marker
  end
end
