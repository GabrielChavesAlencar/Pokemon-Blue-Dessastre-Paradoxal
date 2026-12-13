# frozen_string_literal: true
require_relative "alola_primary_v01_wela_corridor_native"
require_relative "alola_primary_v01_wela_summit"

module AlolaPrimaryV01WelaSummitProbe
  T=BlueAlolaV01WelaSummit
  P=AlolaPrimaryV01WelaCorridorProbe
  J=P::J
  A=P::A
  H=P::H
  N=P::N
  MARK="ALOLA_PRIMARY_V01_WELA_SUMMIT_NATIVE_OK"
  COLD="ALOLA_PRIMARY_V01_WELA_SUMMIT_REOPEN_OK"

  module Dialogue
    def say(text); J.show_for_qa { super(text) }; end
  end

  def self.walk(tag)
    $player.autosave_steps=0
    File.readlines("Data/alola-primary-v01-wela-summit-#{tag}.csv",chomp:true).each do |row|
      dir,x,y=row.split(",").map { |v| Integer(v) }
      N.step(dir,[6046,x,y])
    end
  end

  def self.port(key)
    id,_,point,dir,_,data=T::PORTS.fetch(key)
    J::Y.action(id,dir,[6046,*point],data[1,3],data[4],timeout:80)
  end

  def self.press(key)
    id,_,point,dir,*_=T::ACTORS.fetch(key)
    at=[6046,*point]
    J::Y.action(id,dir,at,at,dir,timeout:80)
    T.outcome
  end

  def self.run(phase,nonce,saves,profile)
    AlolaPrimaryV01LillieProbe.ensure_stone_catalog
    A.need(BlueAlolaV01IkiGrandTrial.prepare_catalog!,"Ride Pager missing")
    slot=File.expand_path(SaveData.get_full_path("File A"))
    A.need(File.dirname(slot).casecmp?(saves) && Dir.children(saves)==[File.basename(slot)],"Wela summit save outside QA")
    old=File.binread(slot)
    data=SaveData.read_from_file(slot)
    A.need(SaveData.valid?(data),"summit needs authentic Wela start")
    SaveData.mark_values_as_unloaded
    Game.load(data)
    AlolaIkiSeamSaveBoundary.install!
    $player.autosave_steps=0
    $game_system.encounter_disabled=true
    Input.singleton_class.prepend(J::DialogueInput)
    T.singleton_class.prepend(Dialogue)
    box=File.join(profile,phase+"-fence")
    Dir.mkdir(box)
    bag=T::P::D::P::B::INV.inventory
    A.need(T::P.invited? && !$PokemonGlobal.surfing,"bad Wela summit predecessor")
    if phase=="wela_summit_v01"
      A.need(A.position==[6046,32,57],"must begin at Wela foothill")
      H.scene(box) do
        walk("trail")
        port(:a_up)
        walk("guide")
        witness=$player.able_party.first
        A.need(witness && witness.totalhp>1,"Wela healing needs fixture Pokémon")
        witness.hp=1
        witness.status=:POISON
        A.need(press(:heal)==:healed && witness.hp==witness.totalhp && witness.status==:NONE,"guide did not heal natively")
        walk("arena")
        port(:b_up)
        walk("captain")
        A.need(press(:kiawe)==:awaiting_trial,"trial was triggered before establishing legitimate summit")
      end
      marker=MARK
    elsif phase=="wela_summit_v01_cold"
      A.need(A.position==[6046,51,10],"Wela top arrival did not persist")
      H.scene(box) do
        walk("return-captain")
        port(:b_down)
        walk("upper-c")
        port(:c_east)
        port(:c_west)
        walk("c-upper")
        port(:b_up)
        walk("captain")
      end
      marker=COLD
    else
      raise "unknown Wela summit phase"
    end
    A.need(A.position==[6046,51,10] && T::P::D::P::B::INV.inventory==bag && File.binread(slot)==old &&
      Dir.empty?(box) && !File.exist?("Data/Map6047.rxdata"),"Wela summit touched earlier save or opened the tunnel")
    A.need(Game.save("File A",safe:true),"could not save Wela summit") if marker==MARK
    File.binwrite("Data/alola-home6027-#{phase}.txt",[nonce,marker,6046,14].join(","))
    puts marker
  end
end
