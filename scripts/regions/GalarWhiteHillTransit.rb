# White Hill is a real train arrival distinct from Route 10 and Wyndon.
# No stock or regional train list is altered by loading this source.
module BlueGalarWhiteHillTransit
  KEY=:@blue_galar_white_hill_train_v1
  STATION=7033
  ROAD=7020
  WYNDON=7010
  ARRIVAL=[STATION,4,7,6].freeze
  PAIR={station_to_r10:[STATION,7370,[12,12],[12,11],2,[ROAD,7,79,2]],
        r10_to_station:[ROAD,7371,[7,78],[7,79],8,[STATION,12,11,8]]}.
    transform_values{|r|r.map{|x|x.is_a?(Array) ? x.freeze : x}.freeze}.freeze
  def self.bind!(owner:,eight_badges:,verify:,arm:)
    return false if @active || ![owner,eight_badges,verify,arm].all?{|cb|cb.is_a?(Proc)}
    @active=Stage.new(owner,eight_badges,verify,arm)
    true
  end
  def self.active
    @active
  end
  def self.authorize(key,i)
    @active&.authorize(key,i)==true
  end

  class Stage
    def initialize(owner,badges,verify,arm)
      @owner,@badges,@verify,@arm=owner,badges,verify,arm
    end

    def record_train(receipt)
      who=identity
      return false unless who && $game_map && $game_map.map_id==STATION &&
        receipt.is_a?(Hash) && receipt[:origin_role]==:hammerlocke_station &&
        receipt[:arrival]==ARRIVAL && receipt.values_at(:owner,:starter)==who[2,2] &&
        @verify.call(:white_hill_train_arrival,receipt,who)==true
      row=state(who)
      row && !row[:arrived] && write(who,row,arrived:true)
    end

    def discover_wyndon(receipt)
      who=identity
      row=who && state(who)
      return false unless row && row[:arrived] && !row[:wyndon] && $game_map && $game_map.map_id==WYNDON &&
        receipt.is_a?(Hash) && receipt.values_at(:owner,:starter)==who[2,2] &&
        @verify.call(:first_wyndon_walk_arrival,receipt,who)==true
      write(who,row,wyndon:true)
    end

    def wyndon_on_train_list?
      who=identity
      who && state(who)&.fetch(:wyndon)==true
    end

    def authorize(key,i)
      who=identity
      row=who && state(who)
      return false unless row && row[:arrived] && PAIR.key?(key) &&
        $game_temp && !$game_temp.in_battle && !$game_temp.player_transferring &&
        i && $game_system && i.equal?($game_system.map_interpreter) && i.running?
      map,event,cap,stand,face,target=PAIR.fetch(key)
      return false unless $game_map && $game_map.map_id==map && $game_player &&
        [$game_player.x,$game_player.y,$game_player.direction]==[*stand,face]
      actor=$game_map.events[event]
      return false unless actor && actor.map_id==map && [actor.x,actor.y]==cap && actor.trigger==0 &&
        actor.name=="GALAR_WHITE_HILL_#{key.to_s.upcase}" && actor.equal?(i.get_self) &&
        actor.list.equal?(i.instance_variable_get(:@list))
      ticket={token:key,interpreter:i,owner:who,source:$game_map,target:target}.freeze
      return false unless @verify.call(:local_white_hill, ticket,who)==true
      @arm.call(ticket)==true
    end

    private
    def identity
      who=@owner.call
      return nil unless who.is_a?(Array)&&who.size==4&&who[0]&&who[1]&&
        who[0].equal?($PokemonGlobal)&&who[1].equal?($player)&&$player.id==who[2]&&
        who[3].is_a?(Integer)&&@badges.call(who[0])==true
      who
    end
    def state(who)
      first={schema:1,owner:who[2],starter:who[3],arrived:false,wyndon:false}.freeze
      return first unless who[0].instance_variable_defined?(KEY)
      row=who[0].instance_variable_get(KEY)
      return nil unless row.is_a?(Hash)&&row.keys.sort==first.keys.sort &&
        row.values_at(:schema,:owner,:starter)==first.values_at(:schema,:owner,:starter)&&
        [row[:arrived],row[:wyndon]].all?{|x|x==true||x==false}&&(!row[:wyndon]||row[:arrived])
      row
    end
    def write(who,row,**delta)
      return false unless identity==who&&state(who)==row
      who[0].instance_variable_set(KEY,row.merge(delta).freeze)
      true
    end
  end
  private_constant :Stage
end
