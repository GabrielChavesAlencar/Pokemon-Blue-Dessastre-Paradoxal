# Route 3 reference encounter weights are conditional species shares, not
# encounter frequency. Marriland's walkthrough distinguishes east and west.
# https://marriland.com/sword-shield/walkthrough/grass-badge/route-3/
module BlueGalarRoute3WildSource
  MAP=7013
  HIDDEN=[[:ROOKIDEE,:base,35,8,13],[:MACHOP,:base,20,8,13],[:PANCHAM,:base,20,8,13],
          [:MUDBRAY,:base,15,8,13],[:KLINK,:base,9,8,13],[:SIZZLIPEDE,:base,1,8,13]].map(&:freeze).freeze
  EAST=[[:ZIGZAGOON,:galarian,38,10,14],[:GOSSIFLEUR,:base,30,10,14],[:edition_fire,:base,15,10,14],
        [:STUNKY,:base,10,10,14],[:TRUBBISH,:base,5,10,14],[:TYROGUE,:base,2,10,14]].map(&:freeze).freeze
  WEST=[[:ROLYCOLY,:base,99,10,13],[:TRUBBISH,:base,1,10,13]].map(&:freeze).freeze
  TREE_REFERENCE=[[:SKWOVET,:base,80,8,13],[:CHERUBI,:base,20,8,13]].map(&:freeze).freeze
  CHOICE={sword: :VULPIX,shield: :GROWLITHE}.freeze

  def self.bind(cells:,map_pin:,verify_map:,edition:,ready:)
    return nil unless map_pin.is_a?(String)&&map_pin.match?(/\A[a-f0-9]{64}\z/)&&
      [verify_map,edition,ready].all?{|v|v.is_a?(Proc)}&&cells.is_a?(Hash)&&
      cells.keys.sort==[:mine,:motostoke]&&cells.values.all?{|r|r.is_a?(Array)}&&
      cells.values.flatten(1).all?{|xy|xy.is_a?(Array)&&xy.size==2&&xy.all?{|n|n.is_a?(Integer)&&n>=0}&&
        xy[0]<58&&xy[1]<36}&&cells.values.flatten(1).uniq.size==117&&
      cells.values_at(:mine,:motostoke).map(&:size)==[42,75]
    box=cells.transform_values{|r|r.map{|xy|xy.dup.freeze}.freeze}.freeze
    Bound.new(box,map_pin.dup.freeze,verify_map,edition,ready)
  end

  class Bound
    def initialize(cells,pin,verify,edition,ready)
      @cells,@pin,@verify,@edition,@ready=cells,pin,verify,edition,ready
    end
    def table(method,at)
      m=$game_map
      return nil unless m&&m.map_id==MAP&&$PokemonGlobal&&$player&&
        @verify.call(m,@pin)==true&&@ready.call($PokemonGlobal,$player)==true&&
        (@cells[:mine].include?(at) || @cells[:motostoke].include?(at))&&
        m.terrain_tag(*at)&.id==:TallGrass
      mode=@edition.call($PokemonGlobal)
      return nil unless CHOICE.key?(mode)
      case method
      when :hidden_land then HIDDEN
      when :visible_field
        if @cells[:mine].include?(at)
          WEST
        else
          EAST.map{|s,f,w,lo,hi|[s==:edition_fire ? CHOICE.fetch(mode) : s,f,w,lo,hi].freeze}.freeze
        end
      else nil # Berry tree is not a grass encounter and needs a signed actor.
      end
    end
  end
  private_constant :Bound
end
