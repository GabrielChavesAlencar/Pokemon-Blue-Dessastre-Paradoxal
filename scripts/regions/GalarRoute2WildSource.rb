# First-visit Rota 2 grass pools, not rates for rolling a new encounter.
# Source region: z_r0201 hidden and z_r0201_ground visible. The approved
# first-visit board has no source-backed lake, western detour or fishing role.
module BlueGalarRoute2WildSource
  MAP=7012
  PINS={}.freeze
  EARLY=[[:BLIPBUG,:base,40,4,6],[:ROOKIDEE,:base,25,4,6],[:edition_grass,:base,20,4,6],
         [:PURRLOIN,:base,10,4,6],[:HOOTHOOT,:base,5,4,6]].map(&:freeze).freeze
  FIELD=[[:SKWOVET,:base,38,5,7],[:ROOKIDEE,:base,30,5,7],[:NICKIT,:base,15,5,7],
         [:CHEWTLE,:base,10,5,7],[:YAMPER,:base,5,5,7],[:ZIGZAGOON,:galarian,2,5,7]].map(&:freeze).freeze
  CHOICE={sword: :SEEDOT,shield: :LOTAD}.freeze

  def self.prepare(revision:,map_pin:,grass:,width:,height:,verify:,eligible:,edition:)
    return nil unless PINS.key?(revision)&&map_pin.is_a?(String)&&map_pin.match?(/\A[0-9a-f]{64}\z/)&&
      [width,height].all?{|n|n.is_a?(Integer)&&n.between?(12,512)}&&grass.is_a?(Array)&&grass.size.between?(1,95)&&
      grass.uniq.size==grass.size&&grass.all?{|t|t.is_a?(Array)&&t.size==2&&t.all?{|n|n.is_a?(Integer)&&n>=0}&&
        t[0]<width&&t[1]<height}&&[verify,eligible,edition].all?{|p|p.is_a?(Proc)}
    signature=BlueGalarRailEngineEnvelope.sha256((["galar:route2:wild:v1",map_pin,"#{width},#{height}"]+
      grass.sort.map{|p|p.join(",")}).join("\n"))
    return nil unless PINS[revision]==signature
    Candidate.new(map_pin.dup.freeze,(grass.map{|p|p.dup.freeze}).freeze,verify,eligible,edition)
  end

  class Candidate
    def initialize(pin,grass,verify,eligible,edition)
      @pin,@grass,@verify,@eligible,@edition=pin,grass,verify,eligible,edition
      @hidden=CHOICE.to_h{|mode,sp|[mode,EARLY.map{|k,f,w,lo,hi|[k==:edition_grass ? sp : k,f,w,lo,hi].freeze}.freeze]}.freeze
    end
    def table(method,at)
      m=$game_map
      return nil unless m&&m.map_id==MAP&&$game_player&&$PokemonGlobal&&$player&&
        @eligible.call($PokemonGlobal,$player)==true&&@verify.call(m,MAP,@pin)==true&&
        @grass.include?(at)&&m.terrain_tag(*at)&.id==:TallGrass
      variant=@edition.call($PokemonGlobal)
      return nil unless CHOICE.key?(variant)
      case method
      when :hidden_land then @hidden[variant]
      when :visible_field then FIELD
      else nil
      end
    end
  end
  private_constant :Candidate
end
