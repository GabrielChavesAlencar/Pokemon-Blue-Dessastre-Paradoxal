# Route 5 main story. Has no installer or event loader by itself.
# Source gameplay: https://marriland.com/sword-shield/walkthrough/water-badge/route-5/
module BlueGalarRoute5Story
  MODE=:galar_route5_v1
  KEY=:@blue_galar_route5_v1
  MAP=7015
  POST_KEEP=7003
  NEXT_TOWN=7004
  ORDER=[:yell_first,:yell_second,:doctor,:hop].freeze
  FIRST=[[:ZIGZAGOON,1,17,0].freeze,[:THIEVUL,0,18,0].freeze].freeze
  SECOND=[[:SABLEYE,0,18,0].freeze].freeze
  HOP=[[:WOOLOO,0,18,0].freeze,[:CORVISQUIRE,0,19,0].freeze].freeze
  STARTERS={GROOKEY: :DRIZZILE,SCORBUNNY: :THWACKEY,SOBBLE: :RABOOT}.freeze

  def self.bind(owner:,grass_badge:,verify_contact:,bike_status:,grant_land:,bag:)
    return nil unless [owner,grass_badge,verify_contact,bike_status,grant_land,bag].all?{|f|f.is_a?(Proc)}
    Ledger.new(owner,grass_badge,verify_contact,bike_status,grant_land,bag)
  end

  class Ledger
    def initialize(owner,badge,contact,bike,grant,bag)
      @owner,@badge,@contact,@bike,@grant,@bag=owner,badge,contact,bike,grant,bag
    end
    def pending
      own=identity
      saved=own&&state(own)
      saved&&ORDER[saved[:index]]
    end
    def enter_from_turffield?(ticket)
      own=identity
      !!(own&&state(own)&&auth(:enter,ticket,own,POST_KEEP)&&ticket[:to]==MAP&&ticket[:kind]==:physical_door)
    end
    def leave?(destination,ticket)
      own=identity
      saved=own&&state(own)
      return false unless saved&&[POST_KEEP,NEXT_TOWN].include?(destination)&&
        auth(:leave,ticket,own,MAP)&&ticket[:to]==destination&&ticket[:kind]==:physical_door
      destination==POST_KEEP || saved[:index]==ORDER.size
    end
    def battle!(key,receipt)
      own=identity
      saved=own&&state(own)
      return false unless saved&&[:yell_first,:yell_second,:hop].include?(key)&&ORDER[saved[:index]]==key&&
        auth(key,receipt,own,MAP)&&receipt[:result]==1&&receipt[:kind]==:real_trainer_result&&
        receipt[:opponent]==key&&receipt[:single]==true&&roster(key,own)==receipt[:roster]
      advance(own,saved)
    end
    def doctor!(ticket)
      return :busy if @granting
      own=identity
      saved=own&&state(own)
      return :not_ready unless saved&&ORDER[saved[:index]]==:doctor&&
        auth(:doctor,ticket,own,MAP)&&ticket[:kind]==:real_action
      status=@bike.call(own)
      return :not_ready unless [:absent,:land,:water].include?(status)
      token=Object.new
      @granting=token
      if status==:absent
        return :try_again unless @grant.call(own,ticket)==true&&@bike.call(own)==:land
      end
      advance(own,saved) ? (status==:absent ? :granted_land : :already_owned) : :try_again
    ensure
      @granting=nil if token&&@granting.equal?(token)
    end
    def revive!(ticket)
      return :busy if @reward
      own=identity
      saved=own&&state(own)
      return :not_ready unless saved&&saved[:index]==ORDER.size&&auth(:revive,ticket,own,MAP)&&ticket[:kind]==:real_action
      return :taken if saved[:revive]
      b=@bag.call(own)
      return :not_ready unless b&&b.respond_to?(:quantity)&&b.respond_to?(:add_all)&&b.respond_to?(:remove_all)
      token=Object.new
      @reward=token
      before=b.quantity(:REVIVE)
      added=b.add_all(:REVIVE,1)
      delta=b.quantity(:REVIVE)-before
      if identity!=own||state(own)!=saved||added!=true||delta!=1
        b.remove_all(:REVIVE,delta) if delta>0
        raise "Route 5 pending Revive changed the bag on failure" unless b.quantity(:REVIVE)==before
        return :retry
      end
      own.first.instance_variable_set(KEY,saved.merge(revive:true).freeze)
      :granted
    ensure
      @reward=nil if token&&@reward.equal?(token)
    end
    private
    def identity
      o=@owner.call
      return nil unless o.is_a?(Array)&&o.size==5&&$PokemonGlobal&&$player&&o[0].equal?($PokemonGlobal)&&
        o[1].equal?($player)&&o[2].is_a?(Integer)&&o[2]==$player.id&&o[3].is_a?(Integer)&&
        STARTERS.key?(o[4])&&@badge.call(o)==true
      o.freeze
    end
    def state(own)
      init={schema:MODE,owner:own[2],starter:own[3],species:own[4],index:0,revive:false}.freeze
      return init unless own.first.instance_variable_defined?(KEY)
      saved=own.first.instance_variable_get(KEY)
      return nil unless saved.is_a?(Hash)&&saved.keys.sort==init.keys.sort&&
        saved.values_at(:schema,:owner,:starter,:species)==init.values_at(:schema,:owner,:starter,:species)&&
        saved[:index].is_a?(Integer)&&saved[:index].between?(0,ORDER.size)&&
        [true,false].include?(saved[:revive])&&(!saved[:revive]||saved[:index]==ORDER.size)
      saved
    end
    def auth(key,r,own,map)
      r.is_a?(Hash)&&$game_map&&map==$game_map.map_id&&r[:map]==map&&
        r.values_at(:owner,:starter)==own[2,2]&&@contact.call(key,r,own)==true
    end
    def roster(key,own)
      case key
      when :yell_first then FIRST
      when :yell_second then SECOND
      when :hop then HOP+[[STARTERS.fetch(own[4]),0,21,0]]
      end
    end
    def advance(own,saved)
      return false unless identity==own&&state(own)==saved
      own.first.instance_variable_set(KEY,saved.merge(index:saved[:index]+1).freeze)
      true
    end
  end
  private_constant :Ledger
end
