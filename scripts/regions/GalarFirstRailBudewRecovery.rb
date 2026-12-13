# First main-campaign train: Wedgehurst -> Wild Area Station, not Motostoke.
# All maps and local Actions must be signed by the exact candidate. The sole
# persistent effect is a same-save arrival receipt; no money/ticket/clock
# mutation and no DLC, Flying Taxi or unrelated route unlocks.
module BlueGalarFirstRailJourney
  KEY=:@blue_galar_wedgehurst_rail_v1
  PINS={}.freeze
  WILD_HALL_SIZE=[29,17].freeze
  SIZES={city:[56,47],wedgehurst_hall:[27,17],wild_hall:WILD_HALL_SIZE,meetup:[24,20],
         rolling:[92,49],east:[58,66],motostoke:[72,62],motostoke_center:[28,17],motostoke_lobby:[26,18],motostoke_hotel:[27,21]}.transform_values(&:freeze).freeze
  IDS={city:7001,wedgehurst_hall:7023,meetup:7038,rolling:7039,east:7042,motostoke:7002,motostoke_center:7100,motostoke_lobby:7101,motostoke_hotel:7102}.freeze
  DIR={2=>[0,1],4=>[-1,0],6=>[1,0],8=>[0,-1]}.transform_values(&:freeze).freeze
  OPPOSITE={2=>8,4=>6,6=>4,8=>2}.freeze
  # These contacts are hypotheses until the native role catalog is sealed.
  # Wild Area Hall remains without a production allocation in this source.
  CITY_DOORS=[:city_center,:center_city,:city_lobby,:lobby_city,:city_hotel,:hotel_city].freeze
  LAND_ROLES={
    meetup_to_rolling:[7310,:meetup,:rolling,:rolling_to_meetup],
    rolling_to_meetup:[7311,:rolling,:meetup,:meetup_to_rolling],
    rolling_to_east:[7312,:rolling,:east,:east_to_rolling],
    east_to_rolling:[7313,:east,:rolling,:rolling_to_east],
    east_to_motostoke:[7314,:east,:motostoke,:motostoke_to_east],
    motostoke_to_east:[7315,:motostoke,:east,:east_to_motostoke],
    city_center:[7320,:motostoke,:motostoke_center,:center_city],
    center_city:[7321,:motostoke_center,:motostoke,:city_center],
    city_lobby:[7322,:motostoke,:motostoke_lobby,:lobby_city],
    lobby_city:[7323,:motostoke_lobby,:motostoke,:city_lobby],
    city_hotel:[7330,:motostoke,:motostoke_hotel,:hotel_city],
    hotel_city:[7331,:motostoke_hotel,:motostoke,:city_hotel]
  }.transform_values(&:freeze).freeze
  LAND_CONTACT=(ENV["BLUE_GALAR_G02_LAND_CONTACTS"]||"").split(";").map do |line|
    v=line.split(",")
    raise "wrong land contact row" unless v.size==10 && [v[1],*v[4,5]].all?{|n|n.match?(/\A\d{1,4}\z/)}
    k,a,b,rev=v.values_at(0,2,3,9).map(&:to_sym)
    eid=v[1].to_i
    x,y,i,j,d=v[4,5].map(&:to_i)
    direction=DIR.fetch(d)
    size=SIZES.fetch(a)
    valid=[[x,y],[i,j]].all?{|dx,dy|dx.between?(0,size[0]-1)&&dy.between?(0,size[1]-1)}
    raise "wrong exact land role binding" unless LAND_ROLES.fetch(k)==[eid,a,b,rev] &&
      valid && [x,y]==[i+direction[0],j+direction[1]]
    [k,[a,b,[x,y],[i,j],d,rev]]
  end.to_h.freeze
  exact=(LAND_CONTACT.empty? && !ENV["BLUE_GALAR_G02_LAND_CONTACTS"])||LAND_CONTACT.keys.sort==LAND_ROLES.keys.sort
  raise "missing exact dry trail and Motostoke room contacts" unless exact
  CONTACT={
    town_entry: [:city,:wedgehurst_hall,[14,40],[14,41],8,:town_exit].freeze,
    town_exit: [:wedgehurst_hall,:city,[14,16],[14,15],2,:town_entry].freeze,
    ride_out: [:wedgehurst_hall,:wild_hall,[11,5],[11,6],8,:ride_back].freeze,
    ride_back: [:wild_hall,:wedgehurst_hall,[10,5],[10,6],8,:ride_out].freeze,
    trail_exit: [:wild_hall,:meetup,[13,16],[13,15],2,:trail_entry].freeze,
    trail_entry: [:meetup,:wild_hall,[14,12],[13,12],6,:trail_exit].freeze
  }.merge(LAND_CONTACT).transform_values{|r|r.map{|k|k.is_a?(Array) ? k.freeze : k}.freeze}.freeze
  def self.configure!(revision:,**argv)
    raise ArgumentError,"rail source not activated by a certified map cohort" unless PINS.key?(revision) && !@rail
    o=Contract.new(**argv)
    raise ArgumentError,"wrong certified rail manifest" unless o.digest==PINS[revision]
    @rail=o
  end
  def self.active
    @rail
  end

  module SceneObserver
    def transfer_player(*args,&block)
      rail=BlueGalarFirstRailJourney.active
      g=$game_temp
      token=nil
      if rail && g && g.player_transferring
        token=rail.before_scene(self,$map_factory,
            [g.player_new_map_id,g.player_new_x,g.player_new_y,g.player_new_direction])
      end
      begin
        result=super
        rail.after_scene(token,self,$map_factory) if token
        result
      ensure
        rail.cancel(token) if token
      end
    end
  end
  def self.install_observer!
    return false unless @rail && !@observers
    Scene_Map.prepend(SceneObserver)
    EventHandlers.add(:on_leave_map,:blue_galar_native_first_rail,proc do |mid,map|
      BlueGalarFirstRailJourney.active&.new_map_before_setup(mid,map,$scene,$map_factory)
    end)
    @observers=true
  end

  class Contract
    def initialize(maps:,actions:,attest_map:,same_starter:,legitimate_band:)
      raise ArgumentError,"wrong rail premises" unless maps.is_a?(Hash)&&maps.keys.sort==SIZES.keys.sort &&
        actions.is_a?(Hash)&&actions.keys.sort==CONTACT.keys.sort &&
        [attest_map,same_starter,legitimate_band].all?{|x|x.is_a?(Proc)}
      @maps=maps.to_h do |role,r|
        raise ArgumentError,"wrong rail map #{role}" unless r.is_a?(Hash) && r.keys.sort==[:id,:size,:sha256].sort &&
          r[:size]==SIZES.fetch(role) && r[:id].is_a?(Integer)&&r[:id].between?(7000,7999) &&
          (!IDS.key?(role)||r[:id]==IDS[role])&&r[:sha256].is_a?(String)&&r[:sha256].match?(/\A[a-f0-9]{64}\z/)
        [role,{id:r[:id],size:SIZES.fetch(role),sha256:r[:sha256].dup.freeze}.freeze]
      end.freeze
      raise ArgumentError,"reused regional map role" unless @maps.values.map{|r|r[:id]}.uniq.size==@maps.size
      @ids=actions.to_h do |k,id|
        raise ArgumentError,"wrong rail Action ID" unless id.is_a?(Integer)&&id>0
        [k,id]
      end.freeze
      raise ArgumentError,"overlapped rail Action" unless @ids.map{|k,v|[CONTACT.fetch(k)[0],v]}.uniq.size==@ids.size
      @verify,@starter,@band=attest_map,same_starter,legitimate_band
      @land_visits=[]
      @motostoke_visits=[]
    end
    def digest
      require "digest"
      maps=@maps.sort.map{|k,m|[k,m[:id],*m[:size],m[:sha256]].join(",")}
      edges=@ids.sort.map do |k,i|
        src,dst,cap,stand,face,back=CONTACT.fetch(k)
        [k,i,src,dst,*cap,*stand,face,back].join(",")
      end
      Digest::SHA256.hexdigest((["galar:first-rail-wild-city-lift-budew-retry:v1"]+maps+edges).join("\n"))
    end
    def traveled?
      r=record
      !!(r && r[:out]>0)
    end

    def land_visits
      @land_visits.dup.freeze
    end

    def motostoke_visits
      @motostoke_visits.dup.freeze
    end

    def authorize!(key,i)
      return false unless CONTACT.key?(key) && !@frame && !@prompt
      @intent=nil
      tuple=owner
      before=record
      return false unless tuple && before && allowed?(key,before) && contact?(key,i) &&
        $scene && $map_factory && $game_temp && !$game_temp.in_battle && !$game_temp.player_transferring
      train=[:ride_out,:ride_back].include?(key)
      if train
        return false unless block_given?
        @prompt=true
        begin
          return false unless yield==true
        ensure
          @prompt=false
        end
        return false unless tuple==owner && before==record && contact?(key,i) && allowed?(key,before) &&
          !$game_temp.in_battle && !$game_temp.player_transferring && !$game_temp.message_window_showing
      end
      _,dst,_,_,_,reverse=CONTACT.fetch(key)
      _,_,_,xy,direction,_=CONTACT.fetch(reverse)
      wanted=[@maps.fetch(dst)[:id],*xy,OPPOSITE.fetch(direction)].freeze
      @intent={key:key,owner:tuple,state:before,source:$game_map,
               i:i,scene:$scene,factory:$map_factory,player:$game_player,target:wanted}.freeze
      true
    end
    def before_scene(scene,factory,dest)
      pending,@intent=@intent,nil
      return nil unless pending && active_context?(pending,scene,factory) &&
        contact?(pending[:key],pending[:i]) && dest==pending[:target] &&
        $game_map.equal?(pending[:source]) && allowed?(pending[:key],pending[:state])
      handle=Object.new
      @frame={handle:handle,intent:pending,arriving:nil,invalid:false}
      handle
    end
    def new_map_before_setup(id,map,scene,factory)
      f=@frame
      return unless f
      t=f[:intent]
      if f[:arriving] || !map || map.map_id!=0 || !active_context?(t,scene,factory) ||
         !$game_map.equal?(t[:source]) || id!=t[:target].first
        f[:invalid]=true
      else
        f[:arriving]=map
      end
    end
    def after_scene(handle,scene,factory)
      f=@frame
      return false unless f && f[:handle].equal?(handle)
      @frame=nil
      t=f[:intent]
      _,target_role=CONTACT.fetch(t[:key]).first(2)
      return false unless !f[:invalid] && f[:arriving].equal?($game_map) &&
        active_context?(t,scene,factory) && approved?($game_map,target_role) &&
        [$game_map.map_id,$game_player.x,$game_player.y,$game_player.direction]==t[:target]
      if [:ride_out,:ride_back].include?(t[:key])
        r=t[:state]
        next_state=t[:key]==:ride_out ? r.merge(out:r[:out]+1) : r.merge(back:r[:back]+1)
        $PokemonGlobal.instance_variable_set(KEY,next_state.freeze)
      elsif CITY_DOORS.include?(t[:key])
        @motostoke_visits.push(t[:key])
      elsif LAND_ROLES.key?(t[:key])
        @land_visits.push(t[:key])
      end
      true
    end
    def cancel(handle)
      @frame=nil if @frame && @frame[:handle].equal?(handle)
    end

    private

    def owner
      return nil unless $PokemonGlobal && $player
      r=@starter.call($PokemonGlobal)
      return nil unless r.is_a?(Hash) && r[:owner_id]==$player.id && r[:personal_id].is_a?(Integer)
      [$player,$PokemonGlobal,r[:owner_id],r[:personal_id]].freeze
    end
    def record
      o=owner
      return nil unless o
      seed={schema:1,owner:o[2],starter:o[3],out:0,back:0}
      return seed unless o[1].instance_variable_defined?(KEY)
      raw=o[1].instance_variable_get(KEY)
      return nil unless raw.is_a?(Hash) && raw.keys.sort==seed.keys.sort &&
        raw.values_at(:schema,:owner,:starter)==seed.values_at(:schema,:owner,:starter) &&
        [:out,:back].all?{|k|raw[k].is_a?(Integer)&&raw[k].between?(0,65535)} &&
        [0,1].include?(raw[:out]-raw[:back])
      raw
    end
    def approved?(map,role)
      row=@maps.fetch(role)
      map && map.map_id==row[:id] && [map.width,map.height]==row[:size] &&
        @verify.call(map,role,row[:sha256])==true
    end
    def contact?(key,i)
      role,_,xy,stand,face=CONTACT.fetch(key)
      return false unless approved?($game_map,role) && $game_player &&
        $game_system && i && i.equal?($game_system.map_interpreter) && i.running? &&
        [$game_player.x,$game_player.y,$game_player.direction]==[*stand,face]
      e=$game_map.events[@ids.fetch(key)]
      e && e.map_id==$game_map.map_id && e.name==(CITY_DOORS.include?(key) ? "GALAR_FIRST_MOTOSTOKE_#{key.to_s.upcase}" : "GALAR_FIRST_RAIL_#{key.to_s.upcase}") &&
        e.trigger==0 && [e.x,e.y]==xy && e.equal?(i.get_self) && e.list.equal?(i.instance_variable_get(:@list))
    end
    def allowed?(key,r)
      if CITY_DOORS.include?(key)
        return false unless r[:out]>r[:back] && @land_visits.include?(:east_to_motostoke)
        if key==:city_hotel
          visit=BlueGalarMotostokeFirstVisit.active
          return false unless visit && visit.jersey
        end
        if key==:city_lobby
          state=$PokemonGlobal.instance_variable_get(BlueGalarMotostokeLift::KEY)
          return false unless state.is_a?(Hash) && state.values_at(:owner,:starter)==r.values_at(:owner,:starter) &&
            state[:ascended].is_a?(Integer)&&state[:descended].is_a?(Integer)&&state[:ascended]>0 && state[:descended]<=state[:ascended]
        end
        return true
      end
      return r[:out]>r[:back] if LAND_ROLES.key?(key)
      case key
      when :town_entry then r[:out]>0 || @band.call($PokemonGlobal)==true
      when :ride_out then r[:out]==r[:back] && r[:out]<65535 && @band.call($PokemonGlobal)==true
      when :ride_back then r[:out]>r[:back] # Don't strand a genuine outbound rider.
      when :trail_exit,:trail_entry then r[:out]>0
      else true # Local escape from a room must never require the Band.
      end
    end
    def active_context?(t,scene,factory)
      tuple=owner
      tuple && tuple[0].equal?(t[:owner][0]) && tuple[1].equal?(t[:owner][1]) &&
        tuple[2,2]==t[:owner][2,2] && record==t[:state] && $game_player.equal?(t[:player]) &&
        scene.equal?(t[:scene]) && scene.equal?($scene) &&
        factory.equal?(t[:factory]) && factory.equal?($map_factory)
    end
  end
  private_constant :Contract
end
