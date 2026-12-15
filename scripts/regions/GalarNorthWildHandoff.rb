# Optional source-only bridge for the existing Motostoke 7336 Action.
# A future isolated host passes its actual registered south_land acceptance cue.
# Merely loading this file neither mounts a hook nor opens a route.
module BlueGalarNorthWildHandoff
  SOURCE_MAP=7002
  WILD_MAP=7042
  SOURCE_EVENT=7336
  SOURCE_STAND=[55,60].freeze
  SOURCE_CAP=[55,61].freeze
  SOURCE_FACE=2

  def self.build(story:, owner:, transaction:, chapter:, signed_row:)
    return nil unless [owner,transaction,chapter].all?{|v|v.is_a?(Proc)}&&
      story.respond_to?(:next_event)&&story.respond_to?(:observe)&&
      signed_row.is_a?(Hash)&&signed_row.keys.sort==[:action,:destination,:face,:id,:map,:revision,:reverse,:sha256,:stand].sort&&
      signed_row.values_at(:map,:id,:stand,:action,:face,:reverse)==
        [SOURCE_MAP,SOURCE_EVENT,SOURCE_STAND,SOURCE_CAP,SOURCE_FACE,:east_to_motostoke]
    rev,digest,dest=signed_row.values_at(:revision,:sha256,:destination)
    return nil unless [rev,digest].all?{|p|p.is_a?(String)&&p.match?(/\A[a-f0-9]{64}\z/)}&&
      dest.is_a?(Array)&&dest.size==4&&dest[0]==WILD_MAP&&
      dest[1,2].all?{|n|n.is_a?(Integer)&&n>=0}&&[2,4,6,8].include?(dest[3])
    row=signed_row.transform_values{|v|v.is_a?(Array)||v.is_a?(String) ? v.dup.freeze : v}.freeze
    Bridge.new(story,owner,transaction,chapter,row)
  end

  class Bridge
    def initialize(story,owner,transaction,chapter,row)
      @story,@owner,@transaction,@chapter,@row=story,owner,transaction,chapter,row
    end
    def accepted_south_landing?(cue)
      # Existing pre-badge and reverse traversal must not consume story state.
      return false unless @story.next_event==:wild_arrival&&cue.is_a?(Hash)&&cue.frozen?
      o=@owner.call
      return false unless o.is_a?(Array)&&o.size==4&&o[0].equal?($PokemonGlobal)&&
        o[1].equal?($player)&&$player&&o[2]==$player.id&&o[3].is_a?(Integer)&&
        @chapter.call(o)==true
      t=cue[:ticket];source=cue[:source];arrival=cue[:native_map]
      return false unless cue[:scope]==:south_land&&cue[:cohort]==@row[:revision]&&
        t.is_a?(Hash)&&t.frozen?&&t[:key]==:motostoke_to_east&&
        cue[:owner].equal?(t[:identity])&&t[:identity].is_a?(Array)&&t[:identity].frozen?&&
        t[:identity]==o&&t[:identity][0].equal?(o[0])&&t[:identity][1].equal?(o[1])&&t[:depth]==3&&t[:source].equal?(source)&&source&&source.map_id==SOURCE_MAP&&
        t[:target]==@row[:destination]&&cue[:at]==@row[:destination]&&
        cue[:role]==WILD_MAP&&arrival&&arrival.equal?($game_map)&&arrival.map_id==WILD_MAP&&
        $game_player&&[$game_player.x,$game_player.y,$game_player.direction]==@row[:destination][1,3]&&
        @transaction.call(cue,t,o,@row)==true
      # Preserve the sealed cue for the story's reviewed verifier. Do not
      # fabricate a native arrival, play the send-off, or write another ledger.
      receipt={map:WILD_MAP,kind: :native_arrival,owner:o[2],starter:o[3],from:SOURCE_MAP,
        story_path: :motostoke_exit,native_transfer:true,native_cue:cue}.freeze
      @story.observe(:wild_arrival,receipt)==true
    end
  end
  private_constant :Bridge
end
