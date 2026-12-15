# G08 detached access protocol. No save writes, no party transfers, no menu
# injection and no native transfer command. Existing shared travel performs
# transactional inventory/party handling only in a future authorized host.
module BlueGalarRegionalAccess
  PINS={}.freeze
  ID=7696
  NAME="GALAR_G08_POSTWICK_REGIONAL_AGENT".freeze
  TOWN=7000
  HOME=[7021,7,7,2].freeze
  AT=[36,18].freeze
  STAND=[36,19,8].freeze
  def self.publish!(cohort:,proof:,isolated:,inspect_role:,authorize_origin:,destinations:)
    return false if @adapter||!PINS.key?(cohort)||PINS[cohort]!=proof||
      !valid_proof?(proof)||![isolated,inspect_role,authorize_origin,destinations].all?{|x|x.is_a?(Proc)}||
      isolated.call!=true
    @adapter=Access.new(proof,isolated,inspect_role,authorize_origin,destinations)
    true
  end
  def self.valid_proof?(p)
    p.is_a?(Hash)&&p.keys.sort==[:base,:catalog,:cohort,:home,:port]&&
      p.values.all?{|d|d.is_a?(String)&&d.match?(/\A[a-f0-9]{64}\z/)}&&p[:home]!=p[:port]
  end
  def self.offer(i)
    @adapter ? @adapter.offer(i) : nil
  end
  def self.arrival(origin)
    @adapter ? @adapter.arrival(origin) : nil
  end
  def self.new_game(mode)
    @adapter ? @adapter.new_game(mode) : nil
  end
  class Access
    def initialize(proof,isolated,inspect_role,authorize_origin,destinations)
      @proof=proof.transform_values{|d|d.dup.freeze}.freeze
      @active,@verify,@authorize,@destinations=isolated,inspect_role,authorize_origin,destinations
    end
    def new_game(mode)
      # Existing native title decides whether this is a fresh title action.
      # Continue and visitor pathways never return the protagonist bedroom.
      return nil unless mode==:fresh_native_title&&ready?&&
        @authorize.call(:native_title,:galar,@proof)==true&&
        @verify.call(:galar_home,HOME.first,HOME[1,3],@proof[:home])==true
      HOME.dup.freeze
    end
    def arrival(origin)
      return nil unless ready?&&origin.is_a?(Hash)&&origin[:region]!=:galar&&
        @authorize.call(:physical_reciprocal_agent,origin,@proof)==true
      [TOWN,*STAND].freeze
    end
    def offer(i)
      return nil unless actual_agent?(i)&&@authorize.call(:physical_postwick_agent,i,@proof)==true
      candidates=@destinations.call(@proof)
      return nil unless candidates.is_a?(Hash)
      routes={}
      candidates.each do |key,row|
        next unless key.is_a?(Symbol)&&key!=:galar&&row.is_a?(Hash)&&row.keys.sort==[:arrival,:proof]&&
          valid_point?(row[:arrival])&&row[:arrival][0]!=HOME[0]&&row[:arrival][0]!=TOWN&&
          row[:proof].is_a?(String)&&row[:proof].match?(/\A[a-f0-9]{64}\z/)&&
          @authorize.call(:other_installed_physical_agent,[key,row],@proof)==true
        routes[key]=row[:arrival].dup.freeze
      end
      return nil unless actual_agent?(i)
      {routes:routes.freeze,engine_transfer_performed:false,requires_player_destination_confirmation:true}.freeze
    end
    private
    def valid_point?(p)
      p.is_a?(Array)&&p.size==4&&p.all?{|n|n.is_a?(Integer)&&n>=0}&&
        p.first>0&&[2,4,6,8].include?(p.last)
    end
    def ready?
      @active.call==true&&@verify.call(:galar_port,TOWN,STAND,@proof[:port])==true
    end
    def actual_agent?(i)
      m=$game_map
      return false unless ready?&&m&&m.map_id==TOWN&&$game_player&&[$game_player.x,$game_player.y,$game_player.direction]==STAND&&
        $game_temp&&!$game_temp.in_battle&&!$game_temp.player_transferring&&i&&$game_system&&
        i.equal?($game_system.map_interpreter)&&i.running?
      e=i.get_self
      e&&e.equal?(m.events[ID])&&e.id==ID&&e.map_id==TOWN&&e.name==NAME&&
        [e.x,e.y]==AT&&e.trigger==0&&e.list.equal?(i.instance_variable_get(:@list))
    end
  end
  private_constant :Access
end
