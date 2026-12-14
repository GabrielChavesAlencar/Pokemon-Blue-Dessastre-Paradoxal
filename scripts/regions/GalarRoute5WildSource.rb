# Original Sword/Shield Route 5 grass pools by encounter method.
# https://www.serebii.net/pokearth/galar/route5.shtml
# Source-only until the exact signed world registers a native method.
module BlueGalarRoute5WildSource
  MAP=7015
  PINS={}.freeze
  POOLS={
    sword:{
      hidden_land:[[:DOTTLER,:base,26,16,18],[:ESPURR,:base,20,16,18],[:NUZLEAF,:base,20,16,18],
        [:SWIRLIX,:base,14,16,18],[:DEWPIDER,:base,5,16,18],[:APPLIN,:base,10,16,18],[:NINCADA,:base,5,16,18]],
      visible_field:[[:STUFFUL,:base,35,19,21],[:SWIRLIX,:base,30,19,21],[:MINCCINO,:base,15,19,21],
        [:WOBBUFFET,:base,10,19,21],[:FARFETCHD,:galarian,5,19,21],[:DRIFLOON,:base,5,19,21]]
    },
    shield:{
      hidden_land:[[:DOTTLER,:base,26,16,18],[:ESPURR,:base,20,16,18],[:LOMBRE,:base,20,16,18],
        [:SPRITZEE,:base,14,16,18],[:DEWPIDER,:base,5,16,18],[:APPLIN,:base,10,16,18],[:NINCADA,:base,5,16,18]],
      visible_field:[[:STUFFUL,:base,35,19,21],[:SPRITZEE,:base,30,19,21],[:MINCCINO,:base,20,19,21],
        [:WOBBUFFET,:base,10,19,21],[:DRIFLOON,:base,5,19,21]]
    }
  }.transform_values{|tables|tables.transform_values{|rows|rows.map(&:freeze).freeze}.freeze}.freeze
  def self.prepare(revision:,map_pin:,grass:,width:,height:,verify:,eligible:,edition:,registered:)
    return nil unless PINS.key?(revision)&&map_pin.is_a?(String)&&map_pin.match?(/\A[0-9a-f]{64}\z/)&&
      [width,height].all?{|n|n.is_a?(Integer)&&n.between?(12,512)}&&grass.is_a?(Array)&&grass.size==159&&
      grass.uniq.size==159&&grass.all?{|p|p.is_a?(Array)&&p.size==2&&p[0].is_a?(Integer)&&p[1].is_a?(Integer)&&
        p[0].between?(0,width-1)&&p[1].between?(0,height-1)}&&
      [verify,eligible,edition,registered].all?{|p|p.is_a?(Proc)}
    signature=BlueGalarRailEngineEnvelope.sha256((["galar:route5:wild:v1",map_pin,"#{width},#{height}"]+
       grass.sort.map{|p|p.join(",")}).join("\n"))
    return nil unless PINS[revision]==signature
    return nil unless POOLS.values.all?{|tables|tables.values.all?{|rows|
      rows.sum{|r|r[2]}==100&&rows.all?{|species,form,*_|registered.call(species,form)==true}}}
    Candidate.new(map_pin.dup.freeze,grass.map{|p|p.dup.freeze}.freeze,verify,eligible,edition)
  end
  class Candidate
    def initialize(pin,grass,verify,eligible,edition)
      @pin,@grass,@verify,@eligible,@edition=pin,grass,verify,eligible,edition
    end
    def table(method,at)
      m=$game_map
      return nil unless m&&m.map_id==MAP&&$game_player&&$PokemonGlobal&&$player&&
        @eligible.call($PokemonGlobal,$player)==true&&@verify.call(m,MAP,@pin)==true&&
        @grass.include?(at)&&m.terrain_tag(*at)&.id==:TallGrass
      POOLS[@edition.call($PokemonGlobal)]&.[](method)
    end
  end
  private_constant :Candidate
end
