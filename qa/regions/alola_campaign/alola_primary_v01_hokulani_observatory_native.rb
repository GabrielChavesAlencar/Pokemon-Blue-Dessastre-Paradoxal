# frozen_string_literal: true
require_relative "alola_primary_v01_hokulani_bus_native"
require_relative "alola_primary_v01_hokulani_observatory"
module AlolaPrimaryV01HokulaniObservatoryProbe
  T=BlueAlolaV01HokulaniObservatory
  P=AlolaPrimaryV01HokulaniBusProbe
  A=P::A
  J=P::J
  H=P::H
  N=P::N
  MARK="ALOLA_PRIMARY_V01_HOKULANI_CHARJABUG_FOUND_NATIVE_OK"
  COLD="ALOLA_PRIMARY_V01_HOKULANI_CHARJABUG_FOUND_REOPEN_OK"
  module Dialogue
    def say(text); J.show_for_qa { super(text) }; end
  end
  def self.walk(tag)
    m=%w[summit yard].include?(tag.split("-").first) ? 6059 : 6060
    $player.autosave_steps=0
    File.readlines("Data/alola-primary-v01-hokulani-obs-#{tag}.csv",chomp:true).each do |row|
      d,x,y=row.split(",").map { |v| Integer(v) }
      N.step(d,[m,x,y])
    end
  end
  def self.port(key,blocked:false)
    m,_,i,_,p,dir,_,a,_=T::PORTS.fetch(key)
    at=[m,*p]
    J::Y.action(i,dir,at,blocked ? at : a[1,3],blocked ? dir : a[4],timeout:95)
  end
  def self.act(key)
    m,_,i,_,p,d,*_=T::ACTORS.fetch(key)
    at=[m,*p]
    J::Y.action(i,d,at,at,d,timeout:130)
    T.outcome
  end
  def self.enter_tech
    port(:into_obs)
    walk("lobby-hall")
    port(:into_hall)
    walk("hall-tech")
    port(:into_tech)
    walk("tech-sophocles")
  end
  def self.leave_summit
    walk("tech-return")
    port(:out_tech)
    walk("hall-return")
    port(:out_hall)
    walk("lobby-return")
    port(:out_obs)
  end
  def self.run(phase,nonce,saves,profile)
    AlolaPrimaryV01LillieProbe.ensure_stone_catalog
    A.need(BlueAlolaV01IkiGrandTrial.prepare_catalog! && BlueAlolaV01FirstNihilego.prepare_catalog!,
      "Observatory proof needs inherited story item catalogue")
    slot=File.expand_path(SaveData.get_full_path("File A"))
    A.need(File.dirname(slot).casecmp?(saves) && Dir.children(saves)==[File.basename(slot)],"Observatory proof save outside QA")
    old=File.binread(slot)
    data=SaveData.read_from_file(slot)
    A.need(SaveData.valid?(data),"Observatory needs authentic Steelium Z")
    SaveData.mark_values_as_unloaded
    Game.load(data)
    AlolaIkiSeamSaveBoundary.install!
    $player.autosave_steps=0
    $game_system.encounter_disabled=true
    Input.singleton_class.prepend(J::DialogueInput)
    T.singleton_class.prepend(Dialogue)
    before=T::P::INV.inventory
    box=File.join(profile,phase+"-fence")
    Dir.mkdir(box)
    if phase=="hokulani_observatory_v01"
      A.need(A.position==[6059,20,12] && T.state==T::EMPTY,"expected first Observatory approach")
      H.scene(box) do
        walk("summit-observatory")
        enter_tech
        A.need(act(:sophocles)==:search && T.state[:phase]==1,"registered no search")
        leave_summit
        A.need(!$game_self_switches[[6059,8,"B"]],"last Charjabug revealed prematurely")
        walk("yard-one")
        A.need(act(:bug_one)==:found && T.state[:found]==[:bug_one],"first Charjabug not found")
        walk("yard-two")
        A.need(act(:bug_two)==:found && $game_self_switches[[6059,8,"B"]],"second Charjabug did not reveal bus search")
        walk("yard-bus")
        A.need(act(:bug_bus)==:found && T.state[:phase]==2,"bus Charjabug missing")
        walk("yard-return")
        enter_tech
        A.need(act(:sophocles)==:ready && T.puzzle_ready?,"Sophocles did not unlock trial room")
        walk("tech-return")
        port(:out_tech)
        walk("hall-color")
        port(:into_room)
        walk("room-panel")
        A.need(act(:panel)==:awaiting_puzzle,"puzzle played before its phase")
      end
      marker=MARK
    elsif phase=="hokulani_observatory_v01_cold"
      A.need(A.position==[6060,15,66] && T.puzzle_ready? && T.state[:found]==T::BUGS,
        "Charjabug or room unlock not persistent")
      H.scene(box) do
        walk("room-return")
        port(:out_room)
        port(:into_room)
        walk("room-panel")
        A.need(act(:panel)==:awaiting_puzzle,"Charjabug search reset on reopening")
      end
      marker=COLD
    else
      raise "unknown Observatory phase"
    end
    A.need(A.position==[6060,15,66] && T.state[:found]==T::BUGS && T::P::INV.inventory==before &&
      File.binread(slot)==old && Dir.empty?(box),"Observatory rewrote a prior profile, roster or bag")
    A.need(Game.save("File A",safe:true),"could not save the puzzle preparation") if marker==MARK
    File.binwrite("Data/alola-home6027-#{phase}.txt",[nonce,marker,6060,9].join(","))
    puts marker
  end
end
