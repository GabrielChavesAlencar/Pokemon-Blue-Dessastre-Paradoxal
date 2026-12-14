# Validate stock Command201 arrivals for signed Galar chapters without owning
# the transfer, changing any map, or giving authority to a raw coordinate.
module BlueGalarNativeActionTransit
  SCOPES=[:ceremony,:first_mine,:galar_taxi,:white_hill,:hulbury_approach,:south_land,:motostoke_entry,:hammerlocke_vault,:hammerlocke_roads,:turffield_route5,:hulbury_interiors,:mine2_outskirts,:kabu_mission_transit,:hammerlocke_north].freeze
  HULBURY_SOURCE=[82,14,6].freeze
  HULBURY_ARRIVAL=[7004,1,31,6].freeze
  HULBURY_WEST=[1,31,4].freeze
  ROUTE5_RETURN=[7015,82,14,4].freeze
  ALLOWED={
    hammerlocke_north:{north_city_gate:[7055,7005],city_to_hills:[7005,7055]},
    mine2_outskirts:{hulbury_to_mine:[7004,7027],mine_to_hulbury:[7027,7004],
      mine_to_outskirts:[7027,7028],outskirts_to_mine:[7028,7027],
      outskirts_to_motostoke:[7028,7002],motostoke_to_outskirts:[7002,7028]},
    turffield_route5:{turffield_to_route5:[7003,7015],route5_to_turffield:[7015,7003]},
    hammerlocke_roads:{city_west:[7005,7016],route6_east:[7016,7005],city_east:[7005,7017],route7_west:[7017,7005]},
    hammerlocke_vault:{enter:[7005,7034],leave:[7034,7005]},
    motostoke_entry:{visit_lobby:[7002,7101],leave_lobby:[7101,7002],visit_budew:[7002,7102],leave_budew:[7102,7002]},
    south_land:{meetup_to_rolling:[7038,7039],rolling_to_meetup:[7039,7038],
      rolling_to_east:[7039,7042],east_to_rolling:[7042,7039],
      east_to_motostoke:[7042,7002],motostoke_to_east:[7002,7042]},
    hulbury_approach:{route5_to_hulbury:[7015,7004],hulbury_to_route5:[7004,7015]},
    white_hill:{station_to_r10:[7033,7020],r10_to_station:[7020,7033]},
    ceremony:{lobby_arena:[7101,7103],arena_lobby:[7103,7101]},
    galar_taxi:{motostoke_to_wedgehurst:[7002,7001],wedgehurst_to_motostoke:[7001,7002]},
    first_mine:{
      motostoke_to_r03:[7002,7013],r03_to_motostoke:[7013,7002],
      r03_to_mine:[7013,7026],mine_to_r03:[7026,7013],
      mine_to_r04:[7026,7014],r04_to_mine:[7014,7026],
      r04_to_turffield:[7014,7003],turffield_to_r04:[7003,7014]
    }
  }.transform_values{|rows|rows.transform_values(&:freeze).freeze}.freeze

  HULBURY_NEW_EDGES=[:city_to_lobby,:lobby_to_city,:city_to_table,:table_to_city,
    :lobby_to_mission,:mission_to_lobby,:mission_to_arena,:arena_to_mission].freeze

  def self.configure!(scope:,cohort:,verify:,accepted:,qualified_routes:nil)
    @binding||={}
    return false unless SCOPES.include?(scope) && !@binding.key?(scope) &&
      cohort.is_a?(String) && cohort.match?(/\A[a-f0-9]{64}\z/) &&
      verify.is_a?(Proc) && accepted.is_a?(Proc)
    if scope==:hulbury_interiors
      return false unless qualified_routes.is_a?(Hash)&&qualified_routes.keys.sort==HULBURY_NEW_EDGES.sort&&
        qualified_routes.values.all?{|r|r.is_a?(Array)&&r.size==5&&r.all?{|n|n.is_a?(Integer)}&&
          [r[0],r[1]].all?{|m|m==7004||m.between?(7940,7959)}&&r[0]!=r[1]&&
          r[2]>=0&&r[3]>=0&&[2,4,6,8].include?(r[4])}
      return false unless [[:city_to_lobby,:lobby_to_city],[:city_to_table,:table_to_city],
        [:lobby_to_mission,:mission_to_lobby],[:mission_to_arena,:arena_to_mission]].all?{|x,y|
        qualified_routes[x].first(2)==qualified_routes[y].first(2).reverse}
      lobby=qualified_routes[:city_to_lobby][1]
      table=qualified_routes[:city_to_table][1]
      mission=qualified_routes[:lobby_to_mission][1]
      arena=qualified_routes[:mission_to_arena][1]
      return false unless [qualified_routes[:city_to_lobby][0],qualified_routes[:city_to_table][0],
        qualified_routes[:lobby_to_mission][0],qualified_routes[:mission_to_arena][0]]==[7004,7004,lobby,mission]&&
        [7004,lobby,table,mission,arena].uniq.size==5
      qualified_routes=qualified_routes.transform_values{|r|r.dup.freeze}.freeze
    elsif scope==:kabu_mission_transit
      return false unless qualified_routes.is_a?(Hash)&&qualified_routes.keys.sort==
        [:lobby_to_mission,:mission_to_arena,:mission_to_lobby]
      first=qualified_routes[:lobby_to_mission]
      return false unless first.is_a?(Array)&&first[1].is_a?(Integer)&&first[1].between?(7940,7959)
      mid=first[1]
      return false unless first==[7101,mid,16,26,8]&&
        qualified_routes[:mission_to_lobby]==[mid,7101,12,3,2]&&qualified_routes[:mission_to_arena]==[mid,7103,19,27,8]
      qualified_routes=qualified_routes.transform_values{|r|r.dup.freeze}.freeze
    else
      return false if qualified_routes
    end
    @binding[scope]={cohort:cohort.dup.freeze,verify:verify,accepted:accepted,qualified_routes:qualified_routes}.freeze
    true
  end

  def self.install!
    return false if @installed || !@binding || @binding.empty? ||
      !defined?(Scene_Map) || !defined?(EventHandlers)
    Scene_Map.prepend(SceneWitness)
    EventHandlers.add(:on_leave_map,:blue_galar_signed_action_transit,proc{|mid,map|before_map(mid,map)})
    @installed=true
  end

  def self.installed?;@installed==true;end

  def self.arm(scope,ticket)
    return false unless @installed && !@pending && !@frame && ticket.is_a?(Hash) && ticket.frozen?
    cfg=@binding[scope]
    token=ticket[:key]||ticket[:token]
    source=ticket[:source]
    target=ticket[:target]
    context=ticket[:identity]||ticket[:owner]
    interpreter=ticket[:interpreter]
    pair=if cfg&&source&&target.is_a?(Array)
      if [:hulbury_interiors,:kabu_mission_transit].include?(scope)
        cfg[:qualified_routes][token]==[source.map_id,*target]
      else
        ALLOWED.fetch(scope)[token]==[source.map_id,target[0]]
      end
    end
    return false unless cfg && pair &&
      source && source.equal?($game_map) && target.is_a?(Array) && target.size==4 &&
      target.all?{|v|v.is_a?(Integer)} && target[1]>=0 && target[2]>=0 &&
      [2,4,6,8].include?(target[3]) &&
      $scene && $map_factory && $game_player && $game_temp &&
      !$game_temp.player_transferring && !$game_temp.in_battle &&
      $game_system && interpreter && interpreter.equal?($game_system.map_interpreter) &&
      interpreter.running? && scope_position?(scope,token,target) && cfg[:verify].call(:arm,ticket,context)==true
    @pending={scope:scope,cfg:cfg,ticket:ticket,owner:context,scene:$scene,factory:$map_factory,
              player:$game_player,source:source,target:target,interpreter:interpreter}.freeze
    true
  end

  def self.before_scene(scene,g,factory)
    planned,@pending=@pending,nil
    return nil unless planned && !@frame && g && g.player_transferring &&
      scene.equal?(planned[:scene]) && scene.equal?($scene) && factory.equal?(planned[:factory]) &&
      $game_player.equal?(planned[:player]) && $game_map.equal?(planned[:source]) &&
      $game_system && planned[:interpreter].equal?($game_system.map_interpreter) &&
      planned[:interpreter].running? && scope_position?(planned[:scope],planned[:ticket][:key]||planned[:ticket][:token],planned[:target]) && planned[:target]==
        [g.player_new_map_id,g.player_new_x,g.player_new_y,g.player_new_direction] &&
      planned[:cfg][:verify].call(:depart,planned[:ticket],planned[:owner])==true
    handle=Object.new
    @frame={handle:handle,route:planned,arriving:nil,invalid:false}
    handle
  end

  def self.before_map(mid,map)
    f=@frame
    return unless f
    p=f[:route]
    if f[:arriving] || !map || map.map_id!=0 || mid!=p[:target][0] ||
       !$scene.equal?(p[:scene]) || !$map_factory.equal?(p[:factory]) || !$game_map.equal?(p[:source])
      f[:invalid]=true
    else
      f[:arriving]=map
    end
  end

  def self.after_scene(handle,scene,factory)
    f=@frame
    return false unless f && f[:handle].equal?(handle)
    @frame=nil
    p=f[:route]
    return false unless !f[:invalid] && f[:arriving] && f[:arriving].equal?($game_map) &&
      scene.equal?(p[:scene]) && scene.equal?($scene) && factory.equal?(p[:factory]) &&
      $game_player.equal?(p[:player]) &&
      [$game_map.map_id,$game_player.x,$game_player.y,$game_player.direction]==p[:target] &&
      p[:cfg][:verify].call(:arrival,p[:ticket],p[:owner])==true
    cue={scope:p[:scope],cohort:p[:cfg][:cohort],ticket:p[:ticket],owner:p[:owner],source:p[:source],
         role:$game_map.map_id,at:p[:target].dup.freeze,native_map:$game_map}.freeze
    p[:cfg][:accepted].call(cue)==true
  end

  # Reserve only the authored arrival geometry, never an event ID. The
  # reviewed host must still verify the live Action, badge, and Route 5 ledger.
  def self.scope_position?(scope,token,target)
    if scope==:turffield_route5
      x=[$game_player.x,$game_player.y,$game_player.direction]
      return target==[7015,1,12,6]&&x==[60,33,6] if token==:turffield_to_route5
      return target==[7003,60,33,4]&&x==[1,12,4] if token==:route5_to_turffield
      return false
    end
    return true unless scope==:hulbury_approach
    x=[$game_player.x,$game_player.y,$game_player.direction]
    case token
    when :route5_to_hulbury then target==HULBURY_ARRIVAL&&x==HULBURY_SOURCE
    when :hulbury_to_route5 then target==ROUTE5_RETURN&&x==HULBURY_WEST
    else false
    end
  end
  private_class_method :scope_position?

  def self.close(handle)
    @frame=nil if @frame && @frame[:handle].equal?(handle)
  end

  module SceneWitness
    def transfer_player(*args,&block)
      handle=BlueGalarNativeActionTransit.before_scene(self,$game_temp,$map_factory)
      result=super
      BlueGalarNativeActionTransit.after_scene(handle,self,$map_factory) if handle
      result
    ensure
      BlueGalarNativeActionTransit.close(handle) if handle
    end
  end
end
