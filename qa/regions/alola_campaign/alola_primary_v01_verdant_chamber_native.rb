# frozen_string_literal: true
require_relative "alola_primary_v01_verdant_final_den_native"
require_relative "alola_primary_v01_verdant_chamber"

module AlolaPrimaryV01VerdantChamberProbe
  A=BlueAlolaFirstHauPrimary
  C=BlueAlolaV01VerdantChamber
  D=BlueAlolaV01VerdantFinalDen
  K=BlueAlolaV01VerdantSkull
  H=AlolaPrimaryV01HauProbe
  N=AlolaHomeNative
  Y=AlolaPrimaryV01SchoolyardProbe
  G=AlolaPrimaryV01VerdantGalleryProbe
  INV=BlueAlolaPrimaryHalaHandoff::REWARD
  FRONT=[C::GALLERY,*C::FRONT].freeze
  ARRIVAL=[C::MAP,*C::ARRIVAL].freeze
  PEDESTAL=[C::MAP,*C::PEDESTAL].freeze
  MARK="ALOLA_PRIMARY_V01_VERDANT_CHAMBER_ROUNDTRIP_OK"
  COLD="ALOLA_PRIMARY_V01_VERDANT_CHAMBER_REOPEN_OK"

  def self.walk(tag)
    File.readlines("Data/alola-primary-v01-verdant-chamber-#{tag}.csv",chomp:true).each do |row|
      dir,id,x,y=row.split(",").map { |v| Integer(v) }
      N.step(dir,[id,x,y])
    end
  end

  def self.enter
    Y.action(7,8,FRONT,ARRIVAL,8,timeout:80)
  end

  def self.leave
    Y.action(1,2,ARRIVAL,FRONT,2,timeout:80)
  end

  def self.inspect_pedestal
    walk("in")
    $game_player.turn_generic(8)
    A.need(A.position==PEDESTAL && $game_map.events.keys==[1] && C.chamber? &&
      !$game_temp.in_battle && !$game_player.check_event_trigger_there([0]),
      "the pedestal started something before Totem has been staged")
    walk("out")
  end

  def self.run(phase,nonce,saves,profile)
    AlolaPrimaryV01LillieProbe.ensure_stone_catalog
    slot=File.expand_path(SaveData.get_full_path("File A"))
    A.need(File.dirname(slot).casecmp?(saves) && Dir.children(saves)==[File.basename(slot)],
      "Verdant chamber save outside QA")
    bytes=File.binread(slot)
    save=SaveData.read_from_file(slot)
    A.need(SaveData.valid?(save),"Verdant chamber predecessor invalid")
    SaveData.mark_values_as_unloaded
    Game.load(save)
    A.need(C.ready? && C.chamber? && BlueAlolaV01VerdantOffer.verified_gallery? &&
      !File.exist?("Data/Map6012.rxdata"),"chamber requires last-den victory and a sealed Route 3")
    AlolaIkiSeamSaveBoundary.install!
    K.install!
    fence=File.join(profile,phase+"-fence")
    Dir.mkdir(fence)
    $player.autosave_steps=0
    $game_system.encounter_disabled=true
    party=G.party_signature
    items=INV.inventory
    money=$player.money
    final=D.state
    lines=[]
    C.define_singleton_method(:say) { |line| lines << line }
    if phase=="verdant_chamber_v01"
      A.need(A.position==D::AT,"chamber must start with the native final den save")
      H.scene(fence) do
        walk("gallery")
        A.need(!C.can_enter?,"chamber allowed direct call")
        previous=$PokemonGlobal.instance_variable_get(D::FIELD)
        begin
          $PokemonGlobal.instance_variable_set(D::FIELD,nil)
          Y.action(7,8,FRONT,FRONT,8)
          A.need(lines.one? && !C.ready?,"chamber allowed entry before the final win")
        ensure
          $PokemonGlobal.instance_variable_set(D::FIELD,previous)
        end
        enter
        inspect_pedestal
        leave
        enter
      end
      A.need(A.position==ARRIVAL && D.state==final && G.party_signature==party && INV.inventory==items &&
        $player.money==money && File.binread(slot)==bytes && Dir.empty?(fence) &&
        Game.save("File A",safe:true),"chamber roundtrip changed the save boundary or player data")
      marker=MARK
    else
      A.need(phase=="verdant_chamber_v01_cold" && A.position==ARRIVAL && $game_player.direction==8,
        "chamber save did not reopen on the expected stairs")
      H.scene(fence) do
        inspect_pedestal
        leave
      end
      A.need(A.position==FRONT && D.state==final && G.party_signature==party && INV.inventory==items &&
        $player.money==money && File.binread(slot)==bytes && Dir.empty?(fence) && lines.empty?,
        "chamber return on reopen altered the saved state")
      marker=COLD
    end
    File.binwrite("Data/alola-home6027-#{phase}.txt",[nonce,marker,C::MAP,1].join(","))
    puts marker
  end
end
