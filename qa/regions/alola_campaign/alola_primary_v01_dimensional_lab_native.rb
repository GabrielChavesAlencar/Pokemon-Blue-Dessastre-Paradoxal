# frozen_string_literal: true
require_relative "alola_primary_v01_lush_totem_native"
require_relative "alola_primary_v01_dimensional_lab"

module AlolaPrimaryV01DimensionalLabProbe
  T=BlueAlolaV01DimensionalLab
  M=AlolaPrimaryV01LushTotemProbe
  L=AlolaPrimaryV01LushCorridorProbe
  R=AlolaPrimaryV01Route5StoryProbe
  S=AlolaPrimaryV01Route6CorridorProbe
  J=M::J
  H=M::H
  N=M::N
  A=M::A
  MARK="ALOLA_PRIMARY_V01_BURNET_DIMENSIONAL_LAB_NATIVE_OK"
  COLD="ALOLA_PRIMARY_V01_BURNET_DIMENSIONAL_LAB_REOPEN_OK"
  module Dialogue
    def say(text); J.show_for_qa { super(text) }; end
  end
  def self.walk(tag)
    id=if %w[north-ledge ledge-ranch].include?(tag)
      6014
    elsif tag=="r6-city"
      6015
    elsif tag=="heahea-lab"
      6002
    else
      6099
    end
    $player.autosave_steps=0
    File.readlines("Data/alola-primary-v01-dimension-#{tag}.csv",chomp:true).each do |row|
      dir,x,y=row.split(",").map { |v| Integer(v) }
      N.step(dir,[id,x,y])
    end
  end
  def self.port(key)
    mid,_,i,_,p,dir,_,a=T::PORTS.fetch(key)
    J::Y.action(i,dir,[mid,*p],a[1,3],a[4],timeout:75)
  end
  def self.act
    i,_,p,dir,*_=T::ACTORS.fetch(:burnet)
    at=[6099,*p]
    J::Y.action(i,dir,at,at,dir,timeout:155)
    T.outcome
  end
  def self.run(phase,nonce,saves,profile)
    AlolaPrimaryV01LillieProbe.ensure_stone_catalog
    A.need(BlueAlolaV01IkiGrandTrial.prepare_catalog! && T::M.prepare_catalog!,
      "Dimensional Lab needs story key items and regional machines")
    slot=File.expand_path(SaveData.get_full_path("File A"))
    A.need(File.dirname(slot).casecmp?(saves) && Dir.children(saves)==[File.basename(slot)],"Lab test save outside QA")
    old=File.binread(slot)
    data=SaveData.read_from_file(slot)
    A.need(SaveData.valid?(data),"lab needs an authentic Mallow story save")
    SaveData.mark_values_as_unloaded
    Game.load(data)
    AlolaIkiSeamSaveBoundary.install!
    $player.autosave_steps=0
    $game_system.encounter_disabled=true
    Input.singleton_class.prepend(J::DialogueInput)
    T.singleton_class.prepend(Dialogue)
    box=File.join(profile,phase+"-fence")
    Dir.mkdir(box)
    bag=T::M::INV.inventory
    A.need(T::M.lab_requested? && !$PokemonGlobal.surfing,"invalid lab prerequisite")
    if phase=="dimensional_lab_v01"
      A.need(A.position==[6048,17,49] && !T.researched?,"Dimensional Lab started at the wrong forest landmark")
      H.scene(box) do
        M.walk("mallow")
        L.walk("lush-return")
        L.port(:out_jungle)
        walk("north-ledge")
        A.need($game_map.terrain_tag(28,20).ledge,"Rota 5 downhill tile not using native ledge")
        N.step(2,[6014,28,21])
        A.need(!$game_player.can_move_in_direction?(8),"Rota 5 can climb the ledge backwards")
        walk("ledge-ranch")
        R.port(:into_ranch)
        S.walk("ranch-south")
        S.port(:into_route6)
        walk("r6-city")
        port(:into_city)
        walk("heahea-lab")
        port(:into_lab)
        walk("reception")
        port(:upper)
        walk("upper-research")
        A.need(act==:seen && act==:already_seen && T.researched?,"Burnet scene did not run once")
      end
      marker=MARK
    elsif phase=="dimensional_lab_v01_cold"
      A.need(A.position==[6099,13,27] && T.researched?,"lost Burnet scene on reopening")
      H.scene(box) do
        walk("research-return")
        port(:lower)
        walk("lobby-return")
        port(:out_lab)
        port(:into_lab)
        walk("reception")
        port(:upper)
        walk("upper-research")
        A.need(act==:already_seen,"Burnet replayed the story on return")
      end
      marker=COLD
    else
      raise "unknown Dimensional Lab phase"
    end
    A.need(A.position==[6099,13,27] && T::M::INV.inventory==bag && File.binread(slot)==old &&
      Dir.empty?(box) && !File.exist?("Data/Map6050.rxdata"),"lab modified earlier save or mounted Diglett early")
    A.need(Game.save("File A",safe:true),"could not save Dimensional Lab visit") if marker==MARK
    File.binwrite("Data/alola-home6027-#{phase}.txt",[nonce,marker,6099,7].join(","))
    puts marker
  end
end
