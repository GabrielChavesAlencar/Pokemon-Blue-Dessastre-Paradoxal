# frozen_string_literal: true
require_relative "alola_primary_v01_route6_corridor_native"
require_relative "alola_primary_v01_royal_dome"

module AlolaPrimaryV01RoyalDomeProbe
  T=BlueAlolaV01RoyalDome
  Q=AlolaPrimaryV01Route6CorridorProbe
  J=Q::J
  A=Q::A
  H=Q::H
  N=Q::N
  MARK="ALOLA_PRIMARY_V01_ROYAL_DOME_NATIVE_OK"
  COLD="ALOLA_PRIMARY_V01_ROYAL_DOME_REOPEN_OK"
  module Dialogue
    def say(line); J.show_for_qa { super(line) }; end
  end

  def self.walk(tag)
    mid=tag=="plaza" ? 6004 : 6056
    $player.autosave_steps=0
    File.readlines("Data/alola-primary-v01-dome-#{tag}.csv",chomp:true).each do |row|
      d,x,y=row.split(",").map { |v| Integer(v) }
      N.step(d,[mid,x,y])
    end
  end

  def self.port(key,blocked:false)
    mid,_,id,_,stand,dir,_,data=T::PORTS.fetch(key)
    from=[mid,*stand]
    J::Y.action(id,dir,from,blocked ? from : data[1,3],blocked ? dir : data[4],timeout:75)
  end

  def self.press(key)
    id,_,stand,dir,*_=T::ACTORS.fetch(key)
    from=[6056,*stand]
    J::Y.action(id,dir,from,from,dir,timeout:90)
    T.outcome
  end

  def self.run(phase,nonce,saves,profile)
    AlolaPrimaryV01LillieProbe.ensure_stone_catalog
    A.need(BlueAlolaV01IkiGrandTrial.prepare_catalog!,"Ride Pager missing")
    slot=File.expand_path(SaveData.get_full_path("File A"))
    A.need(File.dirname(slot).casecmp?(saves) && Dir.children(saves)==[File.basename(slot)],"Dome save outside QA")
    old=File.binread(slot)
    data=SaveData.read_from_file(slot)
    A.need(SaveData.valid?(data),"bad Hapu predecessor")
    SaveData.mark_values_as_unloaded
    Game.load(data)
    A.need(T.access? && !$PokemonGlobal.surfing,"Dome gate unavailable")
    AlolaIkiSeamSaveBoundary.install!
    $player.autosave_steps=0
    $game_system.encounter_disabled=true
    Input.singleton_class.prepend(J::DialogueInput)
    T.singleton_class.prepend(Dialogue)
    bag=T::P::B::INV.inventory
    box=File.join(profile,phase+"-fence")
    Dir.mkdir(box)
    if phase=="royal_dome_v01"
      A.need(A.position==[6004,28,17] && !T.introduced?,"not the original plaza save")
      H.scene(box) do
        walk("plaza")
        port(:into_dome)
        walk("lobby-direct-arena")
        port(:into_arena,blocked:true)
        walk("arena-guide")
        A.need(press(:introduction)==:introduced && press(:introduction)==:already_introduced,
          "Masked Royal did not introduce the four-trainer demo exactly once")
        walk("guide-arena")
        port(:into_arena)
        walk("battle")
      end
      marker=MARK
    elsif phase=="royal_dome_v01_cold"
      A.need(A.position==[6056,14,35] && T.introduced?,"lost Battle Royal introduction or sector")
      H.scene(box) do
        walk("battle-return")
        port(:out_arena)
        walk("arena-return")
        port(:out_dome)
        port(:into_dome)
        walk("lobby-direct-arena")
        port(:into_arena)
        walk("battle")
      end
      marker=COLD
    else
      raise "unknown Dome phase"
    end
    A.need(A.position==[6056,14,35] && T::P::B::INV.inventory==bag && File.binread(slot)==old &&
      Dir.empty?(box) && !File.exist?("Data/Map6016.rxdata"),"Dome touched save or prematurely opened Route 7")
    A.need(Game.save("File A",safe:true),"could not save approved Battle Royal arena entry") if marker==MARK
    File.binwrite("Data/alola-home6027-#{phase}.txt",[nonce,marker,6056,4].join(","))
    puts marker
  end
end
