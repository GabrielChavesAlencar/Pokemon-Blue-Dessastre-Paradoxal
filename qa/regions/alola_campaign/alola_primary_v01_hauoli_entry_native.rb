# frozen_string_literal: true
require_relative "alola_primary_v01_school_exit_native"

module AlolaPrimaryV01HauoliEntryProbe
  X=BlueAlolaV01SchoolExit
  C=BlueAlolaV01OutskirtsCenter
  W=AlolaPrimaryV01OutskirtsCenterProbe
  E=AlolaPrimaryV01SchoolExitProbe
  Y=AlolaPrimaryV01SchoolyardProbe
  H=AlolaPrimaryV01HauProbe
  N=AlolaHomeNative
  A=BlueAlolaFirstHauPrimary
  CITY=[6001,84,29].freeze
  ROUTE=[6010,3,54].freeze
  BEACH=[6001,80,35].freeze
  NORTH=[6001,11,1].freeze
  MARK="ALOLA_PRIMARY_V01_APPROVED_HAUOLI_ENTRY_NATIVE_OK"
  COLD="ALOLA_PRIMARY_V01_APPROVED_HAUOLI_ENTRY_REOPEN_OK"

  def self.leg(tag)
    File.readlines("Data/alola-primary-v01-hauoli-entry-#{tag}.csv",chomp:true).each do |line|
      d,id,x,y=line.split(",").map { |v| Integer(v) }
      N.step(d,[id,x,y])
    end
  end

  def self.run(phase,nonce,saves,profile)
    AlolaPrimaryV01LillieProbe.ensure_stone_catalog
    slot=File.expand_path(SaveData.get_full_path("File A"))
    A.need(File.dirname(slot).casecmp?(saves) && Dir.children(saves)==[File.basename(slot)],"City save outside its proof")
    bytes=File.binread(slot)
    save=SaveData.read_from_file(slot)
    A.need(SaveData.valid?(save),"City source save invalid")
    SaveData.mark_values_as_unloaded
    Game.load(save)
    box=File.join(profile,phase+"-fence")
    Dir.mkdir(box)
    AlolaIkiSeamSaveBoundary.install!
    A.need(X.ready? && C.visited? && W.checkpoint==[*C::COUNTER,8] &&
      !File.exist?("Data/Map6011.rxdata") && !File.exist?("Data/Map6029.rxdata"),"need real Tauros guard and closed Route2")
    bag=BlueAlolaPrimaryHalaHandoff::REWARD.inventory
    if phase=="hauoli_entry_v01"
      A.need(A.position==E::TAUROS_AT,"wrong Hauoli entry start")
      H.scene(box) do
        $player.autosave_steps=0
        $game_system.encounter_disabled=true
        N.step(4,ROUTE)
        r=$PokemonGlobal.instance_variable_get(X::FIELD)
        $PokemonGlobal.instance_variable_set(X::FIELD,nil)
        Y.action(15,4,ROUTE,ROUTE,4)
        A.need(!X.ready?,"Hauoli accepted missing exit proof")
        $PokemonGlobal.instance_variable_set(X::FIELD,r)
        Y.action(15,4,ROUTE,CITY,4)
        leg("north")
        A.need(A.position==NORTH && $game_map.events.keys==[1],"Route2 or unrelated City event was loaded")
        $game_player.turn_generic(8)
        A.need(!$game_player.check_event_trigger_there([0]),"Out-of-order Route2 trigger exists")
        leg("north-back")
        leg("beach")
        A.need(A.position==BEACH,"native city remained inaccessible")
      end
      A.need(Dir.empty?(box) && File.binread(slot)==bytes &&
        BlueAlolaPrimaryHalaHandoff::REWARD.inventory==bag && Game.save("File A",safe:true),
        "City proof modified another save or inventory")
      marker=MARK
    else
      A.need(phase=="hauoli_entry_v01_cold" && A.position==BEACH,"Hauoli beach did not reopen")
      H.scene(box) do
        leg("back")
        Y.action(1,6,CITY,ROUTE,6)
        N.step(6,E::TAUROS_AT)
      end
      A.need(Dir.empty?(box) && X.ready? && W.checkpoint==[*C::COUNTER,8] &&
        File.binread(slot)==bytes && BlueAlolaPrimaryHalaHandoff::REWARD.inventory==bag,
        "City return invalidated background story or save")
      marker=COLD
    end
    File.binwrite("Data/alola-home6027-#{phase}.txt",[nonce,marker,A.position[0],1].join(","))
    puts marker
  end
end
