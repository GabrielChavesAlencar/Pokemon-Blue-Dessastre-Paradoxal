# Route selection for the existing stadium doorway and fire challenge actions.
# Does not teleport or write badges. A signed stock transfer observes arrivals.
module BlueGalarKabuDoorPolicy
  LOBBY=7101
  ARENA=7103
  TARGETS={litwick: :LITWICK,vulpix: :VULPIX,sizzlipede: :SIZZLIPEDE}.freeze
  def self.bind(mission:,owner:,phase:,admission:,verify:,score:)
    return nil unless mission.is_a?(Integer)&&mission.between?(7940,7959)&&
      [owner,phase,admission,verify,score].all?{|p|p.is_a?(Proc)}
    Doors.new(mission,owner,phase,admission,verify,score)
  end
  class Doors
    def initialize(mission,owner,phase,admission,verify,score)
      @mission,@owner,@phase,@admission,@verify,@score=mission,owner,phase,admission,verify,score
    end
    # Returned value names a signed Command201 branch. Opening ceremony is
    # delegated to the original existing gate, never reimplemented here.
    def request(key,ticket)
      own=identity
      return nil unless own&&ticket.is_a?(Hash)&&ticket.frozen?&&ticket[:owner]==own&&
        ticket[:source].equal?($game_map)&&@verify.call(key,ticket,own)==true
      m=$game_map.map_id
      phase=@phase.call(own)
      case key
      when :lobby_main
        return nil unless m==LOBBY
        case phase
        when :ceremony then :legacy_ceremony
        when :fire_challenge
          return :lobby_to_mission if @admission.call(own)==true
          nil
        else nil
        end
      when :mission_retreat
        return :mission_to_lobby if m==@mission&&phase==:fire_challenge&&@admission.call(own)==true
        nil
      when :mission_finish
        return nil unless m==@mission&&phase==:fire_challenge&&@admission.call(own)==true
        result=@score.call(ticket,own)
        return :mission_to_arena if earned?(result,own)
        nil
      else nil
      end
    end
    private
    def identity
      o=@owner.call
      return nil unless $game_map&&$PokemonGlobal&&$player&&o.is_a?(Array)&&o.size==4&&
        o[0].equal?($PokemonGlobal)&&o[1].equal?($player)&&o[2]==$player.id&&o[3].is_a?(Integer)
      o
    end
    def earned?(r,o)
      return false unless r.is_a?(Hash)&&r.frozen?&&r[:complete]==true&&r[:map]==@mission&&
        r.values_at(:owner,:starter)==o[2,2]&&@verify.call(:score,r,o)==true
      scored=r[:captures_and_player_knockouts]
      scored.is_a?(Array)&&scored.size.between?(3,5)&&scored.each_with_index.all?{|row,k|
        row.is_a?(Array)&&row.size==4&&row[3]==k+1&&TARGETS[row[0]]==row[1]&&
        [:captured,:player_ko].include?(row[2])}&&
        scored[0...-1].sum{|row|row[2]==:captured ? 2 : 1}<5&&scored.sum{|row|row[2]==:captured ? 2 : 1}>=5
    end
  end
  private_constant :Doors
end
