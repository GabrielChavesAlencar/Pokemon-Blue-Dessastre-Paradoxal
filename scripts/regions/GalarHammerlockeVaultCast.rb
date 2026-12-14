# Temporary adapter for Sonia's exact Vault Action. Exterior Raihan proof
# must be signed independently by the same candidate host.
module BlueGalarHammerlockeVaultCast
  def self.prepare(owner:,badge:,verify_vault:,verify_raihan:,dialogue:,bag:,armed:)
    return nil unless [owner,badge,verify_vault,verify_raihan,dialogue,bag,armed].all?{|p|p.is_a?(Proc)} &&
      defined?(BlueGalarHammerlockeVaultStory)
    Cast.new(owner,badge,verify_vault,verify_raihan,dialogue,bag,armed)
  end
  def self.publish!(c)
    return false unless !@active&&c.is_a?(Cast)
    @active=c
    true
  end
  def self.sonia!(i);@active ? @active.sonia!(i) : :blocked;end

  class Cast
    attr_reader :ledger
    def initialize(owner,badge,verify_vault,verify_raihan,dialogue,bag,armed)
      @owner,@verify_vault,@dialogue,@armed=owner,verify_vault,dialogue,armed
      verify=->(key,p,o){
        if key==:raihan
          @armed.call==true&&verify_raihan.call(p,o)==true
        else
          @pending&&p.equal?(@pending[0])&&physical?(@pending[1])
        end
      }
      @ledger=BlueGalarHammerlockeVaultStory.bind(owner:owner,badge:badge,verify:verify,bag:bag)
    end
    def sonia!(i)
      return :blocked if @busy||!physical?(i)||!@ledger.allow_vault?
      w=@owner.call
      return :blocked unless w.is_a?(Array)&&w.size==4&&w[0].equal?($PokemonGlobal)&&w[1].equal?($player)
      @busy=true
      begin
        return :blocked unless @dialogue.call(@ledger.allow_route6? ? :reward_retry : :tapestries,i)==true &&
          physical?(i)&&@owner.call==w&&@ledger.allow_vault?
        p={map:7034,owner:w[2],starter:w[3],complete:true}.freeze
        @pending=[p,i].freeze
        return :blocked unless @ledger.allow_route6?||@ledger.finish!(:sonia,p)
        @ledger.revive_reward!(p)
      ensure
        @pending=nil
        @busy=false
      end
    end
    private
    def physical?(i)
      return false unless @armed.call==true&&$game_map&&$game_map.map_id==7034&&
        $game_player&&[$game_player.x,$game_player.y,$game_player.direction]==[17,7,8]&&
        $game_system&&i&&i.equal?($game_system.map_interpreter)&&i.running?&&@verify_vault.call($game_map)==true
      actor=$game_map.events[7542]
      !!(actor&&actor.equal?(i.get_self)&&actor.map_id==7034&&actor.name=="GALAR_VAULT_SONIA_TAPESTRIES"&&
        [actor.x,actor.y,actor.trigger]==[17,6,0]&&actor.list.equal?(i.instance_variable_get(:@list)))
    end
  end
  private_constant :Cast
end
