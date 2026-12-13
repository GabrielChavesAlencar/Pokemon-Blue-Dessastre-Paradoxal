# frozen_string_literal: true
require_relative "alola_primary_v01_wela_trial_native"
require_relative "alola_primary_v01_dividing_peak"

module AlolaPrimaryV01DividingPeakProbe
  T=BlueAlolaV01DividingPeak
  U=AlolaPrimaryV01WelaSummitProbe
  V=AlolaPrimaryV01WelaCorridorProbe
  J=U::J
  A=U::A
  H=U::H
  N=U::N
  MARK="ALOLA_PRIMARY_V01_MOHN_DIVIDING_PEAK_NATIVE_OK"
  COLD="ALOLA_PRIMARY_V01_MOHN_DIVIDING_PEAK_REOPEN_OK"
  module Dialogue
    def say(line); J.show_for_qa { super(line) }; end
  end
  def self.walk(tag)
    m=tag.start_with?("wela") ? 6046 : (tag.start_with?("r7") ? 6016 : (tag.start_with?("r8") ? 6017 : 6047))
    $player.autosave_steps=0
    File.readlines("Data/alola-primary-v01-dividing-#{tag}.csv",chomp:true).each do |row|
      d,x,y=row.split(",").map { |v| Integer(v) }
      N.step(d,[m,x,y])
    end
  end
  def self.press(key)
    mid,_,id,_,point,dir,*_=T::ACTORS.fetch(key)
    at=[mid,*point]
    J::Y.action(id,dir,at,at,dir,timeout:120)
    T.outcome
  end
  def self.port(key,blocked:false)
    mid,_,id,_,point,dir,_,data=T::PORTS.fetch(key)
    at=[mid,*point]
    J::Y.action(id,dir,at,blocked ? at : data[1,3],blocked ? dir : data[4],timeout:90)
  end
  def self.run(phase,nonce,saves,profile)
    AlolaPrimaryV01LillieProbe.ensure_stone_catalog
    A.need(BlueAlolaV01IkiGrandTrial.prepare_catalog!,"Ride Pager missing")
    slot=File.expand_path(SaveData.get_full_path("File A"))
    A.need(File.dirname(slot).casecmp?(saves) && Dir.children(saves)==[File.basename(slot)],"Peak save outside QA")
    old=File.binread(slot)
    data=SaveData.read_from_file(slot)
    A.need(SaveData.valid?(data),"Peak needs a valid Wela outcome")
    SaveData.mark_values_as_unloaded
    Game.load(data)
    AlolaIkiSeamSaveBoundary.install!
    $player.autosave_steps=0
    $game_system.encounter_disabled=true
    Input.singleton_class.prepend(J::DialogueInput)
    T.singleton_class.prepend(Dialogue)
    bag=T::W::INV.inventory
    box=File.join(profile,phase+"-fence")
    Dir.mkdir(box)
    if phase=="dividing_peak_v01"
      A.need(A.position==[6046,51,10] && T.state==0,"expected Kiawe receipt, not the tunnel")
      H.scene(box) do
        U.walk("return-captain")
        U.port(:b_down)
        walk("wela-upper-return")
        U.port(:a_down)
        walk("wela-slope-return")
        V.port(:out_wela)
        walk("r7-mohn")
        A.need(press(:mohn)==:seen && press(:mohn)==:already_seen,"Mohn intro was missing or repeated")
        walk("r7-guard")
        A.need(press(:guard)==:open,"guide did not release the corridor")
        walk("r7-cave")
        port(:into_cave)
        walk("cave-north")
        port(:into_eight,blocked:true)
        walk("cave-recon")
        A.need(press(:recon)==:recon_left,"Ultra Recon did not end the tunnel scene")
        walk("recon-north")
        port(:into_eight)
        walk("r8-first")
      end
      marker=MARK
    elsif phase=="dividing_peak_v01_cold"
      A.need(A.position==[6017,48,13] && T.state==3,"Route 8 or scene did not survive reopening")
      H.scene(box) do
        walk("r8-return")
        port(:out_eight)
        port(:into_eight)
        walk("r8-first")
      end
      marker=COLD
    else
      raise "unknown Dividing Peak phase"
    end
    A.need(A.position==[6017,48,13] && T.state==3 && T::W::INV.inventory==bag &&
      File.binread(slot)==old && Dir.empty?(box) && !File.exist?("Data/Map6048.rxdata"),
      "tunnel phase touched prior saves, treasure, or unmounted Lush Jungle")
    A.need(Game.save("File A",safe:true),"could not save Route 8 arrival") if marker==MARK
    File.binwrite("Data/alola-home6027-#{phase}.txt",[nonce,marker,6017,5].join(","))
    puts marker
  end
end
