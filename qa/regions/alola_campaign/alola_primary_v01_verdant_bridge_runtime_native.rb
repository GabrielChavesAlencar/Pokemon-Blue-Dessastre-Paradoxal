# frozen_string_literal: true
require_relative "alola_primary_v01_verdant_bridge_native"
require_relative "alola_primary_v01_verdant_bridge_runtime"

module AlolaPrimaryV01VerdantBridgeRuntimeProbe
  B=BlueAlolaV01VerdantBridge
  P=AlolaPrimaryV01VerdantBridgeProbe
  D=BlueAlolaV01VerdantSecondDen
  A=BlueAlolaFirstHauPrimary
  H=AlolaPrimaryV01HauProbe
  N=AlolaHomeNative
  G=AlolaPrimaryV01VerdantGalleryProbe
  INV=BlueAlolaPrimaryHalaHandoff::REWARD
  MIDDLE=[6032,12,15].freeze
  MARK="ALOLA_PRIMARY_V01_VERDANT_BRIDGE_RUNTIME_OK"
  COLD="ALOLA_PRIMARY_V01_VERDANT_BRIDGE_MIDSPAN_REOPEN_OK"

  def self.walk(dir,xs)
    xs.each do |x|
      p=[6032,x,15]
      N.step(dir,p)
      if B.deck?(x,15)
        A.need($PokemonGlobal.bridge==B::LEVEL && !$PokemonGlobal.surfing &&
          !$game_player.passable?(x,15,8) && !$game_player.passable?(x,15,2),
          "wrong bridge height or open side at #{p.inspect}")
      else
        A.need($PokemonGlobal.bridge==0,"bridge height leaked onto a bank")
      end
    end
  end

  def self.run(phase,nonce,saves,profile)
    AlolaPrimaryV01LillieProbe.ensure_stone_catalog
    slot=File.expand_path(SaveData.get_full_path("File A"))
    A.need(File.dirname(slot).casecmp?(saves) && Dir.children(saves)==[File.basename(slot)],"bridge runtime fixture outside QA")
    bytes=File.binread(slot)
    save=SaveData.read_from_file(slot)
    A.need(SaveData.valid?(save),"bridge runtime predecessor invalid")
    SaveData.mark_values_as_unloaded
    Game.load(save)
    A.need(B.gallery? && D.state && D.state["won"] && !File.exist?("Data/Map6012.rxdata"),
      "bridge runtime requires authentic dual victory with other areas closed")
    AlolaIkiSeamSaveBoundary.install!
    fence=File.join(profile,phase+"-fence")
    Dir.mkdir(fence)
    $player.autosave_steps=0
    $game_system.encounter_disabled=true
    items=INV.inventory
    party=G.party_signature
    if phase=="verdant_bridge_runtime_v01"
      A.need(A.position==P::WEST && $PokemonGlobal.bridge==0,"bridge runtime needs authentic west-bank fixture")
      B.install!
      H.scene(fence) do
        walk(6,6.upto(6))
        N.step(8,[6032,6,15],false)
        N.step(2,[6032,6,15],false)
        walk(6,7.upto(19))
        N.step(8,[6032,19,15],false)
        N.step(2,[6032,19,15],false)
        walk(6,[20])
        walk(4,19.downto(12))
      end
      A.need(A.position==MIDDLE && $PokemonGlobal.bridge==B::LEVEL && File.binread(slot)==bytes && Dir.empty?(fence) &&
        Game.save("File A",safe:true),"bridge could not save midspan safely")
      marker=MARK
    else
      A.need(phase=="verdant_bridge_runtime_v01_cold" && A.position==MIDDLE && $PokemonGlobal.bridge==B::LEVEL,
        "bridge height or midspan was lost on cold boot")
      B.install!
      H.scene(fence) do
        walk(4,11.downto(5))
        walk(6,6.upto(20))
      end
      A.need(A.position==P::EAST && $PokemonGlobal.bridge==0 && File.binread(slot)==bytes && Dir.empty?(fence),
        "bridge cold crossing did not clear height or wrote the fixture")
      marker=COLD
    end
    A.need(INV.inventory==items && G.party_signature==party && D.state["won"],"bridge runtime changed trial, team or inventory")
    File.binwrite("Data/alola-home6027-#{phase}.txt",[nonce,marker,6032,1].join(","))
    puts marker
  end
end
