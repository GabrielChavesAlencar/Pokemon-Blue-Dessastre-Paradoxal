# Third Badge release: Motostoke send-off, northern Wild Area and Hammerlocke.
# A review gate must name the exact native event at each signed landing.
module BlueGalarNorthWildStory
  KEY=:@blue_galar_north_wild_v1
  BADGES=[:milo,:nessa,:kabu].freeze
  FIXED={motostoke:7002,hills:7055,hammerlocke:7005}.freeze
  ORDER=[
    [:sendoff,:motostoke,:completed_scene],
    [:wild_arrival,:wild_start,:native_arrival],
    [:hills_arrival,:hills,:native_arrival],
    [:badge_guard,:hills,:signed_action],
    [:bede,:hills,:completed_scene],
    [:hammerlocke_arrival,:hammerlocke,:native_arrival]
  ].map(&:freeze).freeze
  def self.bind(roles:,owner:,badge:,verify:)
    return nil unless [owner,badge,verify].all?{|f|f.is_a?(Proc)}&&
      roles.is_a?(Hash)&&roles.keys.sort==(FIXED.keys+[:wild_start]).sort&&
      FIXED.all?{|k,v|roles[k]==v}&&[7042,7047].include?(roles[:wild_start])
    Story.new(roles.dup.freeze,owner,badge,verify)
  end
  class Story
    def initialize(roles,owner,badge,verify)
      @roles,@owner,@badge,@verify=roles,owner,badge,verify
    end
    def next_event
      o=current
      r=o&&state(o)
      r&&ORDER[r[:next]]&.first
    end
    def allow?(token)
      o=current
      row=o&&state(o)
      return false unless row&&BADGES.all?{|k|@badge.call(k,o)==true}
      case token
      when :north_story_release then row[:next]>=2
      when :city_gate then row[:next]>=5
      when :vault_arrival_prerequisite then row[:next]==ORDER.size
      else false
      end
    end
    def observe(event,r)
      o=current
      checkpoint=o&&state(o);row=checkpoint&&ORDER[checkpoint[:next]]
      return false unless row&&r.is_a?(Hash)&&r.frozen?&&$game_map&&r.values_at(:map,:kind,:owner,:starter)==
        [@roles[row[1]],row[2],o[2],o[3]]&&$game_map.map_id==r[:map]&&event==row[0]&&
        BADGES.all?{|k|@badge.call(k,o)==true}&&specific?(event,r)&&@verify.call(event,r,o,@roles)==true&&
        current==o&&state(o)==checkpoint
      o[0].instance_variable_set(KEY,checkpoint.merge(next:checkpoint[:next]+1).freeze)
      true
    end
    private
    def specific?(event,r)
      case event
      when :sendoff
        r[:cast].is_a?(Array)&&r[:cast].uniq.size==4&&r[:cast].sort==[:hop,:kabu,:milo,:nessa]&&r[:completed]==true
      when :wild_arrival
        r[:from]==@roles[:motostoke]&&r[:story_path]==:motostoke_exit&&r[:native_transfer]==true
      when :hills_arrival
        r[:from].is_a?(Integer)&&[7051,7052,7053].include?(r[:from])&&r[:story_path]==:northern_hills&&r[:native_transfer]==true
      when :badge_guard
        r[:guard]==:hammerlocke_entrance&&r[:seen_badges]==BADGES&&r[:completed]==true
      when :bede
        r[:speaker]==:bede&&r[:completed]==true&&r[:player_battle_started]==false
      when :hammerlocke_arrival
        r[:from]==@roles[:hills]&&r[:story_path]==:north_city_gate&&r[:native_transfer]==true
      else false
      end
    end
    def current
      o=@owner.call
      return nil unless $PokemonGlobal&&$player&&o.is_a?(Array)&&o.size==4&&o[0].equal?($PokemonGlobal)&&
        o[1].equal?($player)&&o[2]==$player.id&&o[3].is_a?(Integer)
      o.dup.freeze
    end
    def state(o)
      seed={schema:1,owner:o[2],starter:o[3],next:0}.freeze
      return seed unless o[0].instance_variable_defined?(KEY)
      r=o[0].instance_variable_get(KEY)
      return nil unless r.is_a?(Hash)&&r.keys.sort==seed.keys.sort&&r.values_at(:schema,:owner,:starter)==seed.values_at(:schema,:owner,:starter)&&
        r[:next].is_a?(Integer)&&r[:next].between?(0,ORDER.size)
      r
    end
  end
  private_constant :Story
end
