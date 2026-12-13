# Opening ceremony only. This source is intentionally dormant until the exact
# approved rooms, native receiver and current owner's signed story are mounted.
module BlueGalarMotostokeArenaGate
  ROLES={motostoke_lobby:[7101,26,18],motostoke_arena:[7103,40,29]}.transform_values(&:freeze).freeze
  CONTACT={
    lobby_arena:[:motostoke_lobby,7340,[12,2],[12,3],8],
    arena_lobby:[:motostoke_arena,7341,[19,28],[19,27],2],
    rose:[:motostoke_arena,7342,[20,11],[20,12],8],
    taxi_staff:[:motostoke_arena,7343,[18,24],[18,25],8]
  }.transform_values{|row|row.map{|x|x.is_a?(Array) ? x.freeze : x}.freeze}.freeze
  PAIR={lobby_arena: :arena_lobby,arena_lobby: :lobby_arena}.freeze
  OPPOSITE={2=>8,8=>2}.freeze

  def self.configure!(pins:,map_attestation:,starter:,registration:,hotel_rest:,ceremony:,native_observer:)
    unless !@runtime && pins.is_a?(Hash) && pins.keys.sort==ROLES.keys.sort &&
        pins.values.all?{|x|x.is_a?(String) && x.match?(/\A[a-f0-9]{64}\z/)} &&
        [map_attestation,starter,registration,hotel_rest,ceremony,native_observer].all?{|x|x.is_a?(Proc)}
      raise ArgumentError,"unsigned Motostoke ceremony inputs"
    end
    @runtime=Runtime.new(pins,map_attestation,starter,registration,hotel_rest,ceremony,native_observer)
  end

  def self.authorize(key,i)
    @runtime&.authorize(key,i)==true
  end

  def self.talk(key,i)
    @runtime&.talk(key,i)==true
  end

  # The signed Scene_Map/MapFactory witness consumes the pending route only
  # for the exact stock transfer. No setter for coordinates or game flags here.
  def self.pending
    @runtime&.pending
  end

  def self.consume!(ticket,map,player,context)
    @runtime&.consume!(ticket,map,player,context)==true
  end

  class Runtime
    attr_reader :pending
    def initialize(pins,verify,starter,registration,rest,ceremony,observer)
      @pins=pins.transform_values{|v|v.dup.freeze}.freeze
      @verify,@starter,@registration,@rest,@ceremony,@observer=verify,starter,registration,rest,ceremony,observer
    end

    def authorize(key,i)
      return false unless PAIR.key?(key) && !@talking
      @pending=nil
      owner=identity
      return false unless owner && contact?(key,i)
      return false if key==:lobby_arena && @rest.call(owner[0])!=true
      role,_,_,stand,face=CONTACT.fetch(PAIR.fetch(key))
      ticket={identity:owner,source:$game_map,interpreter:i,key:key,role:role,
              target:[ROLES.fetch(role).first,*stand,OPPOSITE.fetch(face)].freeze}.freeze
      return false unless @observer.call(:arm,ticket)==true
      @pending=ticket
      true
    end

    def consume!(ticket,map,player,context)
      return false unless @pending && @pending.equal?(ticket)
      @pending=nil
      owner=identity
      key=ticket[:key]
      owner && owner[0].equal?(ticket[:identity][0]) && owner[1].equal?(ticket[:identity][1]) &&
        owner[2,2]==ticket[:identity][2,2] && map.equal?($game_map) && player.equal?($game_player) &&
        !map.equal?(ticket[:source]) && approved?(map,ticket[:role]) &&
        [map.map_id,player.x,player.y,player.direction]==ticket[:target] &&
        (key!=:lobby_arena || @rest.call(owner[0])==true) && @observer.call(ticket,context)==true
    end

    def talk(key,i)
      return false if @talking || ![:rose,:taxi_staff].include?(key)
      owner=identity
      return false unless owner && @rest.call(owner[0])==true && contact?(key,i)
      return false unless @observer.call(:verified_arena_entry,owner)==true
      @talking=true
      @ceremony.call(key,i,owner)==true
    ensure
      @talking=false if owner
    end

    private
    def identity
      return nil unless $PokemonGlobal && $player
      starter=@starter.call($PokemonGlobal)
      jersey=@registration.call($PokemonGlobal)
      return nil unless starter.is_a?(Hash) && starter[:owner_id]==$player.id &&
        starter[:personal_id].is_a?(Integer) && jersey.is_a?(String) && jersey.match?(/\A\d{3}\z/)
      [$PokemonGlobal,$player,starter[:personal_id],jersey.dup.freeze].freeze
    end

    def approved?(map,role)
      map && [map.map_id,map.width,map.height]==ROLES.fetch(role) &&
        @verify.call(map,role,@pins.fetch(role))==true
    end

    def contact?(key,i)
      role,event,at,stand,face=CONTACT.fetch(key)
      return false unless $game_temp && !$game_temp.in_battle && !$game_temp.player_transferring &&
        $game_system && i && i.equal?($game_system.map_interpreter) && i.running? &&
        $game_player && [$game_player.x,$game_player.y,$game_player.direction]==[*stand,face] &&
        approved?($game_map,role)
      e=$game_map.events[event]
      e && e.map_id==$game_map.map_id && [e.x,e.y]==at && e.trigger==0 &&
        e.name=="GALAR_CEREMONY_#{key.to_s.upcase}" && e.equal?(i.get_self) &&
        e.list.equal?(i.instance_variable_get(:@list))
    end
  end
  private_constant :Runtime
end
