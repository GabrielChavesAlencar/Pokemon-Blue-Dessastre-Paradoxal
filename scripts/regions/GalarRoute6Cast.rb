# Route 6 Action pages, consumed only by a signed Windows scratch host.
# No hook or trainer battle is registered simply by loading this file.
module BlueGalarRoute6Cast
  IDS={yell_one:7551,yell_two:7552,hop:7553,opal:7554}.freeze

  # battle_dispatch must call the real trainer battle, and battle_witness
  # checks the resulting native combat receipt against the signed trainer.
  def self.prepare(owner:,vault_done:,cast_attest:,battle_dispatch:,battle_witness:,dialogue:,armed:)
    return nil unless [owner,vault_done,cast_attest,battle_dispatch,battle_witness,dialogue,armed].all?{|f|f.is_a?(Proc)}&&
      defined?(BlueGalarRoute6Story)
    Cast.new(owner,vault_done,cast_attest,battle_dispatch,battle_witness,dialogue,armed)
  end
  def self.publish!(x)
    return false unless !@active&&x.is_a?(Cast)
    @active=x
    true
  end
  def self.act!(key,i);@active ? @active.act!(key,i) : :blocked;end

  class Cast
    attr_reader :ledger
    def initialize(owner,vault,attest,dispatch,witness,dialogue,armed)
      @owner,@attest,@dispatch,@witness,@dialogue,@armed=owner,attest,dispatch,witness,dialogue,armed
      @ledger=BlueGalarRoute6Story.bind(owner:owner,vault_done:vault,verify:->(key,p,o){
        e=@event
        e&&e[0]==key&&p.equal?(e[1])&&same?(o,e[2])&&physical?(key,e[3])})
    end
    def act!(key,i)
      return :blocked if @busy||!IDS.key?(key)||@ledger.pending!=key||!physical?(key,i)
      own=@owner.call
      return :blocked unless own.is_a?(Array)&&own.size==4&&own[0].equal?($PokemonGlobal)&&own[1].equal?($player)
      @busy=true
      begin
        team=BlueGalarRoute6Story::TEAMS[key]
        if team
          result=@dispatch.call(key,team,i)
          return :retry unless result&&@witness.call(key,team,result,own)==true
          p={owner:own[2],starter:own[3],kind: :native_trainer_win,result:1,roster:team}.freeze
        else
          return :retry unless @dialogue.call(key,i)==true
          p={owner:own[2],starter:own[3],kind: :native_dialogue,complete:true}.freeze
        end
        return :blocked unless same?(own,@owner.call)&&@ledger.pending==key&&physical?(key,i)
        @event=[key,p,own,i].freeze
        @ledger.record!(key,p)==true ? :progressed : :blocked
      ensure
        @event=nil
        @busy=false
      end
    end
    private
    def same?(a,b);b.is_a?(Array)&&b.size==4&&a[0].equal?(b[0])&&a[1].equal?(b[1])&&a[2,2]==b[2,2];end
    def physical?(key,i)
      return false unless @armed.call==true&&$game_map&&$game_player&&$game_system&&$game_temp&&
        !$game_temp.in_battle&&!$game_temp.player_transferring&&i&&i.equal?($game_system.map_interpreter)&&i.running?
      actor=$game_map.events[IDS.fetch(key)]
      !!(actor&&actor.equal?(i.get_self)&&actor.map_id==$game_map.map_id&&
         actor.name=="GALAR_R06_"+key.to_s.upcase&&actor.trigger==0&&
         actor.list.equal?(i.instance_variable_get(:@list))&&
         @attest.call(key,$game_map,actor,[$game_player.x,$game_player.y,$game_player.direction].freeze)==true)
    end
  end
  private_constant :Cast
end
