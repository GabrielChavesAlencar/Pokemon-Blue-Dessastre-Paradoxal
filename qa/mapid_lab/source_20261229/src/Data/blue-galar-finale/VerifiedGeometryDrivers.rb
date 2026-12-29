# encoding: UTF-8
# INACTIVE: real signed transfers and actor witnesses. Unknown native scenes fail closed.
module MapIDGalarFinale
  class VerifiedGeometryDrivers
    def initialize(role_maps:,connections:,event_tables:,transfer_proc:,special_drivers:{})
      @maps=role_maps;@connections=connections;@tables=event_tables;@transfer=transfer_proc;@special=special_drivers
    end
    def arrive(role,host,gate_key)
      target=@maps[role]
      x=@connections[gate_key]
      return nil unless target && x.is_a?(Hash) && x[:map_id]==target && x[:stance].is_a?(Array) &&
        @transfer.respond_to?(:call) && @transfer.call(target,x[:stance][0],x[:stance][1],x[:direction])==true
      return nil unless $game_map.map_id==target && [$game_player.x,$game_player.y]==x[:stance]
      {arrival_role:role}
    end
    def actor(key,host)
      c=host.active_contact
      return nil unless c && c[:map_id]==$game_map.map_id
      e=$game_map.events[c[:event_id]]
      return nil unless e && [e.x,e.y]==c[:xy] &&
        e.respond_to?(:character_name) && e.character_name && !e.character_name.empty?
      e
    end
    def meeting(key,expected,host)
      return nil unless actor(key,host)
      {meeting:expected}
    end
    def visible_actor(key,host)
      return nil unless actor(key,host)
      {visible_actor:key}
    end
    def callbacks
      base={
        "arrive_wyndon"=>lambda{|key,role,host|arrive(:wyndon_city,host,:route10_wyndon)},
        "ride_to_tower"=>lambda{|key,role,host|arrive(:rose_reception,host,:monorail_rose)},
        "dinner_missing_leon"=>lambda{|key,role,host|meeting(key,:hotel,host)},
        "eric_chase1"=>lambda{|key,role,host|visible_actor(key,host)},
        "eric_chase2"=>lambda{|key,role,host|visible_actor(key,host)},
        "eric_chase3"=>lambda{|key,role,host|visible_actor(key,host)},
        "rose_leon"=>lambda{|key,role,host|meeting(key,:rose_leon,host)},
        "meet_hop_return"=>lambda{|key,role,host|meeting(key,:hop_postwick,host)}
      }
      # Complex cutscenes remain real integration callbacks, not boolean text aliases.
      base.merge(@special)
    end
  end
end
