# frozen_string_literal: true
require_relative "alola_primary_v01_olivia_grand_trial_native"
require_relative "alola_primary_v01_charizard_glide"

module AlolaPrimaryV01CharizardGlideProbe
  T=BlueAlolaV01CharizardGlide
  P=AlolaPrimaryV01OliviaGrandTrialProbe
  A=P::A
  J=P::J
  H=P::H
  MARK="ALOLA_PRIMARY_V01_CHARIZARD_GLIDE_NATIVE_OK"
  COLD="ALOLA_PRIMARY_V01_CHARIZARD_GLIDE_REOPEN_OK"
  class << self
    attr_accessor :cancel
  end
  module Dialogue
    def say(line); J.show_for_qa { super(line) }; end
    def index(_prompt,options)
      AlolaPrimaryV01CharizardGlideProbe.cancel ? nil : options.index("Heahea")
    end
  end

  def self.run(phase,nonce,saves,profile)
    AlolaPrimaryV01LillieProbe.ensure_stone_catalog
    A.need(BlueAlolaV01IkiGrandTrial.prepare_catalog! && BlueAlolaV01LushTotem.prepare_catalog!,
      "Charizard proof needs Alola story items")
    slot=File.expand_path(SaveData.get_full_path("File A"))
    A.need(File.dirname(slot).casecmp?(saves) && Dir.children(saves)==[File.basename(slot)],"Glide save outside QA")
    old=File.binread(slot)
    data=SaveData.read_from_file(slot)
    A.need(SaveData.valid?(data),"Glide needs authentic Akala Grand Trial checkpoint")
    SaveData.mark_values_as_unloaded
    Game.load(data)
    AlolaIkiSeamSaveBoundary.install!
    $player.autosave_steps=0
    $game_system.encounter_disabled=true
    Input.singleton_class.prepend(J::DialogueInput)
    T.singleton_class.prepend(Dialogue)
    A.need(T::J.install!,"Ride Pager dispatch not installed")
    before=Marshal.dump($player.party)
    bag=T::O::INV.inventory
    box=File.join(profile,phase+"-fence")
    Dir.mkdir(box)
    count=$stats.fly_count
    if phase=="charizard_glide_v01"
      A.need(T::O.hano_requested? && A.position==[6053,19,27],"Glide not starting after Olivia")
      H.scene(box) do
        A.need(T.available.include?(6002) && !T.available.include?(6099),"Fly list included an indoor map or omitted visited city")
        A.need(!T.fly(6099) && !T.fly(1),"Charizard accepted an interior or cross-region MapID")
        self.cancel=true
        ItemHandlers.triggerUseInField(T::P::PAGER)
        A.need(A.position==[6053,19,27] && $stats.fly_count==count,"cancelled Charizard flight moved")
        self.cancel=false
        ItemHandlers.triggerUseInField(T::P::PAGER)
      end
      A.need(T.last==[6002,47,22] && $stats.fly_count==count+1,"Ride Pager did not invoke native Charizard flight")
      marker=MARK
    elsif phase=="charizard_glide_v01_cold"
      A.need(T::W.completed? && T::O.hano_requested? && $PokemonGlobal.visitedMaps[6002] &&
        A.position==[6002,47,22],"registered flight not preserved after reopening")
      marker=COLD
    else
      raise "unknown Charizard proof"
    end
    A.need(A.position==[6002,47,22] && T::O::INV.inventory==bag && Marshal.dump($player.party)==before &&
      $game_temp.fly_destination.nil? && File.binread(slot)==old && Dir.empty?(box),
      "Charizard altered party, inventory, or a prior save")
    A.need(Game.save("File A",safe:true),"could not save safe Heahea landing") if marker==MARK
    File.binwrite("Data/alola-home6027-#{phase}.txt",[nonce,marker,6002,12].join(","))
    puts marker
  end
end
