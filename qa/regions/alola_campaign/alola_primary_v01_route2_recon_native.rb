# frozen_string_literal: true
require_relative "alola_primary_v01_berry_fields_items_native"
require_relative "alola_primary_v01_route2_recon"

module AlolaPrimaryV01Route2ReconProbe
  Q=BlueAlolaV01Route2Recon
  G=BlueAlolaV01BigWaveSkull
  A=BlueAlolaFirstHauPrimary
  H=AlolaPrimaryV01HauProbe
  N=AlolaHomeNative
  B=AlolaPrimaryV01Route2BeachProbe
  INV=BlueAlolaPrimaryHalaHandoff::REWARD
  APPROACH=[6011,21,11].freeze
  TRIGGER=[6011,21,10].freeze
  NORTH=[6011,34,3].freeze
  MARK="ALOLA_PRIMARY_V01_ROUTE2_RECON_DIALOGUE_NATIVE_OK"
  COLD="ALOLA_PRIMARY_V01_ROUTE2_RECON_REOPEN_OK"
  def self.walk(tag)
    File.readlines("Data/alola-primary-v01-route2-recon-#{tag}.csv",chomp:true).each do |row|
      d,id,x,y=row.split(",").map { |v| Integer(v) }
      N.step(d,[id,x,y])
    end
  end
  def self.closed?
    $game_map.map_id==6011 && $game_map.events.keys.sort==[1,20,21,22,23,24] &&
      [6012,6032].all? { |id| !File.exist?("Data/Map#{id}.rxdata") }
  end
  def self.run(phase,nonce,saves,profile)
    AlolaPrimaryV01LillieProbe.ensure_stone_catalog
    slot=File.expand_path(SaveData.get_full_path("File A"))
    A.need(File.dirname(slot).casecmp?(saves) && Dir.children(saves)==[File.basename(slot)],"invalid Recon save directory")
    bytes=File.binread(slot)
    data=SaveData.read_from_file(slot)
    A.need(SaveData.valid?(data),"invalid Recon fixture")
    SaveData.mark_values_as_unloaded
    Game.load(data)
    Q.install!
    AlolaIkiSeamSaveBoundary.install!
    $player.autosave_steps=0
    $game_system.encounter_disabled=true
    fence=File.join(profile,phase+"-fence")
    Dir.mkdir(fence)
    lines=[]
    battles=0
    Q.define_singleton_method(:say) { |line| lines << line }
    EventHandlers.add(:on_end_battle,:alola_primary_v01_recon_probe_no_battle,proc { |*_| battles+=1 })
    inv=INV.inventory
    roster=Marshal.dump($player.party)
    A.need(closed? && Q.state && Q::PAIRS=={"ULTRA_SUN"=>%w[Dulse Zossie],"ULTRA_MOON"=>%w[Phyco Soliera]},
      "Recon initial contract or other map gate drifted")
    if phase=="route2_recon_v01"
      A.need(A.position==B::R && !Q.state["seen"],"wrong Recon predecessor")
      H.scene(fence) do
        walk("approach")
        $game_player.turn_generic(8)
        A.need(lines.empty? && !Q.play(nil),"turning or a direct invocation ran the story")
        owner=$PokemonGlobal
        receipt=owner.instance_variable_get(G::FIELD)
        owner.instance_variable_set(G::FIELD,nil)
        N.step(8,TRIGGER)
        A.need(lines.empty? && !Q.state,"Recon fired before authentic Beach victory")
        N.step(2,APPROACH)
        owner.instance_variable_set(G::FIELD,receipt)
        N.step(8,TRIGGER)
        selected=Q.state
        A.need(selected && selected["seen"] && selected["cast"]==Q::PAIRS.fetch(selected["edition"]) &&
          lines.map { |s| s.split(":").first }==selected["cast"],"wrong native edition or scene did not fire")
        walk("north")
      end
      A.need(A.position==NORTH && closed? && File.binread(slot)==bytes && Dir.empty?(fence) &&
        INV.inventory==inv && Marshal.dump($player.party)==roster && battles==0 &&
        Game.save("File A",safe:true),"Recon altered rewards, party, battle, door or save boundaries")
      marker=MARK
    else
      A.need(phase=="route2_recon_v01_cold" && A.position==NORTH && Q.state["seen"],"Recon state not restored")
      H.scene(fence) do
        walk("back")
        N.step(8,TRIGGER)
        walk("north")
      end
      A.need(lines.empty? && battles==0 && closed? && File.binread(slot)==bytes &&
        Dir.empty?(fence) && INV.inventory==inv && Marshal.dump($player.party)==roster,
        "Recon dialogue repeated or opened another map after reopen")
      marker=COLD
    end
    File.binwrite("Data/alola-home6027-#{phase}.txt",[nonce,marker,6011,1].join(","))
    puts marker
  ensure
    EventHandlers.remove(:on_end_battle,:alola_primary_v01_recon_probe_no_battle)
  end
end
