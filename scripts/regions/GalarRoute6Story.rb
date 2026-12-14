# Sword/Shield Route 6 before Stow-on-Side. Data and receipts only.
# The engine must prove the route's signed native band, actor and battle.
module BlueGalarRoute6Story
  KEY=:@blue_galar_route6_v1
  ORDER=[:yell_one,:yell_two,:hop,:opal].freeze
  TEAMS={yell_one:[[:STUNKY,0,29,0],[:LINOONE,1,30,1]],yell_two:[[:LIEPARD,0,30,1]]}.
    transform_values{|v|v.map(&:freeze).freeze}.freeze
  def self.bind(owner:,vault_done:,verify:)
    return nil unless [owner,vault_done,verify].all?{|f|f.is_a?(Proc)}
    Ledger.new(owner,vault_done,verify)
  end
  # Source rows only: no fishing or tree methods are enabled by this file.
  def self.land(edition,method)
    return nil unless [:sword,:shield].include?(edition)
    sword=edition==:sword
    if method==:hidden
      rows=[[:SILICOBRA,0,30],[:DURANT,0,sword ? 20 : 5],[:HEATMOR,0,sword ? 5 : 20],
            [:DUSKULL,0,18],[:SKORUPI,0,10],[:HIPPOPOTAS,0,10],[:TORKOAL,0,5],[:HAWLUCHA,0,2]]
      levels=[28,30].freeze
    elsif method==:visible
      rows=[[:YAMASK,1,35],[:HELIOPTILE,0,29],[:DUGTRIO,0,20],[:MARACTUS,0,10],
            [:AXEW,0,sword ? 5 : 1],[:TRAPINCH,0,sword ? 1 : 5]]
      levels=[29,33].freeze
    else
      return nil
    end
    {levels:levels,rows:rows.map(&:freeze).freeze}.freeze
  end

  class Ledger
    def initialize(owner,vault,verify);@owner,@vault,@verify=owner,vault,verify;end
    def allow_entry?;!current.nil?;end
    def pending;o=current;n=o&&stage(o);n&&ORDER.fetch(n,nil);end
    def road_open?;o=current;!!(o&&stage(o)==ORDER.size);end
    def record!(key,p)
      return false if @busy||!p.is_a?(Hash)
      o=current
      n=o&&stage(o)
      return false unless n&&ORDER.fetch(n,nil)==key&&p.values_at(:owner,:starter)==o[2,2]
      if TEAMS.key?(key)
        return false unless p.values_at(:kind,:result,:roster)==[:native_trainer_win,1,TEAMS.fetch(key)]
      else
        return false unless p.values_at(:kind,:complete)==[:native_dialogue,true]
      end
      @busy=true
      begin
        return false unless @verify.call(key,p,o)==true&&same?(o,current)&&stage(o)==n
        o[0].instance_variable_set(KEY,{schema:1,owner:o[2],starter:o[3],stage:n+1}.freeze)
        true
      ensure
        @busy=false
      end
    end
    private
    def current
      o=@owner.call
      return nil unless o.is_a?(Array)&&o.size==4&&o[0]&&o[1]&&o[0].equal?($PokemonGlobal)&&
        o[1].equal?($player)&&o[2].is_a?(Integer)&&o[2]==$player.id&&o[3].is_a?(Integer)&&
        o[3].between?(0,0xffff_ffff)&&@vault.call(o)==true
      o.dup.freeze
    end
    def same?(o,p);p&&o[0].equal?(p[0])&&o[1].equal?(p[1])&&o[2,2]==p[2,2];end
    def stage(o)
      return 0 unless o[0].instance_variable_defined?(KEY)
      s=o[0].instance_variable_get(KEY)
      return nil unless s.is_a?(Hash)&&s.keys.sort==[:owner,:schema,:stage,:starter]&&
        s.values_at(:schema,:owner,:starter)==[1,o[2],o[3]]&&s[:stage].is_a?(Integer)&&s[:stage].between?(0,ORDER.size)
      s[:stage]
    end
  end
  private_constant :Ledger
end
