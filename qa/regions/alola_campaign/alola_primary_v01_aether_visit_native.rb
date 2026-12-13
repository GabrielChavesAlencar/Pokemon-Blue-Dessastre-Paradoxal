# frozen_string_literal: true
require_relative "alola_primary_v01_hano_resort_native"
require_relative "alola_primary_v01_aether_visit"
module AlolaPrimaryV01AetherVisitProbe
  T=BlueAlolaV01AetherVisit
  P=AlolaPrimaryV01HanoResortProbe
  A=P::A
  J=P::J
  H=P::H
  N=P::N
  MARK="ALOLA_PRIMARY_V01_AETHER_FIRST_VISIT_NATIVE_OK"
  COLD="ALOLA_PRIMARY_V01_AETHER_FIRST_VISIT_REOPEN_OK"
  class << self
    attr_accessor :yes
  end
  module Dialogue
    def say(text); J.show_for_qa { super(text) }; end
    def ask; AlolaPrimaryV01AetherVisitProbe.yes; end
  end
  def self.walk(tag)
    m=tag.start_with?("dock") ? 6088 : 6089
    $player.autosave_steps=0
    File.readlines("Data/alola-primary-v01-aether-first-#{tag}.csv",chomp:true).each do |row|
      d,x,y=row.split(",").map { |v| Integer(v) }
      N.step(d,[m,x,y])
    end
  end
  def self.board(moves)
    J::Y.action(2,8,[6101,18,8],moves ? [6088,31,19] : [6101,18,8],8,timeout:145)
    T::P.outcome
  end
  def self.press(key)
    m,_,i,_,p,d,*_=T::NPCS.fetch(key)
    at=[m,*p]
    J::Y.action(i,d,at,at,d,timeout:100)
    T.outcome
  end
  def self.port(key)
    m,_,i,_,p,d,_,data,_=T::PORTS.fetch(key)
    J::Y.action(i,d,[m,*p],data[1,3],data[4],timeout:90)
  end
  def self.run(phase,nonce,saves,profile)
    AlolaPrimaryV01LillieProbe.ensure_stone_catalog
    A.need(BlueAlolaV01IkiGrandTrial.prepare_catalog! && BlueAlolaV01LushTotem.prepare_catalog!,"Aether catalog")
    slot=File.expand_path(SaveData.get_full_path("File A"))
    A.need(File.dirname(slot).casecmp?(saves) && Dir.children(saves)==[File.basename(slot)],"Aether outside QA save")
    old=File.binread(slot)
    data=SaveData.read_from_file(slot)
    A.need(SaveData.valid?(data),"Aether needs authentic Hano invitation")
    SaveData.mark_values_as_unloaded
    Game.load(data)
    AlolaIkiSeamSaveBoundary.install!
    $player.autosave_steps=0
    $game_system.encounter_disabled=true
    Input.singleton_class.prepend(J::DialogueInput)
    T.singleton_class.prepend(Dialogue)
    bag=T::P::O::INV.inventory
    box=File.join(profile,phase+"-fence")
    Dir.mkdir(box)
    if phase=="aether_visit_v01"
      A.need(A.position==[6101,18,8] && T.state==0,"wanted first Hano boarding")
      H.scene(box) do
        self.yes=false
        A.need(board(false)==:declined && T.state==0,"refused ferry moved player")
        self.yes=true
        A.need(board(true)==:boarded && T.state==1,"ferry did not reach approved dock")
        walk("dock-faba")
        A.need(press(:dock_faba)==:guided && press(:dock_faba)==:already_guided,"Faba dock scene repeated")
        walk("dock-lift")
        port(:into_reception)
        walk("hall-wicke")
        A.need(press(:wicke)==:guided && press(:wicke)==:already_guided,"Wicke scene repeated")
        walk("hall-lift")
        port(:into_conservation)
        walk("garden-lusamine")
        A.need(press(:lusamine)==:introduced && T.state==4,"Lusamine first visit did not run")
      end
      marker=MARK
    elsif phase=="aether_visit_v01_cold"
      A.need(A.position==[6089,16,35] && T.state==4,"Lusamine encounter did not survive reopening")
      H.scene(box) do
        walk("garden-return")
        port(:into_hall)
        port(:into_conservation)
        walk("garden-lusamine")
        A.need(press(:lusamine)==:awaiting_encounter,"Lusamine replayed or triggered unfinished Nihilego")
      end
      marker=COLD
    else
      raise "unknown Aether visit phase"
    end
    A.need(A.position==[6089,16,35] && T.state==4 && T::P::O::INV.inventory==bag &&
      File.binread(slot)==old && Dir.empty?(box) && [6090,6091].none? { |i| File.exist?("Data/Map#{i}.rxdata") },
      "first visit mounted later laboratories or touched previous saves")
    A.need(Game.save("File A",safe:true),"could not save first Aether visit") if marker==MARK
    File.binwrite("Data/alola-home6027-#{phase}.txt",[nonce,marker,6089,7].join(","))
    puts marker
  end
end
