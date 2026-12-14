# Named sub-ledger for Wyndon station, independent of the finale save cursor.
# No ordinary train ticket is checked, added or consumed by this story gate.
module BlueGalarRoseLine
  KEY=:@blue_galar_rose_line_v1
  ERIC=[
    [[:MEOWTH,:galarian,47],[:DURANT,:base,47]],
    [[:MAWILE,:base,47],[:EXCADRILL,:base,47]],
    [[:FERROSEED,:base,47],[:STEELIX,:base,47]]
  ].map{|team|team.map(&:freeze).freeze}.freeze
  def self.bind(owner:,roles:,chapter_ready:,verify:)
    keys=[:hunter_city,:station_concourse,:monorail_landing,:tower]
    keys<<:tower_elevator if roles.is_a?(Hash)&&roles.key?(:tower_elevator)
    return nil unless [owner,chapter_ready,verify].all?{|f|f.is_a?(Proc)}&&
      roles.is_a?(Hash)&&roles.keys.sort==keys.sort&&roles.values.uniq.size==keys.size&&
      roles.values.all?{|n|n.is_a?(Integer)&&n.between?(7000,7999)}&&
      roles[:tower]==7037&&!roles.values.include?(7033)
    Story.new(owner,roles.dup.freeze,chapter_ready,verify)
  end
  class Story
    def initialize(owner,roles,chapter,verify)
      @owner,@roles,@chapter,@verify=owner,roles,chapter,verify
    end

    def eric_won(beat,r)
      o=identity
      row=o&&read(o)
      return false unless row&&@chapter.call(:eric,o)==true&&beat.is_a?(Integer)&&
        beat.between?(1,3)&&beat==row[:hunt].size+1&&
        signed?(:eric,:hunter_city,r,o)&&r[:battle]==:macro_cosmos_eric&&
        r[:variant]==beat&&r[:native_trainer_battle]==true&&r[:result]==1&&
        r[:team]==ERIC.fetch(beat-1)&&r[:contact_id].is_a?(Integer)&&r[:contact_id]>0&&
        !row[:hunt].include?(r[:contact_id])
      save(o,row,hunt:(row[:hunt]+[r[:contact_id]]).freeze)
    end

    def piers_key(r)
      o=identity
      row=o&&read(o)
      return false unless row&&row[:hunt].size==3&&!row[:key]&&@chapter.call(:piers,o)==true&&
        signed?(:piers,:station_concourse,r,o)&&r[:scene]==:piers_concourse_key&&r[:completed]==true
      save(o,row,key:true)
    end

    def key_valid_for_chapter?(r)
      o=identity
      row=o&&read(o)
      !!(row&&row[:key]&&signed?(:key_receipt,:station_concourse,r,o))
    end

    def request_departure(r)
      @pending=nil
      o=identity
      row=o&&read(o)
      return false unless row&&row[:key]&&@chapter.call(:monorail,o)==true&&
        signed?(:depart,:monorail_landing,r,o)&&r[:line]==:wyndon_rose&&r[:mode]==:monorail&&
        r[:target]==@roles[:tower]&&r[:native_contact]==true
      @pending=[o,row,$game_map,r[:contact_id]].freeze
      true
    end

    def observe_arrival(r)
      token,@pending=@pending,nil
      return false unless token
      o,row,source,id=token
      return false unless identity==o&&read(o)==row&&r.is_a?(Hash)&&
        signed?(:arrive,:tower,r,o)&&r[:previous_map]==source.map_id&&
        r[:depart_event]==id&&r[:line]==:wyndon_rose&&r[:mode]==:monorail&&
        r[:native_arrival]==true
      row[:arrived]||save(o,row,arrived:true)
    end

    def tower_guard_won(r)
      o=identity
      row=o&&read(o)
      return false unless row&&row[:arrived]&&!row[:guard]&&
        signed?(:guard,:tower,r,o)&&r[:battle]==:rose_tower_lobby_guard&&
        r[:native_trainer_battle]==true&&r[:result]==1
      save(o,row,guard:true)
    end

    def progress?(milestone)
      o=identity
      row=o&&read(o)
      !!(row&&[:key,:arrived,:guard].include?(milestone)&&row[milestone])
    end

    def elevator_can_start?(r)
      o=identity
      row=o&&read(o)
      !!(row&&row[:guard]&&signed?(:elevator,@roles.key?(:tower_elevator) ? :tower_elevator : :tower,r,o))
    end

    private

    def identity
      o=@owner.call
      return nil unless o.is_a?(Array)&&o.size==4&&$PokemonGlobal&&$player&&
        o[0].equal?($PokemonGlobal)&&o[1].equal?($player)&&o[2]==$player.id&&o[3].is_a?(Integer)
      o.dup.freeze
    end

    def signed?(action,role,r,o)
      r.is_a?(Hash)&&$game_map&&r[:map]==@roles.fetch(role)&&$game_map.map_id==r[:map]&&
        r.values_at(:owner,:starter)==o[2,2]&&@verify.call(action,r,o,@roles)==true
    end

    def read(o)
      base={schema:1,owner:o[2],starter:o[3],hunt:[].freeze,key:false,arrived:false,guard:false}.freeze
      return base unless o[0].instance_variable_defined?(KEY)
      row=o[0].instance_variable_get(KEY)
      return nil unless row.is_a?(Hash)&&row.keys.sort==base.keys.sort&&
        row.values_at(:schema,:owner,:starter)==base.values_at(:schema,:owner,:starter)&&
        row[:hunt].is_a?(Array)&&row[:hunt].size<=3&&row[:hunt].uniq==row[:hunt]&&
        row[:hunt].all?{|id|id.is_a?(Integer)&&id>0}&&
        [:key,:arrived,:guard].all?{|k|[true,false].include?(row[k])}&&
        (!row[:key]||row[:hunt].size==3)&&(!row[:arrived]||row[:key])&&(!row[:guard]||row[:arrived])
      row
    end

    def save(o,row,**delta)
      return false unless identity==o&&read(o)==row
      o[0].instance_variable_set(KEY,row.merge(delta).freeze)
      true
    end
  end
  private_constant :Story
end
