# Signed Route 5/Hulbury adapter for the isolated 24-map Windows candidate.
# Deliberately not loaded by the old 22-map launcher.
module BlueGalarHulburyActivation
  MAPS=[7003,7004,7015].freeze
  FILES=%w[GalarRoute5Story.rb GalarRoute5NativePages.rb GalarHulburyStory.rb
    GalarHulburyArrival.rb GalarHulburyNativeContacts.rb GalarHulburyScratchHost.rb
    GalarTurffieldRoute5Gate.rb].freeze
  META=%w[hulbury-cast.json hulbury-contacts.json hulbury-doors.json route5-story.json].freeze
  NAME="Hulbury24/".freeze
  OUTBOUND={turffield_to_route5:[7003,7526,[61,33],[60,33,6],7015,"GALAR_FIELD_ROAD_TURFFIELD_TO_ROUTE5"],
    route5_to_turffield:[7015,7516,[0,12],[1,12,4],7003,"GALAR_FIELD_ROAD_ROUTE5_TO_TURFFIELD"],
    route5_to_hulbury:[7015,7515,[83,14],[82,14,6],7004,"GALAR_R05_EAST_HULBURY"],
    hulbury_to_route5:[7004,7520,[0,31],[1,31,4],7015,"GALAR_HULBURY_WEST_ROUTE5"]}.freeze

  def self.prepare(world:,world_pin:,packet_pin:,read:,load_source:,decode:,isolated:,starter:,
                   grass_badge:,water_badge:,bike_status:,grant_land:,bag:,dialogue:,attest_foe:,attest_lunch:nil)
    return nil unless [read,load_source,decode,isolated,starter,grass_badge,water_badge,bike_status,
      grant_land,bag,dialogue,attest_foe].all?{|p|p.is_a?(Proc)}&&isolated.call==true&&
      world.values_at("candidate_maps","rekeyed_hulbury","hulbury_source_armed","native","installer","mounted")==
        [24,true,false,false,false,false]
    raw=read.call(NAME+"receipt.json")
    return nil unless picked?(raw,packet_pin,8192)
    m=BlueGalarRailEngineEnvelope.parse(raw)
    return nil unless m.values_at("schema","world","restaurant_open","native","installer")==[
      "galar-g03-hulbury-windows-activation-v1",world_pin,false,false,false]&&
      m["files"].is_a?(Hash)&&m["files"].keys.sort==(FILES+META).sort
    local=(FILES+META).to_h do |f|
      b=read.call(NAME+f)
      return nil unless picked?(b,m["files"][f],100000)
      [f,b.freeze]
    end.freeze
    ts="Data/Tilesets.rxdata"
    tile=read.call(ts)
    return nil unless picked?(tile,world.fetch("files").fetch(ts))
    tiles=decode.call(tile)
    return nil unless tiles.is_a?(Array)
    models=MAPS.to_h do |id|
      f="Data/Map#{id}.rxdata"
      b=read.call(f)
      pin=world.fetch("files").fetch(f)
      return nil unless picked?(b,pin)&&m.fetch("map_pins").fetch(id.to_s)==pin
      d=decode.call(b)
      return nil unless d.is_a?(RPG::Map)&&d.events.is_a?(Hash)&&d.encounter_list.empty?&&
        d.tileset_id.is_a?(Integer)&&d.tileset_id.positive?&&tiles[d.tileset_id]&&tiles[d.tileset_id].id==d.tileset_id
      t=tiles[d.tileset_id]
      [id,[pin,[d.width,d.height,d.tileset_id],Marshal.dump(d.data),
        [t.passages,t.priorities,t.terrain_tags].map{|x|Marshal.dump(x)},
        d.events.transform_values{|e|Marshal.dump(e)}].freeze]
    end.freeze
    controller=BlueGalarRailEngineEnvelope.parse(local.fetch("route5-story.json"))
    return nil unless controller["map_sha256"]==models[7015][0]&&controller["contacts"].is_a?(Hash)
    checked=->(live,id,pin) {
      row=models[id]
      row&&isolated.call==true&&live.is_a?(Game_Map)&&live.map_id==id&&row[0]==pin&&
        [live.width,live.height,live.tileset_id]==row[1]&&Marshal.dump(live.data)==row[2]&&live.encounter_list.empty?&&
        [live.passages,live.priorities,live.terrain_tags].map{|x|Marshal.dump(x)}==row[3]&&
        live.events.keys.sort==row[4].keys.sort&&live.events.all?{|k,e|Marshal.dump(e.instance_variable_get(:@event))==row[4][k]}
    }
    owner=-> {
      r=starter.call($PokemonGlobal)
      if isolated.call==true&&$player&&r.is_a?(Hash)&&r[:owner_id]==$player.id&&r[:personal_id].is_a?(Integer)
        g=r[:species]
        [$PokemonGlobal,$player,$player.id,r[:personal_id],g].freeze if [:GROOKEY,:SCORBUNNY,:SOBBLE].include?(g)
      end
    }
    short=-> {who=owner.call;who&&who.first(4).freeze}
    actor=->(key,i) {
      id,eid,cap,stand,_dest,label=OUTBOUND.fetch(key)
      e=$game_map&&$game_map.events[eid]
      $game_map&&$game_map.map_id==id&&checked.call($game_map,id,models[id][0])&&
        $game_system&&$game_player&&i&&i.equal?($game_system.map_interpreter)&&i.running?&&
        e&&e.equal?(i.get_self)&&e.map_id==id&&e.id==eid&&e.name==label&&e.trigger==0&&[e.x,e.y]==cap&&
        e.list.equal?(i.instance_variable_get(:@list))&&[$game_player.x,$game_player.y,$game_player.direction]==stand
    }
    port=->(key,proof,who) {
      side={[:enter,7003,7015]=>:turffield_to_route5,
        [:leave,7015,7003]=>:route5_to_turffield,[:leave,7015,7004]=>:route5_to_hulbury}.fetch(
          [key,proof[:map],proof[:to]],nil)
      side&&owner.call==who&&actor.call(side,proof[:interpreter])==true
    }
    attempted=false
    ready=false
    -> {
      next false if attempted||isolated.call!=true||!defined?(BlueGalarNativeActionTransit)||
        !BlueGalarNativeActionTransit.installed?
      attempted=true
      next false unless FILES.all?{|f|load_source.call(f,local.fetch(f))==true}
      port_pin=m.fetch("files").fetch("route5-story.json")
      legit=->(c,p){c.equal?(controller)&&p==port_pin}
      gate=BlueGalarTurffieldRoute5Gate.prepare(cohort:m["cohort"],owner:short,attest:checked,
        is_isolated:isolated,route5:BlueGalarRoute5NativePages)
      next false unless gate&&BlueGalarRoute5NativePages.bind!(manifest:controller,pin:port_pin,
        validate_manifest:legit,verify_map:->(live,pin){checked.call(live,7015,pin)},verify_foe:attest_foe,
        check_port:port,owner:owner,grass_badge:grass_badge,bike_status:bike_status,grant_land:grant_land,bag:bag,
        armed:-> {ready&&isolated.call==true})
      qualified=BlueGalarHulburyScratchHost.prepare(cast:local.fetch("hulbury-cast.json"),
        cast_pin:m["files"]["hulbury-cast.json"],doors:local.fetch("hulbury-doors.json"),doors_pin:m["files"]["hulbury-doors.json"],
        contacts:local.fetch("hulbury-contacts.json"),contacts_pin:m["files"]["hulbury-contacts.json"],
        owner:short,attest_role:->(map,role,pin){checked.call(map,{route5:7015,hulbury:7004}.fetch(role),pin)},
        forward_action:->(i,_,w){short.call==w&&actor.call(:route5_to_hulbury,i)},
        west_action:->(i,_,w){short.call==w&&actor.call(:hulbury_to_route5,i)},
        route_leave:BlueGalarRoute5NativePages.method(:leave?).to_proc,
        water_badge:water_badge,dialogue:dialogue,isolated:isolated,attest_lunch:attest_lunch)
      next false unless qualified&&qualified.mount!(ensure_transit:BlueGalarNativeActionTransit.method(:installed?).to_proc)&&
        BlueGalarTurffieldRoute5Gate.publish!(gate)
      ready=true
    }
  rescue StandardError
    nil
  end

  def self.picked?(raw,pin,limit=16*1024*1024)
    raw.is_a?(String)&&raw.bytesize.between?(1,limit)&&pin.is_a?(String)&&pin.match?(/\A[a-f0-9]{64}\z/)&&
      BlueGalarRailEngineEnvelope.sha256(raw)==pin
  end
  private_class_method :picked?
end
