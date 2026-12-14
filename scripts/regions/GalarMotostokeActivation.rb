# Candidate-only activation bridge; bind the signed world and its scoped native rival.
module BlueGalarMotostokeActivation
  SOURCES=%w[GalarNativeActionTransit.rb GalarSouthTrail.rb GalarMeetupGift.rb
    GalarMotostokeCityBridge.rb GalarMotostokeFirstVisit.rb GalarMotostokeLift.rb
    GalarMotostokeEntry.rb GalarBudewFirstNight.rb GalarMotostokeCeremony.rb
    GalarMotostokeArenaGate.rb GalarCeremonyTransitBinding.rb GalarMotostokeHopOpponent.rb GalarSouthernCampaignBinding.rb].freeze
  def self.prepare(read:,load_source:,decode:,isolated:,world:,revision:,manifest_pin:)
    return nil unless [read,load_source,decode,isolated].all?{|fn| fn.is_a?(Proc)}&&isolated.call==true
    receipt=read.call("Motostoke/receipt.json")
    return nil unless pinned?(receipt,manifest_pin,24000)
    cfg=BlueGalarRailEngineEnvelope.parse(receipt)
    return nil unless cfg.is_a?(Hash)&&cfg["revision"]==revision&&cfg["activation_sources"].is_a?(Hash)&&
      cfg["activation_sources"].keys.sort==SOURCES.sort
    sources=SOURCES.to_h do |name|
      raw=read.call("Motostoke/#{name}")
      return nil unless pinned?(raw,cfg["activation_sources"][name],100000)
      [name,raw.freeze]
    end
    tiles_path="Data/Tilesets.rxdata"
    tiles=read.call(tiles_path)
    return nil unless pinned?(tiles,world["files"][tiles_path])
    compiled=decode.call(tiles)
    return nil unless compiled.is_a?(Array)
    maps=cfg.fetch("maps").to_h do |key,pin|
      id=Integer(key,10)
      file="Data/Map#{id}.rxdata"
      raw=read.call(file)
      return nil unless pin==world["files"][file]&&pinned?(raw,pin)
      m=decode.call(raw)
      return nil unless m.is_a?(RPG::Map)&&m.events.is_a?(Hash)&&m.encounter_list.empty?&&
        m.tileset_id.is_a?(Integer)&&m.tileset_id.positive?
      tileset=compiled[m.tileset_id]
      return nil unless tileset&&tileset.id==m.tileset_id
      [id,[pin,[m.width,m.height,m.tileset_id],Marshal.dump(m.data),
        [tileset.passages,tileset.priorities,tileset.terrain_tags].map{|plane|Marshal.dump(plane)},
        m.events.transform_values{|e|Marshal.dump(e)}].freeze]
    end
    return nil unless maps.keys.sort==[7002,7038,7039,7042,7101,7102,7103]
    attest=->(live,id,pin){
      row=maps[id]
      row&&isolated.call==true&&live.is_a?(Game_Map)&&live.map_id==id&&row[0]==pin&&
        row[1]==[live.width,live.height,live.tileset_id]&&Marshal.dump(live.data)==row[2]&&live.encounter_list.empty?&&
        [live.passages,live.priorities,live.terrain_tags].map{|plane|Marshal.dump(plane)}==row[3]&&
        live.events.keys.sort==row[4].keys.sort&&live.events.all?{|eid,e|Marshal.dump(e.instance_variable_get(:@event))==row[4][eid]}
    }
    attempted=false
    -> {
      next false if attempted||isolated.call!=true||!defined?(BlueGalarFirstRailJourney)||
        !BlueGalarFirstRailJourney.active
      attempted=true
      next false unless sources.all?{|name,raw|load_source.call(name,raw)==true}
      west=cfg["ceremony_actors"]["r03_hop"].transform_keys(&:to_sym)
      starter=BlueGalarRoute2RailBridge.method(:starter_receipt).to_proc
      contact=->(m,i){
        e=i.get_self
        attest.call(m,7002,west[:sha256])==true&&e&&e.id==west[:id]&&
          [e.x,e.y]==west[:xy]&&e.character_name==west[:sprite]&&$game_player&&
          [$game_player.x,$game_player.y,$game_player.direction]==[*west[:stand],west[:face]]
      }
      rival=BlueGalarMotostokeHopOpponent.bind(verify_contact:contact,starter:starter,isolated:isolated)
      next false unless rival
      BlueGalarSouthernCampaignBinding.mount!(manifest:receipt,pin:manifest_pin,isolated:isolated,attest:attest,
        source_ready:-> { isolated.call==true&&BlueGalarFirstRailJourney.active!=nil },
        starter:starter,
        band:BlueGalarRoute2RailBridge.method(:band_receipt).to_proc,
        rail_traveled:->(owner){owner.equal?($PokemonGlobal)&&BlueGalarFirstRailJourney.active.traveled?},
        rival_battle:rival)==true
    }
  rescue StandardError
    nil
  end
  def self.pinned?(b,p,limit=16*1024*1024)
    b.is_a?(String)&&b.bytesize.between?(1,limit)&&p.is_a?(String)&&p.match?(/\A[0-9a-f]{64}\z/)&&
      BlueGalarRailEngineEnvelope.sha256(b)==p
  end
  private_class_method :pinned?
end
