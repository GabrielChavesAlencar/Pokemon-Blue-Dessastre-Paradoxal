# frozen_string_literal: true
require_relative "alola_primary_v01_schoolyard_native"
require_relative "alola_primary_v01_school_story"
require_relative "alola_primary_v01_school_gifts"
require_relative "alola_primary_v01_school_wild"

module AlolaPrimaryV01SchoolEntryProbe
  Y=AlolaPrimaryV01SchoolyardProbe
  C=BlueAlolaV01OutskirtsCenter
  W=AlolaPrimaryV01OutskirtsCenterProbe
  S=BlueAlolaV01School
  F=BlueAlolaV01SchoolWild
  N=AlolaHomeNative
  A=BlueAlolaFirstHauPrimary
  H=AlolaPrimaryV01HauProbe
  MARK="ALOLA_PRIMARY_V01_SCHOOL_INTERIOR_ENTRY_NATIVE_OK"
  COLD="ALOLA_PRIMARY_V01_SCHOOL_INTERIOR_ENTRY_REOPEN_OK"
  SIDE_IN=[6095,4,10].freeze
  STAIRS=[6095,28,6].freeze
  POTION=[6030,23,16].freeze
  HOST=[6030,26,24].freeze

  class << self
    attr_accessor :messages
  end

  module NativeText
    def pbMessage(line,*args,**kw,&block)
      messages=AlolaPrimaryV01SchoolEntryProbe.messages
      return super unless messages
      messages << line
      0
    end
    private :pbMessage
  end

  def self.leg(tag)
    File.readlines("Data/alola-primary-v01-school-entry-#{tag}.csv",chomp:true).each do |line|
      d,id,x,y=line.split(",").map { |v| Integer(v) }
      N.step(d,[id,x,y])
    end
  end

  def self.run(phase,nonce,saves,profile)
    AlolaPrimaryV01LillieProbe.ensure_stone_catalog
    slot=File.expand_path(SaveData.get_full_path("File A"))
    A.need(File.dirname(slot).casecmp?(saves) && Dir.children(saves)==[File.basename(slot)],"School source outside disposable profile")
    prior_file=File.binread(slot)
    save=SaveData.read_from_file(slot)
    A.need(SaveData.valid?(save),"School entry source save invalid")
    SaveData.mark_values_as_unloaded
    Game.load(save)
    box=File.join(profile,phase+"-fence")
    Dir.mkdir(box)
    AlolaIkiSeamSaveBoundary.install!
    Object.prepend(NativeText)
    self.messages=[]
    grass="Data/alola-primary-v01-school-entry-grass.csv"
    blocked=File.readlines("Data/alola-primary-v01-school-entry-grass-reserved.csv",chomp:true)
      .map { |l| l.split(",").map { |x| Integer(x) } }
    F.load_coordinates(grass,reserved:blocked)
    F.install!
    A.need(C.visited? && W.checkpoint==[*C::COUNTER,8] && !File.exist?("Data/Map6001.rxdata") &&
      !$PokemonGlobal.instance_variable_get(S::WINS),"School trial or city unexpectedly active")
    if phase=="school_entry_v01"
      A.need(A.position==Y::SIDE && !S.welcomed? && !S.announced?,"wrong School entry baseline")
      H.scene(box) do
        $player.autosave_steps=0
        $game_system.encounter_disabled=true
        Y.action(2,8,Y::SIDE,Y::SIDE,8)
        leg("side-host")
        Y.action(4,6,HOST,HOST,6)
        A.need(S.welcomed? && !S.announced? && messages.size>=1,"authentic School welcome did not unlock lateral")
        leg("host-potion")
        qty=$bag.quantity(:POTION)
        Y.action(103,4,POTION,POTION,4)
        A.need($bag.quantity(:POTION)==qty+1 && $game_self_switches[[6030,103,"A"]],"native School potion not awarded")
        leg("potion-grass")
        A.need(F.rows_here && F.rows_here.sum(&:first)==100,"native School grass table missing")
        actual=120.times.map { $PokemonEncounters.choose_wild_pokemon(:Land) }
        A.need(actual.all? { |species,level| species && (5..8).include?(level) } &&
          actual.map(&:first).uniq.sort==F.rows_here.map { |row| row[1] }.sort,
          "native School table did not yield all intended forms and levels")
        leg("grass-side")
        Y.action(2,8,Y::SIDE,SIDE_IN,6)
        leg("side-stairs")
        Y.action(3,6,STAIRS,STAIRS,6)
        A.need(!S.announced? && !$PokemonGlobal.instance_variable_get(S::WINS),"School stairs opened early")
      end
      A.need(File.binread(slot)==prior_file && Dir.empty?(box) && Game.save("File A",safe:true),
        "School entry proof escaped its isolated save")
      marker=MARK
    else
      A.need(phase=="school_entry_v01_cold" && A.position==STAIRS && S.welcomed? && !S.announced? &&
        $game_self_switches[[6030,103,"A"]],"School welcome, pickup or floor did not reopen")
      H.scene(box) do
        leg("stairs-side")
        Y.action(1,4,SIDE_IN,Y::SIDE,2)
      end
      A.need(File.binread(slot)==prior_file && Dir.empty?(box) && W.checkpoint==[*C::COUNTER,8],
        "School entry reopen changed the save or Centre checkpoint")
      marker=COLD
    end
    File.binwrite("Data/alola-home6027-#{phase}.txt",[nonce,marker,A.position[0],1].join(","))
    puts marker
  end
end
