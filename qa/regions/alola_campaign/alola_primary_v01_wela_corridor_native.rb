# frozen_string_literal: true
require_relative "alola_primary_v01_royal_practice_native"
require_relative "alola_primary_v01_wela_corridor"

module AlolaPrimaryV01WelaCorridorProbe
  T=BlueAlolaV01WelaCorridor
  P=AlolaPrimaryV01RoyalDomeProbe
  Q=AlolaPrimaryV01RoyalPracticeProbe
  J=P::J
  N=P::N
  H=P::H
  A=P::A
  MARK="ALOLA_PRIMARY_V01_KIAWE_WELA_NATIVE_OK"
  COLD="ALOLA_PRIMARY_V01_KIAWE_WELA_REOPEN_OK"
  module Dialogue
    def say(text); J.show_for_qa { super(text) }; end
  end

  def self.walk(tag)
    mid=tag.start_with?("wela-") ? 6046 : (tag=="route7" ? 6016 : (tag=="avenue-north" ? 6004 : 6056))
    $player.autosave_steps=0
    File.readlines("Data/alola-primary-v01-wela-#{tag}.csv",chomp:true).each do |row|
      d,x,y=row.split(",").map { |v| Integer(v) }
      N.step(d,[mid,x,y])
    end
  end

  def self.port(key)
    mid,_,id,_,point,dir,_,data=T::PORTS.fetch(key)
    J::Y.action(id,dir,[mid,*point],data[1,3],data[4],timeout:80)
  end

  def self.run(phase,nonce,saves,profile)
    AlolaPrimaryV01LillieProbe.ensure_stone_catalog
    A.need(BlueAlolaV01IkiGrandTrial.prepare_catalog!,"Ride Pager missing")
    slot=File.expand_path(SaveData.get_full_path("File A"))
    A.need(File.dirname(slot).casecmp?(saves) && Dir.children(saves)==[File.basename(slot)],"Wela save outside QA")
    old=File.binread(slot)
    data=SaveData.read_from_file(slot)
    A.need(SaveData.valid?(data),"Kiawe needs a completed demo file")
    SaveData.mark_values_as_unloaded
    Game.load(data)
    AlolaIkiSeamSaveBoundary.install!
    $player.autosave_steps=0
    $game_system.encounter_disabled=true
    Input.singleton_class.prepend(J::DialogueInput)
    T.singleton_class.prepend(Dialogue)
    box=File.join(profile,phase+"-fence")
    Dir.mkdir(box)
    bag=T::D::P::B::INV.inventory
    A.need(T::R.completed? && T.ready? && !$PokemonGlobal.surfing,"Wela starter snapshot is incorrect")
    if phase=="wela_corridor_v01"
      A.need(A.position==[6056,14,35] && !T.invited?,"Wela opened before the Kiawe handoff")
      H.scene(box) do
        walk("kiawe")
        from=[6056,15,35]
        J::Y.action(6,8,from,from,8,timeout:75)
        A.need(T.outcome==:invited && T.invited?,"actual Kiawe interaction did not authorize R7")
        walk("arena-exit")
        P.port(:out_arena)
        P.walk("arena-return")
        P.port(:out_dome)
        walk("avenue-north")
        port(:into_route7)
        walk("route7")
        port(:into_wela)
        walk("wela-first")
      end
      marker=MARK
    elsif phase=="wela_corridor_v01_cold"
      A.need(A.position==[6046,32,57] && T.invited?,"lost Wela arrival or invitation")
      H.scene(box) do
        walk("wela-return")
        port(:out_wela)
        port(:into_wela)
        walk("wela-first")
      end
      marker=COLD
    else
      raise "unknown Wela corridor phase"
    end
    A.need(A.position==[6046,32,57] && T::D::P::B::INV.inventory==bag && File.binread(slot)==old &&
      Dir.empty?(box) && !File.exist?("Data/Map6047.rxdata"),"Wela touched save, rewards, or the tunnel too early")
    A.need(Game.save("File A",safe:true),"could not save Wela trialhead") if marker==MARK
    File.binwrite("Data/alola-home6027-#{phase}.txt",[nonce,marker,6046,4].join(","))
    puts marker
  end
end
