# frozen_string_literal: true
require_relative "alola_primary_v01_royal_dome_native"
require_relative "alola_primary_v01_royal_practice"

module AlolaPrimaryV01RoyalPracticeProbe
  T=BlueAlolaV01RoyalPractice
  P=AlolaPrimaryV01RoyalDomeProbe
  J=P::J
  A=P::A
  H=P::H
  D=T::D
  MARK="ALOLA_PRIMARY_V01_ROYAL_FOUR_WAY_NATIVE_OK"
  COLD="ALOLA_PRIMARY_V01_ROYAL_FOUR_WAY_REOPEN_OK"

  class << self
    attr_accessor :cancel,:selections,:logs
  end

  module InputChoice
    def choose(label,options)
      q=AlolaPrimaryV01RoyalPracticeProbe
      q.selections<<[label,options.dup]
      return nil if q.cancel
      label.start_with?("Quem") ? 1 : 0
    end
  end

  module Logs
    def say(line)
      AlolaPrimaryV01RoyalPracticeProbe.logs<<line
      super
    end
  end

  def self.run(phase,nonce,saves,profile)
    AlolaPrimaryV01LillieProbe.ensure_stone_catalog
    A.need(BlueAlolaV01IkiGrandTrial.prepare_catalog!,"Ride Pager missing")
    slot=File.expand_path(SaveData.get_full_path("File A"))
    A.need(File.dirname(slot).casecmp?(saves) && Dir.children(saves)==[File.basename(slot)],"Royal practice save outside QA")
    old=File.binread(slot)
    data=SaveData.read_from_file(slot)
    A.need(SaveData.valid?(data),"Royal practice needs lobby/arena receipt")
    SaveData.mark_values_as_unloaded
    Game.load(data)
    AlolaIkiSeamSaveBoundary.install!
    $player.autosave_steps=0
    $game_system.encounter_disabled=true
    Input.singleton_class.prepend(J::DialogueInput)
    D.singleton_class.prepend(P::Dialogue)
    T.singleton_class.prepend(InputChoice)
    T.singleton_class.prepend(Logs)
    self.selections=[]
    self.logs=[]
    box=File.join(profile,phase+"-fence")
    Dir.mkdir(box)
    bag=T::D::P::B::INV.inventory
    A.need(A.position==[6056,14,35] && D.introduced?,"expected arena, not plaza or lobby")
    if phase=="royal_practice_v01"
      A.need(!T.completed?,"royal demo was already marked complete")
      party=Marshal.dump($player.party)
      H.scene(box) do
        self.cancel=true
        A.need(P.press(:demonstration)==:declined && !T.completed? && Marshal.dump($player.party)==party,
          "cancelling the four-way round changed the real game or progressed")
        self.cancel=false
        test=Pokemon.new(:RAICHU,65)
        test.moves=[Pokemon::Move.new(:THUNDERBOLT)]
        test.heal
        $player.party.replace([test])
        before=Marshal.dump($player.party)
        A.need(P.press(:demonstration)==:played && T.completed? && Marshal.dump($player.party)==before,
          "four-way result did not come from completed play")
        A.need(P.press(:demonstration)==:already_played,"demo replay advanced the story")
        $player.party.replace(Marshal.load(party))
      end
      expected=["Royal Mascarado","Hau","Gladion"]
      A.need(selections.any? { |s,list| s.start_with?("Quem") && list==expected } &&
        logs.any? { |s| s.include?("desmaiou.") } && T.last_scores.length==4 && T.last_turn>=1,
        "Battle Royal did not offer three genuine opponents or end on first faint")
      marker=MARK
    elsif phase=="royal_practice_v01_cold"
      A.need(T.completed?,"Royal demo did not persist")
      H.scene(box) do
        A.need(P.press(:demonstration)==:already_played,"Royal demo replayed after reloading")
      end
      A.need(selections.empty? && logs.empty?,"cold launch replayed practice")
      marker=COLD
    else
      raise "unknown Royal demonstration phase"
    end
    A.need(A.position==[6056,14,35] && T::D::P::B::INV.inventory==bag && File.binread(slot)==old &&
      Dir.empty?(box) && !File.exist?("Data/Map6016.rxdata"),"Royal demo touched secure save boundary or opened Route 7")
    A.need(Game.save("File A",safe:true),"could not save Battle Royal result") if marker==MARK
    File.binwrite("Data/alola-home6027-#{phase}.txt",[nonce,marker,6056,4].join(","))
    puts marker
  end
end
