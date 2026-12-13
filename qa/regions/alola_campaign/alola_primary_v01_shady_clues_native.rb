# frozen_string_literal: true
require_relative "alola_primary_v01_po_town_gate_native"
require_relative "alola_primary_v01_shady_clues"
module AlolaPrimaryV01ShadyCluesProbe
  T=BlueAlolaV01ShadyClues
  P=AlolaPrimaryV01PoTownGateProbe
  A=P::A
  J=P::J
  H=P::H
  N=P::N
  MARK="ALOLA_PRIMARY_V01_SHADY_USUM_PASSWORDS_NATIVE_OK"
  COLD="ALOLA_PRIMARY_V01_SHADY_USUM_PASSWORDS_REOPEN_OK"
  class << self
    attr_accessor :choices,:lines
  end
  module Dialog
    def say(line); AlolaPrimaryV01ShadyCluesProbe.lines<<line; end
    def choose(_question,_options); AlolaPrimaryV01ShadyCluesProbe.choices.shift; end
  end
  def self.walk(tag)
    $player.autosave_steps=0
    File.readlines("Data/alola-primary-v01-shady-#{tag}.csv",chomp:true).each do |row|
      d,x,y=row.split(",").map { |v| Integer(v) }
      N.step(d,[6070,x,y])
    end
  end
  def self.port(key)
    m,_,i,_,at,d,_,dst=T::PORTS.fetch(key)
    J::Y.action(i,d,[m,*at],dst[1,3],dst[4],timeout:110)
  end
  def self.act(key)
    i,_,at,d,*_=T::ACTORS.fetch(key)
    J::Y.action(i,d,[6070,*at],[6070,*at],d,timeout:120)
    T.outcome
  end
  def self.run(phase,nonce,saves,profile)
    AlolaPrimaryV01LillieProbe.ensure_stone_catalog
    A.need(BlueAlolaV01IkiGrandTrial.prepare_catalog! && BlueAlolaV01FirstNihilego.prepare_catalog! &&
      BlueAlolaV01SophoclesTrial.prepare_catalog!,"Shady House prior catalog unavailable")
    slot=File.expand_path(SaveData.get_full_path("File A"))
    A.need(File.dirname(slot).casecmp?(saves) && Dir.children(saves)==[File.basename(slot)],"Shady House test profile is not disposable")
    old=File.binread(slot)
    doc=SaveData.read_from_file(slot)
    A.need(SaveData.valid?(doc),"Shady House needs real Nanu gate receipt")
    SaveData.mark_values_as_unloaded
    Game.load(doc)
    AlolaIkiSeamSaveBoundary.install!
    $game_system.encounter_disabled=true
    Input.singleton_class.prepend(J::DialogueInput)
    T.singleton_class.prepend(Dialog)
    self.lines=[]
    self.choices=[]
    inv=T::INV.inventory
    box=File.join(profile,phase+"-fence")
    Dir.mkdir(box)
    if phase=="shady_clues_v01"
      A.need(A.position==[6008,26,10] && T.state[:notes].empty? && !T.passwords_given?,"Shady clues appeared before Po Town")
      H.scene(box) do
        port(:into_house)
        walk("poison")
        A.need(act(:poison_note)==:clue && act(:poison_note)==:already_read,"Poison Jab note duplicated or inaccessible")
        walk("cocoa")
        A.need(act(:cocoa_note)==:clue,"Tapu Cocoa note inaccessible")
        walk("stairs")
        port(:into_upper)
        walk("bounsweet")
        A.need(act(:bounsweet_note)==:clue,"Bounsweet not available upstairs")
        walk("guard")
        self.choices=[2,0,2,1]
        A.need(act(:guard)==:wrong && !T.passwords_given?,"original Sun/Moon answers opened USUM guard")
        self.choices=[0,1,2,0]
        A.need(act(:guard)==:wrong && !T.passwords_given?,"final Yes unlocked USUM guard")
        self.choices=[0,1,2,1]
        A.need(act(:guard)==:answered && act(:guard)==:already_answered &&
          T.passwords_given? && choices.empty?,"correct USUM passphrase not recorded")
      end
      A.need(A.position==[6070,28,41] && lines.any? { |x| x.include?("Não!") } &&
        T.state[:notes].sort==T::CLUES.keys.sort,"Shady password clues not collected once")
      marker=MARK
    elsif phase=="shady_clues_v01_cold"
      A.need(A.position==[6070,28,41] && T.passwords_given?,"Shady passphrase didn't restore")
      H.scene(box) do
        A.need(act(:guard)==:already_answered && lines.empty?,"password dialogue restarted on reopen")
        walk("upper-return")
        port(:out_upper)
        walk("floor-return")
        port(:out_house)
        port(:into_house)
      end
      A.need(A.position==[6070,17,20] && T.passwords_given?,"Shady room check invalid after reconnect")
      marker=COLD
    else
      raise "unknown Shady House phase"
    end
    A.need(T::INV.inventory==inv && File.binread(slot)==old && Dir.empty?(box),"Shady clues awarded the wrong items or rewrote earlier proof")
    A.need(Game.save("File A",safe:true),"could not save Shady passwords") if marker==MARK
    File.binwrite("Data/alola-home6027-#{phase}.txt",[nonce,marker,6070,7].join(","))
    puts marker
  end
end
