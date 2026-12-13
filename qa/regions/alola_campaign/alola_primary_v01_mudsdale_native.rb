# frozen_string_literal: true
require_relative "alola_primary_v01_route11_native"
require_relative "alola_primary_v01_mudsdale"

module AlolaPrimaryV01MudsdaleProbe
  T=BlueAlolaV01MudsdaleTrail
  P=AlolaPrimaryV01Route11Probe
  A=P::A
  J=P::J
  H=P::H
  N=P::N
  MARK="ALOLA_PRIMARY_V01_ROUTE12_HAPU_GALLOP_NATIVE_OK"
  COLD="ALOLA_PRIMARY_V01_ROUTE12_HAPU_GALLOP_REOPEN_OK"
  module Dialogue
    def say(line); J.show_for_qa { super(line) }; end
  end
  def self.walk(tag)
    $player.autosave_steps=0
    File.readlines("Data/alola-primary-v01-mudsdale-#{tag}.csv",chomp:true).each do |row|
      m,d,x,y=row.split(",").map { |v| Integer(v) }
      N.step(d,[m,x,y])
    end
  end
  def self.port(key)
    m,_,i,_,at,d,_,dst=T::PORTS.fetch(key)
    J::Y.action(i,d,[m,*at],dst[1,3],dst[4],timeout:100)
  end
  def self.hapu
    at=[6021,2,2]
    J::Y.action(2,6,at,at,6,timeout:115)
    T.outcome
  end
  def self.pager; ItemHandlers.triggerUseInField(T::T::PAGER); end
  def self.run(phase,nonce,saves,profile)
    AlolaPrimaryV01LillieProbe.ensure_stone_catalog
    A.need(BlueAlolaV01IkiGrandTrial.prepare_catalog! && BlueAlolaV01FirstNihilego.prepare_catalog! &&
      BlueAlolaV01SophoclesTrial.prepare_catalog! && T::E.prepare_catalog!,"Mudsdale items not registered")
    slot=File.expand_path(SaveData.get_full_path("File A"))
    A.need(File.dirname(slot).casecmp?(saves) && Dir.children(saves)==[File.basename(slot)],"Mudsdale save outside QA")
    old=File.binread(slot)
    doc=SaveData.read_from_file(slot)
    A.need(SaveData.valid?(doc),"Mudsdale needs authentic Route 11 progress")
    SaveData.mark_values_as_unloaded
    Game.load(doc)
    AlolaIkiSeamSaveBoundary.install!
    $player.autosave_steps=0
    $game_system.encounter_disabled=true
    Input.singleton_class.prepend(J::DialogueInput)
    T.singleton_class.prepend(Dialogue)
    T::E.singleton_class.prepend(P::Dialog)
    A.need(T.install! && T.route12_ready? && !T.mounted?,"Route 12 system did not bind exact Ride Pager or Electrium Z")
    inv=T::E::INV.inventory
    box=File.join(profile,phase+"-fence")
    Dir.mkdir(box)
    if phase=="mudsdale_v01"
      A.need(A.position==[6020,53,16] && T::E.state[:payback] && !T.licensed?,"Route 12 did not inherit Route 11")
      H.scene(box) do
        A.need(P.act(:end_guide)==:ready,"Electrium Z did not open guide's gate")
        walk("eleven-exit")
        port(:into_twelve)
        A.need(pager!=1 && !T.mounted?,"Ride Pager registered Mudsdale before Hapu")
        walk("twelve-hapu")
        A.need(hapu==:licensed && hapu==:already_given && T.licensed?,"Hapu failed to register Mudsdale once")
        walk("twelve-before")
        A.need(!$game_player.passable?(19,15,2) && A.position==[6021,19,15],"player could walk through Mudsdale cut")
        A.need(pager==1 && T.mounted? && !$PokemonGlobal.bicycle &&
          $game_player.character_name==T::MOUNT && $game_player.passable?(19,15,2),"Ride Pager did not open owned passage")
        walk("twelve-cross")
        walk("twelve-lower")
        A.need(pager==1 && !T.mounted?,"Ride Pager did not dismount on approved lower floor")
      end
      A.need(A.position==[6021,10,47] && T.licensed?,"did not reach lower Route 12")
      marker=MARK
    elsif phase=="mudsdale_v01_cold"
      A.need(A.position==[6021,10,47] && T.licensed? && !T.mounted?,"Ride Pager license lost or mount incorrectly serialized")
      H.scene(box) do
        A.need(pager==1 && T.mounted?,"Mudsdale did not return after restarting")
        walk("twelve-reverse")
        walk("twelve-return")
        port(:out_twelve)
        A.need(!T.mounted? && $game_player.character_name!=T::MOUNT,"riding leaked into Route 11")
        port(:into_twelve)
      end
      A.need(A.position==[6021,1,2] && T.licensed? && !T.mounted?,"Route 12 return route did not persist")
      marker=COLD
    else
      raise "unknown Mudsdale proof"
    end
    A.need(T::E::INV.inventory==inv && !File.exist?("Data/Map6022.rxdata") &&
      File.binread(slot)==old && Dir.empty?(box),"Mudsdale opened unmounted Route 13 or touched prior save")
    A.need(Game.save("File A",safe:true),"could not save Mudsdale checkpoint") if marker==MARK
    File.binwrite("Data/alola-home6027-#{phase}.txt",[nonce,marker,6021,2].join(","))
    puts marker
  end
end
