# Stow-on-Side pre-gym sequence, with version-specific winner and card.
# No native NPC, party or item is spawned by loading this file.
module BlueGalarStowRivalStory
  KEY=:@blue_galar_stow_rival_v1
  BASE=[[:CRAMORANT,0,29,0],[:SILICOBRA,0,30,0],[:TOXEL,0,29,0]].map(&:freeze).freeze
  COUNTER={GROOKEY: :DRIZZILE,SCORBUNNY: :THWACKEY,SOBBLE: :RABOOT}.freeze
  CARD={sword: :BEA,shield: :ALLISTER}.freeze
  def self.party(player_starter)
    rival=COUNTER[player_starter]
    rival ? (BASE+[[rival,0,33,0].freeze]).freeze : nil
  end
  def self.bind(owner:,route6_done:,verify:)
    return nil unless [owner,route6_done,verify].all?{|x|x.is_a?(Proc)}
    Story.new(owner,route6_done,verify)
  end

  class Story
    def initialize(owner,route6,verify);@owner,@route6,@verify=owner,route6,verify;end
    def challenge_open?;o=current;o&&state(o)==0;end
    def gym_open?;o=current;o&&state(o)==2;end
    def win!(p);advance(:hop,0,p);end
    def opal_card!(p);advance(:opal_card,1,p);end
    private
    def advance(key,need,p)
      return false if @busy||!p.is_a?(Hash)
      o=current
      return false unless o&&state(o)==need&&p.values_at(:owner,:starter)==o[2,2]
      if key==:hop
        return false unless p.values_at(:kind,:result,:team)==[:native_trainer_win,1,BlueGalarStowRivalStory.party(o[4])]
      else
        return false unless p.values_at(:kind,:complete,:card)==[:native_dialogue,true,CARD[o[5]]]
      end
      @busy=true
      begin
        return false unless @verify.call(key,p,o)==true&&same?(o,current)&&state(o)==need
        o[0].instance_variable_set(KEY,{schema:1,owner:o[2],starter:o[3],species:o[4],edition:o[5],stage:need+1}.freeze)
        true
      ensure
        @busy=false
      end
    end
    def state(o)
      return 0 unless o[0].instance_variable_defined?(KEY)
      h=o[0].instance_variable_get(KEY)
      return nil unless h.is_a?(Hash)&&h.keys.sort==[:edition,:owner,:schema,:species,:stage,:starter]&&
        h.values_at(:schema,:owner,:starter,:species,:edition)==[1,*o[2,4]]&&[1,2].include?(h[:stage])
      h[:stage]
    end
    def current
      o=@owner.call
      return nil unless o.is_a?(Array)&&o.size==6&&o[0]&&o[1]&&o[0].equal?($PokemonGlobal)&&o[1].equal?($player)&&
        o[2].is_a?(Integer)&&o[2]==$player.id&&o[3].is_a?(Integer)&&o[3].between?(0,0xffff_ffff)&&
        COUNTER.key?(o[4])&&CARD.key?(o[5])&&@route6.call(o)==true
      o.dup.freeze
    end
    def same?(a,b);b&&a[0].equal?(b[0])&&a[1].equal?(b[1])&&a[2,4]==b[2,4];end
  end
  private_constant :Story
end
