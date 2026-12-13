# frozen_string_literal: true
require_relative "alola_primary_v01_route3_hau_native"
require_relative "alola_primary_v01_route3_bridge"

module AlolaPrimaryV01Route3BridgeProbe
  B=BlueAlolaV01Route3Bridge
  H=AlolaPrimaryV01Route3HauProbe
  M=H::M
  J=H::J
  A=H::A
  N=H::N
  MID=[6012,30,27].freeze
  NORTH=[6012,30,24].freeze
  SOUTH=[6012,30,31].freeze
  MARK="ALOLA_PRIMARY_V01_ROUTE3_BRIDGE_NATIVE_OK"
  COLD="ALOLA_PRIMARY_V01_ROUTE3_BRIDGE_REOPEN_OK"

  def self.walk(tag)
    $player.autosave_steps=0
    File.readlines("Data/alola-primary-v01-route3-bridge-#{tag}.csv",chomp:true).each do |line|
      dir,x,y=line.split(",").map { |v| Integer(v) }
      N.step(dir,[6012,x,y])
    end
  end

  def self.deck_leg(ys,dir,bank)
    ys.each do |y|
      N.step(dir,[6012,30,y])
      A.need(B.deck?(30,y) && $PokemonGlobal.bridge==B::LEVEL &&
        $game_player.passable?(30,y,4) && !$game_player.passable?(29,y,4) &&
        !$game_player.passable?(31,y,6),"wooden crossing left its marked deck")
    end
    N.step(dir,bank) if bank
  end

  def self.run(phase,nonce,saves,profile)
    AlolaPrimaryV01LillieProbe.ensure_stone_catalog
    slot=File.expand_path(SaveData.get_full_path("File A"))
    A.need(File.dirname(slot).casecmp?(saves) && Dir.children(saves)==[File.basename(slot)],"Route 3 bridge save outside QA")
    before=File.binread(slot)
    data=SaveData.read_from_file(slot)
    A.need(SaveData.valid?(data),"invalid bridge predecessor")
    SaveData.mark_values_as_unloaded
    Game.load(data)
    A.need(B.released?,"bridge save did not follow Hau and Kukui")
    AlolaIkiSeamSaveBoundary.install!
    $player.autosave_steps=0
    $game_system.encounter_disabled=true
    B.install!
    box=File.join(profile,phase+"-fence")
    Dir.mkdir(box)
    story=H::T.state
    case phase
    when "route3_bridge_v01"
      A.need(A.position==H::S::BEACH,"wrong bridge start")
      J::H.scene(box) do
        M.port(:into_route)
        walk("north")
        A.need(A.position==NORTH && B.ready? && $PokemonGlobal.bridge==B::LEVEL,"wrong north bridge bank")
        field=H::T::FIELD
        previous=$PokemonGlobal.instance_variable_get(field)
        begin
          $PokemonGlobal.instance_variable_set(field,story.merge("rival"=>"won").freeze)
          B.sync!
          A.need(!$game_player.passable?(30,24,2) && $PokemonGlobal.bridge==0,
            "walkable bridge let the player skip Kukui's objective")
        ensure
          $PokemonGlobal.instance_variable_set(field,previous)
          B.sync!
        end
        deck_leg(25..30,2,SOUTH)
        walk("south-limit")
        A.need(A.position==[6012,33,42] && $PokemonGlobal.bridge==0,
          "bridge height leaked into the southern stretch")
        walk("south-back")
        deck_leg(30.downto(27),8,nil)
      end
      A.need(A.position==MID && H::T.state==story && File.binread(slot)==before && Dir.empty?(box),
        "Route 3 bridge edited the predecessor")
      A.need(Game.save("File A",safe:true),"could not save midspan")
      marker=MARK
    when "route3_bridge_v01_cold"
      A.need(A.position==MID && $PokemonGlobal.bridge==B::LEVEL,"bridge height lost on reopen")
      J::H.scene(box) do
        deck_leg(26.downto(25),8,NORTH)
        walk("north-back")
        A.need($PokemonGlobal.bridge==0,"north bank left the bridge active away from its edges")
        M.port(:into_meadow)
      end
      A.need(A.position==H::S::BEACH && H::T.state==story && File.binread(slot)==before &&
        Dir.empty?(box) && $PokemonGlobal.bridge==0,"cold bridge changed a save or leaked height")
      marker=COLD
    else
      raise "unknown Route 3 bridge phase"
    end
    File.binwrite("Data/alola-home6027-#{phase}.txt",[nonce,marker,A.position[0],6].join(","))
    puts marker
  end
end
