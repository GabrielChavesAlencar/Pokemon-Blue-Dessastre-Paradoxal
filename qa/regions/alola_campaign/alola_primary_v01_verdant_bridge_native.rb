# frozen_string_literal: true
require_relative "alola_primary_v01_verdant_second_den_native"

module AlolaPrimaryV01VerdantBridgeProbe
  D=BlueAlolaV01VerdantSecondDen
  O=BlueAlolaV01VerdantOffer
  G=AlolaPrimaryV01VerdantGalleryProbe
  A=BlueAlolaFirstHauPrimary
  H=AlolaPrimaryV01HauProbe
  N=AlolaHomeNative
  INV=BlueAlolaPrimaryHalaHandoff::REWARD
  WEST=[6032,5,15].freeze
  EAST=[6032,20,15].freeze
  HEIGHT=2
  MARK="ALOLA_PRIMARY_V01_VERDANT_BRIDGE_NATIVE_CENSUS_OK"
  COLD="ALOLA_PRIMARY_V01_VERDANT_BRIDGE_REOPEN_OK"

  def self.flag(x,y,dir)
    $game_player.passable?(x,y,dir) ? 1 : 0
  end

  def self.cross(from,to,dir,xs,receipt)
    A.need(A.position==from && $PokemonGlobal.bridge==0 && !$PokemonGlobal.surfing,"invalid deck approach")
    receipt << ["bank",from[1],0,flag(from[1],15,dir)]
    pbBridgeOn(HEIGHT)
    A.need($PokemonGlobal.bridge==HEIGHT,"native bridge height did not activate")
    xs.each do |x|
      N.step(dir,[6032,x,15])
      t=$game_map.terrain_tag(x,15,true)
      A.need(t && t.bridge && $PokemonGlobal.bridge==HEIGHT &&
        !$PokemonGlobal.surfing,"crossing did not stay on the authored elevated deck")
      receipt << ["deck",x,HEIGHT,flag(x,15,8),flag(x,15,2)]
    end
    N.step(dir,to)
    pbBridgeOff
    A.need(A.position==to && $PokemonGlobal.bridge==0,"native bridge did not clear at the opposite bank")
  ensure
    pbBridgeOff if $PokemonGlobal && $PokemonGlobal.bridge!=0
  end

  def self.run(phase,nonce,saves,profile)
    AlolaPrimaryV01LillieProbe.ensure_stone_catalog
    slot=File.expand_path(SaveData.get_full_path("File A"))
    A.need(File.dirname(slot).casecmp?(saves) && Dir.children(saves)==[File.basename(slot)],"Verdant bridge fixture outside QA")
    bytes=File.binread(slot)
    save=SaveData.read_from_file(slot)
    A.need(SaveData.valid?(save),"invalid Verdant bridge predecessor")
    SaveData.mark_values_as_unloaded
    Game.load(save)
    state=D.state
    A.need(state && state["won"] && O.verified_gallery? && !File.exist?("Data/Map6012.rxdata"),
      "bridge requires both authenticated trial wins with the Totem and Route 3 shut")
    AlolaIkiSeamSaveBoundary.install!
    fence=File.join(profile,phase+"-fence")
    Dir.mkdir(fence)
    $player.autosave_steps=0
    $game_system.encounter_disabled=true
    items=INV.inventory
    party=G.party_signature
    receipt=[]
    if phase=="verdant_bridge_v01"
      A.need(A.position==D::AT && $PokemonGlobal.bridge==0,"bridge needs the authentic second den save")
      H.scene(fence) do
        File.readlines("Data/alola-primary-v01-verdant-bridge.csv",chomp:true).each do |row|
          d,x,y=row.split(",").map { |v| Integer(v) }
          N.step(d,[6032,x,y])
        end
        cross(EAST,WEST,4,19.downto(6),receipt)
      end
      A.need(File.binread(slot)==bytes && Dir.empty?(fence) && Game.save("File A",safe:true),
        "bridge census could not save a fresh isolated bank checkpoint")
      marker=MARK
    else
      A.need(phase=="verdant_bridge_v01_cold" && A.position==WEST && $PokemonGlobal.bridge==0,
        "bank location/bridge height not restored")
      H.scene(fence) { cross(WEST,EAST,6,6.upto(19),receipt) }
      A.need(File.binread(slot)==bytes && Dir.empty?(fence),"cold bridge census wrote the save")
      marker=COLD
    end
    A.need(INV.inventory==items && G.party_signature==party && D.state==state && O.state["started"] &&
      receipt.length==15 && $PokemonGlobal.bridge==0,"bridge census touched unrelated state")
    File.binwrite("Data/alola-primary-v01-#{phase}-census.csv",receipt.map { |r| r.join(",") }.join("\n")+"\n")
    File.binwrite("Data/alola-home6027-#{phase}.txt",[nonce,marker,6032,1].join(","))
    puts marker
  end
end
