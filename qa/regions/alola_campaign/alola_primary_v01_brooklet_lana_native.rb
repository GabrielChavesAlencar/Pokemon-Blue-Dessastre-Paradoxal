# frozen_string_literal: true
require_relative "alola_primary_v01_route5_story_native"
require_relative "alola_primary_v01_brooklet_lana"

module AlolaPrimaryV01BrookletLanaProbe
  T=BlueAlolaV01BrookletLana
  Q=AlolaPrimaryV01Route5StoryProbe
  J=Q::J
  A=Q::A
  N=Q::N
  H=Q::H
  MARK="ALOLA_PRIMARY_V01_LANA_LAPRAS_NATIVE_OK"
  COLD="ALOLA_PRIMARY_V01_LANA_LAPRAS_REOPEN_OK"
  module Dialogue
    def say(line); J.show_for_qa { super(line) }; end
  end

  def self.walk(tag)
    $player.autosave_steps=0
    File.readlines("Data/alola-primary-v01-brooklet-#{tag}.csv",chomp:true).each do |row|
      d,x,y=row.split(",").map { |v| Integer(v) }
      N.step(d,[6045,x,y])
    end
  end

  def self.press(key,expected,moved:false)
    id,at,stand,d,*_=T::ACTORS.fetch(key)
    J::Y.action(id,d,[6045,*stand],[6045,*(moved ? at : stand)],d,timeout:80)
    A.need(T.outcome==expected,"Brooklet action #{key} produced #{T.outcome.inspect}")
  end

  def self.run(phase,nonce,saves,profile)
    AlolaPrimaryV01LillieProbe.ensure_stone_catalog
    A.need(BlueAlolaV01IkiGrandTrial.prepare_catalog!,"Ride Pager missing")
    slot=File.expand_path(SaveData.get_full_path("File A"))
    A.need(File.dirname(slot).casecmp?(saves) && Dir.children(saves)==[File.basename(slot)],"Brooklet save outside QA")
    old=File.binread(slot)
    data=SaveData.read_from_file(slot)
    A.need(SaveData.valid?(data),"invalid Route 5 predecessor")
    SaveData.mark_values_as_unloaded
    Game.load(data)
    A.need(T::R.ready? && !$PokemonGlobal.surfing && !$PokemonGlobal.diving,"invalid Brooklet start")
    AlolaIkiSeamSaveBoundary.install!
    $player.autosave_steps=0
    $game_system.encounter_disabled=true
    Input.singleton_class.prepend(J::DialogueInput)
    T.singleton_class.prepend(Dialogue)
    bag=T::R::INV.inventory
    before=$stats.surf_count
    box=File.join(profile,phase+"-fence")
    Dir.mkdir(box)
    if phase=="brooklet_lana_v01"
      A.need(A.position==[6045,55,8] && T.state==:new,"expected first Brooklet landing")
      H.scene(box) do
        walk("bridge-to-lana")
        walk("lana-to-pager")
        press(:register,:blocked)
        walk("pager-to-pier")
        press(:launch_second,:blocked)
        walk("pier-to-pager")
        walk("pager-to-lana")
        press(:greet,:greeted)
        walk("lana-to-pager")
        press(:register,:registered)
        press(:register,:already_registered)
        walk("pager-to-pier")
        press(:launch_second,:paddling,moved:true)
        A.need($PokemonGlobal.surfing,"Lapras did not start native movement")
        N.step(4,[6045,29,21])
        N.step(6,[6045,30,21])
        N.step(6,[6045,31,21])
        A.need(!$PokemonGlobal.surfing,"landfall did not clear native surf")
      end
      A.need($stats.surf_count==before+1,"Lapras start did not count exactly once")
      marker=MARK
    elsif phase=="brooklet_lana_v01_cold"
      A.need(A.position==[6045,31,21] && T.state==:lapras,"Lapras registration lost after reopen")
      H.scene(box) do
        walk("pier-to-pager")
        press(:register,:already_registered)
        walk("pager-to-pier")
      end
      A.need($stats.surf_count==before,"reopen replayed Lapras launch")
      marker=COLD
    else
      raise "unknown Brooklet Lana phase"
    end
    A.need(A.position==[6045,31,21] && T.state==:lapras && !$PokemonGlobal.surfing &&
      T::R::INV.inventory==bag && File.binread(slot)==old && Dir.empty?(box),"Brooklet changed bag or QA save boundary")
    A.need(Game.save("File A",safe:true),"could not save Lapras registration") if marker==MARK
    File.binwrite("Data/alola-home6027-#{phase}.txt",[nonce,marker,6045,4].join(","))
    puts marker
  end
end
