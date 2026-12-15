# Original Sword/Shield Route 8 hidden pools. Conditional weights, not step odds.
# https://serebii.net/pokearth/galar/route8.shtml
# https://bulbapedia.bulbagarden.net/wiki/Galar_Route_8#Pok%C3%A9mon
# Zone keys are not native MapIDs: pkNX SWSHInfo.cs zones 86 and 88.
require "digest"
module BlueGalarRoute8HiddenSource
  MAP=7018
  PINS={}.freeze
  ZONES={scrub:74,frost:36}.freeze
  SCRUB=[
    [:SANDACONDA,:base,30,38,40],[:RHYHORN,:base,20,38,40],[:DUSCLOPS,:base,15,38,40],
    [:HAUNTER,:base,10,38,40],[:BRONZONG,:base,10,38,40],[:HIPPOWDON,:base,8,38,40],
    [:DRAPION,:base,5,38,40],[:FALINKS,:base,2,38,40]
  ].map(&:freeze).freeze
  FROST_COMMON=[[:SNOM,:base,40,38,41],[:SNEASEL,:base,25,38,41],[:SNOVER,:base,20,38,41]].map(&:freeze).freeze
  POOLS={
    sword:{scrub:SCRUB,frost:(FROST_COMMON+[[:DELIBIRD,:base,10,38,41].freeze,[:DARUMAKA,:galarian,5,38,41].freeze]).freeze}.freeze,
    shield:{scrub:SCRUB,frost:(FROST_COMMON+[[:DELIBIRD,:base,15,38,41].freeze]).freeze}.freeze
  }.freeze

  # Unlike a stock map-wide PBS Land table, this chooser requires an exact
  # source zone, current physical tile, eligible Galar session and edition.
  # No RNG, timer, step chance, EncounterType install, or gameplay hooking.
  def self.prepare(revision:,map_pin:,role_pin:,habitats:,verify:,eligible:,edition:,registered:)
    return nil unless PINS.key?(revision)&&[map_pin,role_pin].all?{|d|d.is_a?(String)&&d.match?(/\A[0-9a-f]{64}\z/)}&&
      habitats.is_a?(Hash)&&habitats.keys.sort==ZONES.keys.sort&&
      [verify,eligible,edition,registered].all?{|f|f.is_a?(Proc)}
    lookup={}
    ZONES.each do |zone,num|
      cells=habitats[zone]
      return nil unless cells.is_a?(Array)&&cells.size==num&&cells.all?{|p|p.is_a?(Array)&&p.size==2&&
        p.all?{|i|i.is_a?(Integer)}&&p[0].between?(0,47)&&p[1].between?(0,72)&&
        (zone==:frost ? p[1]<=10 : p[1]>=30)}
      cells.each do |p|
        return nil if lookup.key?(p)
        lookup[p.dup.freeze]=zone
      end
    end
    lines=ZONES.keys.flat_map{|zone|[zone.to_s,*habitats.fetch(zone).sort.map{|p|p.join(",")}]}
    seal=Digest::SHA256.hexdigest((["galar:route8:hidden-zones:v1",map_pin,role_pin,"48,73"]+lines).join("\n"))
    return nil unless PINS[revision]==seal
    resolved={}
    POOLS.each do |ed,zones|
      resolved[ed]={}
      zones.each do |zone,rows|
        return nil unless rows.sum{|r|r[2]}==100
        mapped=[]
        rows.each do |sp,f,w,lo,hi|
          form=registered.call(sp,f)
          return nil unless form.is_a?(Integer)&&(f==:base ? form==0 : form>0)
          mapped<<[sp,form,w,lo,hi].freeze
        end
        resolved[ed][zone]=mapped.freeze
      end
      resolved[ed].freeze
    end
    Candidate.new(map_pin.dup.freeze,role_pin.dup.freeze,lookup.freeze,resolved.freeze,verify,eligible,edition)
  end

  class Candidate
    def initialize(map_pin,role_pin,tiles,pools,verify,eligible,edition)
      @map_pin,@role_pin,@tiles,@pools,@verify,@eligible,@edition=map_pin,role_pin,tiles,pools,verify,eligible,edition
    end
    def table(method,at)
      return nil unless method==:hidden_land
      m=$game_map;agent=$game_player;save=$PokemonGlobal;player=$player
      zone=@tiles[at]
      return nil unless zone&&m&&m.map_id==MAP&&agent&&save&&player&&
        [agent.x,agent.y]==at&&@eligible.call(save,player)==true&&@verify.call(m,MAP,@map_pin,@role_pin)==true&&
        m.terrain_tag(*at)&.id==:TallGrass
      ed=@edition.call(save)
      return nil unless $game_map.equal?(m)&&$game_player.equal?(agent)&&$PokemonGlobal.equal?(save)&&$player.equal?(player)&&
        [agent.x,agent.y]==at&&m.map_id==MAP&&m.terrain_tag(*at)&.id==:TallGrass
      @pools[ed]&.[](zone)
    end
  end
  private_constant :Candidate
end
