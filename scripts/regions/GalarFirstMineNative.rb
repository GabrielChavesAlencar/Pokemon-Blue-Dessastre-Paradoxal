# Native event adapter for the signed Route 3 / Mine / Route 4 corridor.
# No scene monkeypatch is installed here. A mounted observer has to arm and
# witness the stock Command201 and Game_Map setup for every departure pair.
module BlueGalarFirstMineNative
  MAPS={city:7002,r03:7013,mine:7026,r04:7014,turffield:7003}.freeze
  DOORS={
    motostoke_to_r03:[:city,7350,[0,13],[1,13],4,:r03_to_motostoke],
    r03_to_motostoke:[:r03,7351,[57,28],[56,28],6,:motostoke_to_r03],
    r03_to_mine:[:r03,7352,[19,0],[19,1],8,:mine_to_r03],
    mine_to_r03:[:mine,7353,[32,44],[32,43],2,:r03_to_mine],
    mine_to_r04:[:mine,7354,[16,0],[16,1],8,:r04_to_mine],
    r04_to_mine:[:r04,7355,[35,35],[35,34],2,:mine_to_r04],
    r04_to_turffield:[:r04,7356,[25,0],[25,1],8,:turffield_to_r04],
    turffield_to_r04:[:turffield,7357,[26,45],[26,44],2,:r04_to_turffield]
  }.transform_values{|row|row.map{|x|x.is_a?(Array) ? x.freeze : x}.freeze}.freeze
  FACING={2=>8,4=>6,6=>4,8=>2}.freeze
  ACTORS={route3_sonia:[:r03,7358],first_mine_bede:[:mine,7359]}.transform_values(&:freeze).freeze

  def self.configure!(pins:,owner:,maps:,approved_actors:,precondition:,arm_transfer:,on_contact:)
    raise ArgumentError,"unsealed Mine adapter" unless !@installed && pins.is_a?(Hash) && pins.keys.sort==MAPS.keys.sort &&
      pins.values.all?{|p|p.is_a?(String) && p.match?(/\A[a-f0-9]{64}\z/)} &&
      approved_actors.is_a?(Hash) && approved_actors.keys.sort==ACTORS.keys.sort &&
      approved_actors.values.all?{|row|row.is_a?(Array) && row.size==3 &&
        row.first(2).all?{|xy|xy.is_a?(Array)&&xy.size==2&&xy.all?{|n|n.is_a?(Integer)&&n>=0}} &&
        FACING.key?(row[2])} &&
      approved_actors[:first_mine_bede][1]==[16,4] &&
      [owner,maps,precondition,arm_transfer,on_contact].all?{|cb|cb.is_a?(Proc)}
    frozen_actors=approved_actors.transform_values{|row|row.map{|x|x.is_a?(Array) ? x.dup.freeze : x}.freeze}.freeze
    @installed={pins:pins.transform_values{|x|x.dup.freeze}.freeze,owner:owner,maps:maps,
                approved_actors:frozen_actors,ready:precondition,arm:arm_transfer,contact:on_contact}.freeze
  end

  def self.authorize(token,i)
    cfg=@installed
    return false unless cfg && DOORS.key?(token)
    role,event,cap,point,facing,reverse=DOORS.fetch(token)
    return false unless signed_contact?(cfg,token,role,event,cap,point,facing,i)
    owner=cfg[:owner].call
    return false unless owner
    peer,_,_,arrival,look,_=DOORS.fetch(reverse)
    target=[MAPS.fetch(peer),*arrival,FACING.fetch(look)].freeze
    immutable={token:token,source:$game_map,origin:point,interpreter:i,owner:owner,
               target:target,role:peer,pin:cfg[:pins].fetch(peer)}.freeze
    # The caller proves the appropriate owner/receipt for every single door.
    # A valid return contact is not silently accepted as an outbound unlock.
    return false unless cfg[:ready].call(immutable)==true
    return false unless cfg[:owner].call==owner && signed_contact?(cfg,token,role,event,cap,point,facing,i)
    cfg[:arm].call(immutable)==true
  end

  def self.talk(token,i)
    cfg=@installed
    return false unless cfg && ACTORS.key?(token)
    role,event=ACTORS.fetch(token)
    at,stand,face=cfg[:approved_actors].fetch(token)
    return false unless signed_contact?(cfg,token,role,event,at,stand,face,i)
    owner=cfg[:owner].call
    owner && cfg[:contact].call(token,owner,i)==true
  end

  def self.signed_contact?(cfg,token,role,id,at,stand,face,i)
    return false unless $game_map && $game_map.map_id==MAPS.fetch(role) &&
      $game_player && [$game_player.x,$game_player.y,$game_player.direction]==[*stand,face] &&
      $game_system && i && i.equal?($game_system.map_interpreter) && i.running? &&
      $game_temp && !$game_temp.in_battle && !$game_temp.player_transferring &&
      cfg[:maps].call($game_map,role,cfg[:pins].fetch(role))==true
    e=$game_map.events[id]
    e && e.map_id==$game_map.map_id && [e.x,e.y]==at &&
      e.trigger==0 && e.name=="GALAR_G03_#{token.to_s.upcase}" &&
      e.equal?(i.get_self) && e.list.equal?(i.instance_variable_get(:@list))
  end
  private_class_method :signed_contact?
end
