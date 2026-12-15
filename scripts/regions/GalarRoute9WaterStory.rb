# Galar Route 9 Water Mode and Marnie's side entrance.
# This capability is separate from the land bike, Fly, legacy Surf and global switches.
module BlueGalarRoute9WaterStory
  KEY=:@blue_galar_route9_water_v1
  ROUTE=7019
  TOWN=7009
  YELL=[:BLUE_GALAR_ROUTE9_YELL,"Recruta",0].freeze
  MARNIE=[:BLUE_GALAR_ROUTE9_MARNIE,"Marnie",0].freeze
  YELL_TEAM=[[:LINOONE,39,1],[:PANGORO,40,0]].map(&:freeze).freeze
  MARNIE_TEAM=[[:LIEPARD,42,0],[:TOXICROAK,43,0],[:SCRAFTY,43,0],[:MORPEKO,44,0]].map(&:freeze).freeze

  def self.bind(owner:,land_bike:,circhester_done:,attest:,water_cell:)
    return nil unless [owner,land_bike,circhester_done,attest,water_cell].all?{|v|v.is_a?(Proc)}
    Story.new(owner,land_bike,circhester_done,attest,water_cell)
  end

  class Story
    def initialize(owner,land,prior,attest,cell)
      @owner,@land_bike,@prior,@attest,@water_cell=owner,land,prior,attest,cell
    end

    # Read-only preflight: a physical Action may not start a stock battle or
    # Doctor dialogue before its exact Route 9 milestone is eligible.
    def ready_for?(kind)
      id=identity
      row=id&&state(id)
      return false unless row&&$game_map&&$game_map.map_id==ROUTE
      case kind
      when :yell_win; !row[:yell]
      when :doctor; row[:yell]&&!row[:water]
      when :marnie_win; row[:water]&&!row[:marnie]
      else; false
      end
    end

    def action(kind,witness)
      id=identity
      row=id && state(id)
      return false unless row && witness.is_a?(Hash) && witness.values_at(:owner,:starter)==id[2,2] &&
        $game_map && $game_map.map_id==ROUTE && @attest.call(kind,witness,id)==true &&
        id==identity && state(id)==row
      case kind
      when :yell_win
        return false if row[:yell] || witness[:result]!=1 || witness[:trainer]!=YELL ||
          witness[:roster]!=YELL_TEAM || witness[:native_trainer_battle]!=true
        update(id,row,yell:true)
      when :doctor
        return false unless row[:yell] && !row[:water] && witness[:checked_existing_land_bike]==true
        update(id,row,water:true)
      when :marnie_win
        return false unless row[:water] && !row[:marnie] && witness[:result]==1 &&
          witness[:trainer]==MARNIE && witness[:native_trainer_battle]==true &&
          witness[:roster].is_a?(Array) && witness[:roster].sort==MARNIE_TEAM.sort
        update(id,row,marnie:true)
      else
        false
      end
    end

    def shore_step?(from,to,receipt)
      id=identity
      row=id && state(id)
      return false unless row && row[:water] && $game_map && $game_map.map_id==ROUTE &&
        $game_player && [$game_player.x,$game_player.y]==from &&
        receipt.is_a?(Hash) && receipt.values_at(:owner,:starter)==id[2,2] &&
        [from,to].all?{|p|p.is_a?(Array)&&p.length==2&&p.all?{|n|n.is_a?(Integer)&&n>=0}} &&
        (from[0]-to[0]).abs+(from[1]-to[1]).abs==1 &&
        @attest.call(:shore_step,receipt,id)==true
      @water_cell.call(:route9_exact_shore,from,to,receipt)==true
    end

    def side_entrance?(receipt)
      id=identity
      row=id && state(id)
      row && row[:marnie] && receipt.is_a?(Hash) && receipt[:destination]==TOWN &&
        receipt.values_at(:owner,:starter)==id[2,2] && $game_map && $game_map.map_id==ROUTE &&
        @attest.call(:spikemuth_side_entrance,receipt,id)==true
    end

    private
    def identity
      id=@owner.call
      return nil unless id.is_a?(Array)&&id.length==4&&id[0]&&id[1] &&
        id[0].equal?($PokemonGlobal)&&id[1].equal?($player)&&$player.id==id[2]&&id[3].is_a?(Integer) &&
        @land_bike.call(id[0])==true&&@prior.call(id[0])==true
      id
    end
    def state(id)
      seed={schema:1,owner:id[2],starter:id[3],yell:false,water:false,marnie:false}.freeze
      return seed unless id[0].instance_variable_defined?(KEY)
      row=id[0].instance_variable_get(KEY)
      return nil unless row.is_a?(Hash)&&row.keys.sort==seed.keys.sort &&
        row.values_at(:schema,:owner,:starter)==seed.values_at(:schema,:owner,:starter) &&
        [:yell,:water,:marnie].all?{|k|row[k]==true||row[k]==false} &&
        (!row[:water]||row[:yell]) && (!row[:marnie]||row[:water])
      row
    end
    def update(id,row,**patch)
      return false unless identity==id&&state(id)==row
      id[0].instance_variable_set(KEY,row.merge(patch).freeze)
      true
    end
  end
  private_constant :Story
end
