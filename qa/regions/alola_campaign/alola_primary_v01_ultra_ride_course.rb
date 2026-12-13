# frozen_string_literal: true
# Native Ultra Warp Ride logic is deterministic before screen/input wiring.
# All white portals in the first trip lead to Ultra Megalopolis.
module BlueAlolaV01UltraRideCourse
  TRACK=[
    [10,1,:energy],[18,0,:storm],[27,2,:energy],[36,1,:storm],
    [48,0,:energy],[59,2,:storm],[72,1,:energy],[84,0,:storm],
    [96,2,:energy],[110,1,:storm],
    [123,0,:white],[132,2,:white],[141,1,:white],
  ].map(&:freeze).freeze
  LENGTH=148
  MAX_FRAMES=250
  ENDPOINT=6092

  class Ride
    attr_reader :lane,:distance,:energy,:result,:rings,:hits,:frames,:arrivals_at
    def initialize
      @lane=1
      @distance=@rings=@hits=@frames=@index=0
      @energy=2
      @result=:flying
      @arrivals_at=nil
    end
    def left; steer(-1); end
    def right; steer(1); end
    def steer(d)
      return false unless @result==:flying && [-1,1].include?(d)
      @lane=(@lane+d).clamp(0,2)
      true
    end
    def speed; 1+(@energy/3); end
    def upcoming; TRACK.drop(@index); end
    def cancel
      @result=:aborted if @result==:flying
      @result
    end
    def advance
      return @result unless @result==:flying
      @frames+=1
      @distance+=speed
      while (row=TRACK[@index]) && row[0]<=@distance
        @index+=1
        next if row[1]!=@lane
        case row[2]
        when :energy
          @energy=[@energy+2,8].min
          @rings+=1
        when :storm
          @energy=[@energy-3,0].max
          @hits+=1
        when :white
          @arrivals_at=ENDPOINT
          @result=:arrived
          return @result
        end
      end
      @result=:missed if @distance>=LENGTH || @frames>=MAX_FRAMES
      @result
    end
  end
end
