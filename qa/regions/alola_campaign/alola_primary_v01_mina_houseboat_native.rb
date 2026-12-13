# frozen_string_literal: true
require_relative "alola_primary_v01_ultra_return_native"
require_relative "alola_primary_v01_mina_houseboat"
require_relative "alola_primary_v01_charizard_glide"
module AlolaPrimaryV01MinaHouseboatProbe
  M=BlueAlolaV01MinaHouseboat; F=BlueAlolaV01CharizardGlide
  P=AlolaPrimaryV01UltraReturnProbe
  A=P::A; H=P::H; J=P::J; N=P::N
  MARK="ALOLA_PRIMARY_V01_MINA_HOUSEBOAT_NATIVE_OK"
  COLD="ALOLA_PRIMARY_V01_MINA_HOUSEBOAT_REOPEN_OK"
  module Dialogue
    def say(line); J.show_for_qa { super(line) }; end
    def index(_prompt,options); options.index("Seafolk Village"); end
  end
  def self.walk(key)
    $player.autosave_steps=0
    File.readlines("Data/alola-primary-v01-mina-houseboat-#{key}.csv",chomp:true).each do |line|
      d,x,y=line.split(",").map { |n| Integer(n) }
      N.step(d,[6009,x,y])
    end
  end
  def self.port(key)
    mid,_,id,_,st,face,_,dest=M::PORTS.fetch(key)
    J::Y.action(id,face,[mid,*st],dest[1,3],dest[4],timeout:175)
  end
  def self.run(phase,nonce,saves,profile)
    AlolaPrimaryV01LillieProbe.ensure_stone_catalog
    A.need(BlueAlolaV01IkiGrandTrial.prepare_catalog! && BlueAlolaV01FirstNihilego.prepare_catalog! &&
      BlueAlolaV01SophoclesTrial.prepare_catalog! && M::R::T::F.prepare_catalog! &&
      M::R::T::M::B::C::F.prepare_catalog! && F::J.install!,"Mina studio prerequisites unavailable")
    slot=File.expand_path(SaveData.get_full_path("File A"))
    A.need(File.dirname(slot).casecmp?(saves) && Dir.children(saves)==[File.basename(slot)],"Mina houseboat save outside QA")
    old=File.binread(slot)
    doc=SaveData.read_from_file(slot)
    A.need(SaveData.valid?(doc),"Mina studio needs the actual Ultra expedition return")
    SaveData.mark_values_as_unloaded
    Game.load(doc)
    AlolaIkiSeamSaveBoundary.install!
    $game_system.encounter_disabled=true
    Input.singleton_class.prepend(J::DialogueInput)
    F.singleton_class.prepend(Dialogue)
    inv=M::R::T::INV.inventory
    count=$stats.fly_count
    box=File.join(profile,phase+"-fence")
    Dir.mkdir(box)
    if phase=="mina_houseboat_v01"
      A.need(M.ready? && A.position==[6080,26,40],"Mina studio unlocked before the altar return")
      H.scene(box) do
        A.need(F.available.include?(6009) && !F.available.include?(6111),"Mina studio is not a direct Fly destination")
        ItemHandlers.triggerUseInField(F::P::PAGER)
        A.need(A.position==[6009,16,38] && $stats.fly_count==count+1,"Mina studio did not use the registered pier")
        walk(:from_pier)
        port(:into_studio)
      end
      A.need(A.position==[6111,11,15],"Mina studio entry missed its painted threshold")
      mark=MARK
    elsif phase=="mina_houseboat_v01_cold"
      A.need(M.ready? && A.position==[6111,11,15],"Mina room did not reopen")
      H.scene(box) { port(:into_village) }
      A.need(A.position==[6009,37,13],"Mina studio exit did not return to the east dock")
      mark=COLD
    else
      raise "Unknown Mina houseboat proof"
    end
    A.need(M::R::T::INV.inventory==inv && File.binread(slot)==old && Dir.empty?(box),"Mina transit changed older save or inventory")
    A.need(Game.save("File A",safe:true),"Could not save Mina studio") if mark==MARK
    File.binwrite("Data/alola-home6027-#{phase}.txt",[nonce,mark,6111,2].join(","))
    puts mark
  end
end
