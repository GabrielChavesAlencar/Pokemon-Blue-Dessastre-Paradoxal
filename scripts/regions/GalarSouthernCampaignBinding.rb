# Ordered Southern Galar field program. This is loaded by an exact hosted
# boot only. No gameplay test, replacement SaveData, or launcher is here.
module BlueGalarSouthernCampaignBinding
  def self.mount!(manifest:,pin:,isolated:,attest:,source_ready:,starter:,band:,rail_traveled:,rival_battle:)
    return false if @attempted||![isolated,attest,source_ready,starter,band,rail_traveled,rival_battle].all?{|p|p.is_a?(Proc)}||
      isolated.call!=true||source_ready.call!=true||!manifest.is_a?(String)||manifest.bytesize>24000||
      !hex?(pin)||BlueGalarRailEngineEnvelope.sha256(manifest)!=pin
    cfg=BlueGalarRailEngineEnvelope.parse(manifest)
    return false unless cfg.is_a?(Hash)&&cfg["schema"]=="galar-g02-southern-campaign-integrated-source-v1"&&
      cfg.values_at("native","installed","installer")==[false,false,false]&&hex?(cfg["revision"])&&
      cfg["maps"].is_a?(Hash)&&cfg["maps"].keys.sort==%w[7002 7038 7039 7042 7101 7102 7103]&&
      cfg["maps"].values.all?{|x|hex?(x)}
    revisions=%w[south motostoke entries hotel ceremony].to_h do |k|
      v=cfg.fetch("scope_revisions").fetch(k)
      return false unless hex?(v)
      [k,v]
    end
    map_hashes=cfg["maps"].to_h{|s,v|[Integer(s,10),v.dup.freeze]}.freeze
    signed_cases=[:south_actions,:city_contacts,:entries,:budew_cast,:ceremony_actors].to_h do |key|
      row=cfg.fetch(key.to_s)
      return false unless row.is_a?(Hash)&&!row.empty?
      [key,row.to_h do |label,item|
        v=item.transform_keys(&:to_sym)
        return false if !v[:map].is_a?(Integer)||v[:sha256]!=map_hashes[v[:map]]
        v[:reverse]=v[:reverse].to_sym if v[:reverse]
        [label.to_sym,v.freeze]
      end.freeze]
    end
    @attempted=true
    ready=-> { @published==true&&isolated.call==true&&source_ready.call==true }
    genuine_starter=->(meta){starter.call(meta) if ready.call}
    genuine_rail=->(meta){ready.call&&rail_traveled.call(meta)==true}
    map=->(current,id,h){ready.call&&h==map_hashes[id]&&attest.call(current,id,h)==true}
    gift_row=cfg.fetch("meetup_gift").transform_keys(&:to_sym)
    return false unless gift_row[:sha256]==map_hashes[7038]
    gift=BlueGalarMeetupGift.bind!(revision:revisions["south"],contact:gift_row,
      attest:map,starter:genuine_starter,rail_arrived:genuine_rail,isolated:isolated)
    return false unless gift
    south=BlueGalarSouthTrail.prepare(revision:revisions["south"],seats:signed_cases[:south_actions],
      verify_map:map,read_starter:genuine_starter,rail_arrived:genuine_rail,meetup_ready:gift.method(:seen?).to_proc,isolated:isolated)
    return false unless south&&BlueGalarSouthTrail.publish!(south)==true
    endorsement=->(meta){ready.call&&band.call(meta).is_a?(Hash)&&$bag&&$bag.quantity(:BLUE_GALAR_ENDORSEMENT)==1}
    city=BlueGalarMotostokeCityBridge.prepare(revision:revisions["motostoke"],contacts:signed_cases[:city_contacts],
      city_sha:map_hashes[7002],attest:map,starter:genuine_starter,reached_city:->(meta){south.reached_city?(meta)==true},
      endorsement:endorsement,isolated:isolated)
    return false unless city&&city.call==true
    first=BlueGalarMotostokeFirstVisit.active
    lift=BlueGalarMotostokeLift.active
    entry=BlueGalarMotostokeEntry.prepare(revision:revisions["entries"],seats:signed_cases[:entries],
      verify_map:map,starter:genuine_starter,from_south:->(meta){south.reached_city?(meta)==true},
      lifted:->(meta){lift.upper_arrived?(meta)==true},registered:->(meta){first.registered?(meta)==true},isolated:isolated)
    return false unless entry&&BlueGalarMotostokeEntry.mount!(entry)==true
    registration=->(meta){first.jersey if ready.call&&meta.equal?($PokemonGlobal)&&first.registered?(meta)}
    hotel=BlueGalarBudewFirstNight.activate!(revision:revisions["hotel"],starter:genuine_starter,registration:registration,
      at_hotel:->(meta){entry.hotel_entered?(meta)==true},
      contact:->(key,i,h){contact?(signed_cases[:budew_cast][key],i,map,h)})
    return false unless hotel
    rest=->(meta){hotel.rested?(meta)==true}
    ceremony=BlueGalarMotostokeCeremony.configure!(revision:revisions["ceremony"],starter:genuine_starter,
      registration:registration,actual_hotel_rest:rest,rival_battle:rival_battle,
      contact:->(key,i,h){
        actor=signed_cases[:ceremony_actors][key]
        contact?(actor,i,map,key==:r03_hop ? map_hashes[7002] : h)
      })
    arena_names={motostoke_lobby:7101,motostoke_arena:7103}.freeze
    arena_attest=->(actual,role,hash){arena_names.key?(role)&&map.call(actual,arena_names[role],hash)==true}
    return false unless ceremony&&BlueGalarCeremonyTransitBinding.mount!(cohort:revisions["ceremony"],
      pins:arena_names.transform_values{|id|map_hashes.fetch(id)},verify_map:arena_attest,starter:genuine_starter,
      registration:registration,hotel_rest:rest,ceremony:->(key,i,_owner){ceremony.talk(key,i)})==true
    @published=true
  rescue StandardError
    false
  end

  def self.contact?(p,i,map,h)
    return false unless p&&i&&$game_map&&$game_player&&$game_system&&i.equal?($game_system.map_interpreter)&&
      i.running?&&h==p[:sha256]&&map.call($game_map,p[:map],h)==true
    ev=i.get_self
    ev&&$game_map.events[p[:id]].equal?(ev)&&ev.id==p[:id]&&ev.map_id==p[:map]&&
      ev.name==p[:name]&&ev.character_name==p[:sprite]&&ev.trigger==0&&
      [ev.x,ev.y]==p[:xy]&&ev.list.equal?(i.instance_variable_get(:@list))&&
      [$game_player.x,$game_player.y,$game_player.direction]==[*p[:stand],p[:face]]
  end
  def self.hex?(x);x.is_a?(String)&&x.match?(/\A[0-9a-f]{64}\z/);end
  private_class_method :hex?,:contact?
end
