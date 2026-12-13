# Opening ceremony for the top-down Galar adaptation. Does not open Kabu,
# DLC, the stock Fly move, arbitrary locations, or post-game arenas.
module BlueGalarMotostokeCeremony
  PINS={}.freeze
  KEY=:@blue_galar_motostoke_ceremony_v1
  REQUIRED=[:rose,:taxi_staff,:r03_hop].freeze
  HOP_TYPE=:BLUE_GALAR_MOTOSTOKE_R03_HOP
  RIVAL={GROOKEY:0,SCORBUNNY:1,SOBBLE:2}.freeze
  COUNTERPART={0=>:SOBBLE,1=>:GROOKEY,2=>:SCORBUNNY}.freeze

  def self.configure!(revision:,**deps)
    raise ArgumentError,"not a signed opening ceremony" unless !@chapter && PINS.key?(revision)
    @chapter=Opening.new(PINS.fetch(revision),**deps)
  end

  def self.active
    @chapter
  end

  class Opening
    def initialize(pin,contact:,starter:,registration:,actual_hotel_rest:,rival_battle:)
      raise ArgumentError,"incorrect first ceremony pins" unless pin.is_a?(String) && pin.match?(/\A[a-f0-9]{64}\z/) &&
        [contact,starter,registration,actual_hotel_rest,rival_battle].all?{|v|v.is_a?(Proc)}
      @pin=pin.dup.freeze
      @contact,@starter,@registration,@hotel,@rival=contact,starter,registration,actual_hotel_rest,rival_battle
    end

    def played?
      now=identity
      now && (r=progress(now)) && r[:ceremony]==true
    end

    def taxi_permission?
      now=identity
      now && (r=progress(now)) && r.values_at(:ceremony,:taxi)==[true,true]
    end

    def r03_entry_permitted?
      now=identity
      now && (r=progress(now)) && r.values_at(:ceremony,:hop)==[true,true]
    end

    def talk(which,i)
      return false if @dialogue || !REQUIRED.include?(which) || !contact?(which,i)
      o=identity
      return false unless o
      r=progress(o)
      return false unless r
      @dialogue=true
      case which
      when :rose
        return true if r[:ceremony]
        # Room ticket, same registered owner and completed native Inn rest
        # already verified by identity/progress. Present the actual jersey.
        return false unless pbConfirmMessage("Está pronto para a cerimônia de abertura?")
        return false unless same?(o,r,which,i)
        pbMessage("Rose: Bem-vindos ao Desafio de Ginásios de Galar! Desafiante do uniforme #{o[4]}.")
        return false unless same?(o,r,which,i)
        write(o,r,ceremony:true)
      when :taxi_staff
        return false unless r[:ceremony]
        return true if r[:taxi]
        pbMessage("Funcionário da Liga: Agora você pode usar o Táxi Aéreo para destinos habilitados que já visitou.")
        return false unless same?(o,r,which,i)
        write(o,r,taxi:true)
      when :r03_hop
        return false unless r[:ceremony]
        return true if r[:hop]
        v=RIVAL.fetch(o[3])
        team=[[:WOOLOO,11],[:ROOKIDEE,12],[COUNTERPART.fetch(v),14]]
        witness=@rival.call(HOP_TYPE,"Hop",v,team,o[1],i)
        return false unless witness.is_a?(Hash) && witness[:result]==1 &&
          witness[:role]==:opponent_not_ally && witness[:team]==team && witness[:player].equal?(o[1]) &&
          same?(o,r,which,i)
        write(o,r,hop:true)
      end
    ensure
      @dialogue=false if r
    end

    private

    def identity
      return nil unless $PokemonGlobal && $player
      token=@starter.call($PokemonGlobal)
      return nil unless token.is_a?(Hash) && token[:owner_id]==$player.id && token[:personal_id].is_a?(Integer) &&
        RIVAL.key?(token[:species])
      jersey=@registration.call($PokemonGlobal)
      return nil unless jersey.is_a?(String) && jersey.match?(/\A\d{3}\z/)
      [$PokemonGlobal,$player,token[:personal_id],token[:species],jersey].freeze
    end

    def progress(now)
      seed={schema:1,owner:now[1].id,starter:now[2],jersey:now[4],ceremony:false,taxi:false,hop:false}.freeze
      return @hotel.call(now[0])==true ? seed : nil unless now[0].instance_variable_defined?(KEY)
      r=now[0].instance_variable_get(KEY)
      return nil unless r.is_a?(Hash) && r.keys.sort==seed.keys.sort &&
        r.values_at(:schema,:owner,:starter,:jersey)==seed.values_at(:schema,:owner,:starter,:jersey) &&
        [:ceremony,:taxi,:hop].all?{|k|r[k]==true||r[k]==false} && (!(r[:taxi]||r[:hop])||r[:ceremony])
      r
    end

    def contact?(actor,i)
      $game_system && i && i.equal?($game_system.map_interpreter) && i.running? &&
        $game_temp && !$game_temp.in_battle && !$game_temp.player_transferring &&
        @contact.call(actor,i,@pin)==true
    end

    def same?(o,r,which,i)
      now=identity
      now && now[0].equal?(o[0]) && now[1].equal?(o[1]) && now[2,3]==o[2,3] && progress(now)==r &&
        contact?(which,i)
    end

    def write(o,r,**delta)
      o[0].instance_variable_set(KEY,r.merge(delta).freeze)
      true
    end
  end
  private_constant :Opening
end
