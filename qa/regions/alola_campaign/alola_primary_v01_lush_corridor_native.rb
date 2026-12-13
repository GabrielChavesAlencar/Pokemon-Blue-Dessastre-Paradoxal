# frozen_string_literal: true
require_relative "alola_primary_v01_dividing_peak_native"
require_relative "alola_primary_v01_lush_corridor"

module AlolaPrimaryV01LushCorridorProbe
  T=BlueAlolaV01LushCorridor
  P=AlolaPrimaryV01DividingPeakProbe
  J=P::J
  H=P::H
  N=P::N
  A=P::A
  MARK="ALOLA_PRIMARY_V01_COLRESS_LUSH_NATIVE_OK"
  COLD="ALOLA_PRIMARY_V01_COLRESS_LUSH_REOPEN_OK"
  module Dialogue
    def say(line); J.show_for_qa { super(line) }; end
  end
  def self.walk(tag)
    m=tag.start_with?("r8") ? 6017 : (tag.start_with?("r5") ? 6014 : 6048)
    $player.autosave_steps=0
    File.readlines("Data/alola-primary-v01-lush-#{tag}.csv",chomp:true).each do |row|
      d,x,y=row.split(",").map { |v| Integer(v) }
      N.step(d,[m,x,y])
    end
  end
  def self.press(key)
    mid,_,i,_,stand,dir,*_=T::ACTORS.fetch(key)
    at=[mid,*stand]
    J::Y.action(i,dir,at,at,dir,timeout:100)
    T.outcome
  end
  def self.port(key,blocked:false)
    mid,_,i,_,stand,dir,_,a=T::PORTS.fetch(key)
    at=[mid,*stand]
    J::Y.action(i,dir,at,blocked ? at : a[1,3],blocked ? dir : a[4],timeout:85)
  end
  def self.run(phase,nonce,saves,profile)
    AlolaPrimaryV01LillieProbe.ensure_stone_catalog
    old_tm=GameData::Item.get(:TM43).move
    A.need(BlueAlolaV01IkiGrandTrial.prepare_catalog! && T.prepare_catalog!,
      "regional Flame Charge TM catalog missing")
    slot=File.expand_path(SaveData.get_full_path("File A"))
    A.need(File.dirname(slot).casecmp?(saves) && Dir.children(saves)==[File.basename(slot)],"Lush Jungle save outside QA")
    old=File.binread(slot)
    data=SaveData.read_from_file(slot)
    A.need(SaveData.valid?(data),"Lush Jungle needs authentic Route 8 receipt")
    SaveData.mark_values_as_unloaded
    Game.load(data)
    AlolaIkiSeamSaveBoundary.install!
    $player.autosave_steps=0
    $game_system.encounter_disabled=true
    Input.singleton_class.prepend(J::DialogueInput)
    T.singleton_class.prepend(Dialogue)
    box=File.join(profile,phase+"-fence")
    Dir.mkdir(box)
    bag=T::INV.inventory
    if phase=="lush_corridor_v01"
      A.need(A.position==[6017,48,13] && T.stage==0 && bag.fetch(T::TM,0)==0,
        "Colress scene does not begin on the new route")
      H.scene(box) do
        walk("r8-colress")
        A.need(press(:colress)==:given && press(:colress)==:already_given,
          "regional TM43 not delivered once")
        walk("r8-r5")
        port(:north_five)
        walk("r5-upper")
        port(:into_jungle)
        walk("lush-mallow")
        A.need(press(:mallow)==:awaiting_trial,"Mallow trial opened before build")
      end
      A.need(T::INV.inventory==bag.merge(T::TM=>1),"Colress affected another machine or item")
      marker=MARK
    elsif phase=="lush_corridor_v01_cold"
      A.need(A.position==[6048,16,49] && T.stage==2 && bag.fetch(T::TM,0)==1,
        "Lush Jungle reopened without Colress receipt")
      H.scene(box) do
        walk("lush-return")
        port(:out_jungle)
        walk("r5-return")
        port(:into_eight)
        port(:north_five)
        walk("r5-upper")
        port(:into_jungle)
        walk("lush-mallow")
      end
      A.need(T::INV.inventory==bag,"cold travel reissued the machine")
      marker=COLD
    else
      raise "unknown Lush access phase"
    end
    A.need(A.position==[6048,16,49] && T.stage==2 && GameData::Item.get(:TM43).move==old_tm &&
      GameData::Item.get(T::TM).move==:FLAMECHARGE && File.binread(slot)==old &&
      Dir.empty?(box) && !File.exist?("Data/Map6050.rxdata"),
      "Lush Jungle altered stock TM43, prior save, or unmounted corridor")
    A.need(Game.save("File A",safe:true),"could not store Lush Jungle arrival") if marker==MARK
    File.binwrite("Data/alola-home6027-#{phase}.txt",[nonce,marker,6048,5].join(","))
    puts marker
  end
end
