# frozen_string_literal: true
require_relative "alola_primary_v01_tapu_village_native"
require_relative "alola_primary_v01_aether_approach"
module AlolaPrimaryV01AetherApproachProbe
  T=BlueAlolaV01AetherApproach
  P=AlolaPrimaryV01TapuVillageProbe
  A=P::A
  J=P::J
  H=P::H
  N=P::N
  MARK="ALOLA_PRIMARY_V01_AETHER_HOUSE_COURTYARD_NATIVE_OK"
  COLD="ALOLA_PRIMARY_V01_AETHER_HOUSE_COURTYARD_REOPEN_OK"
  module Dialogue
    def say(line); J.show_for_qa { super(line) }; end
  end
  def self.walk(tag)
    $player.autosave_steps=0
    File.readlines("Data/alola-primary-v01-aether-approach-#{tag}.csv",chomp:true).each do |row|
      m,d,x,y=row.split(",").map { |v| Integer(v) }
      N.step(d,[m,x,y])
    end
  end
  def self.port(key)
    m,_,i,_,at,d,_,dst=T::PORTS.fetch(key)
    J::Y.action(i,d,[m,*at],dst[1,3],dst[4],timeout:90)
  end
  def self.door
    at=[6067,36,17]
    J::Y.action(2,8,at,at,8,timeout:100)
    T.outcome
  end
  def self.run(phase,nonce,saves,profile)
    AlolaPrimaryV01LillieProbe.ensure_stone_catalog
    A.need(BlueAlolaV01IkiGrandTrial.prepare_catalog! && BlueAlolaV01FirstNihilego.prepare_catalog! &&
      BlueAlolaV01SophoclesTrial.prepare_catalog!,"Aether approach previous catalog unavailable")
    slot=File.expand_path(SaveData.get_full_path("File A"))
    A.need(File.dirname(slot).casecmp?(saves) && Dir.children(saves)==[File.basename(slot)],"Aether approach save outside QA")
    old=File.binread(slot)
    doc=SaveData.read_from_file(slot)
    A.need(SaveData.valid?(doc),"Aether approach anticipates authentic Tapu Village")
    SaveData.mark_values_as_unloaded
    Game.load(doc)
    AlolaIkiSeamSaveBoundary.install!
    A.need(T.ready?,"Aether House approach did not inherit the Recon warning")
    $game_system.encounter_disabled=true
    Input.singleton_class.prepend(J::DialogueInput)
    T.singleton_class.prepend(Dialogue)
    bag=T::T::INV.inventory
    box=File.join(profile,phase+"-fence")
    Dir.mkdir(box)
    if phase=="aether_approach_v01"
      A.need(A.position==[6007,16,25],"wrong original Tapu QA location")
      H.scene(box) do
        walk("tapu-west")
        port(:into_route)
        walk("east-yard")
        port(:into_yard)
        walk("yard-door")
        A.need(door==:sealed,"Aether House interior opened before its own phase")
      end
      marker=MARK
    elsif phase=="aether_approach_v01_cold"
      A.need(A.position==[6067,36,17],"Aether House exterior receipt did not persist")
      H.scene(box) do
        walk("yard-return")
        port(:out_yard)
        walk("east-return")
        port(:out_route)
        port(:into_route)
        walk("east-yard")
        port(:into_yard)
        walk("yard-door")
        A.need(door==:sealed,"Aether House gained an unproven entry after reopen")
      end
      marker=COLD
    else
      raise "unknown Aether approach stage"
    end
    A.need(A.position==[6067,36,17] && [6025,6103].none? { |m| File.exist?("Data/Map#{m}.rxdata") } &&
      T::T::INV.inventory==bag && File.binread(slot)==old && Dir.empty?(box),"Aether approach unlocked another area or changed the prior save")
    A.need(Game.save("File A",safe:true),"could not save Aether approach") if marker==MARK
    File.binwrite("Data/alola-home6027-#{phase}.txt",[nonce,marker,6067,2].join(","))
    puts marker
  end
end
