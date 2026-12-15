# One repeatable solo BBQ: travel 500 units (one unit per certified native step).
# No simulated delta, map transfer, blocked tile or idle duplicate earns BP.
module PaldeaBlueberryWalkBBQ
  T=PaldeaBlueberryEliteTrials
  A=T::A
  C=T::C
  ID="paldea.story.indigo_disk.walk_bbq.v1".freeze
  MAPS=(8082..8085).freeze
  TARGET=500
  REWARD=20

  def self.start(ctx,confirm:)
    return :wrong_owner unless T.at?(8086,[:bbq,:walk],ctx)
    g,bag=ctx.values_at(:global,:bag)
    return :locked unless T::L.member?(g,bag)
    before=A.current_state(g)
    return :active if before.key?(ID)
    return :declined unless confirm.call==true
    return :stale unless T.at?(8086,[:bbq,:walk],ctx) && A.current_state(g)==before
    g.instance_variable_set(A::STORE,before.merge(ID=>0).freeze)
    :started
  end

  def self.witness(g,bag,old_tile,new_tile,cells:,normal_step:)
    return :ignored unless normal_step && T::L.member?(g,bag) &&
      [old_tile,new_tile].all? { |a| a.is_a?(Array) && a.size==3 && a.all? { |n| n.is_a?(Integer) } }
    from,ox,oy=old_tile
    to,nx,ny=new_tile
    return :ignored unless from==to && MAPS.include?(to) && (ox-nx).abs+(oy-ny).abs==1 &&
      cells[to] && cells[to].include?([ox,oy]) && cells[to].include?([nx,ny])
    before=A.current_state(g)
    n=before[ID]
    return :ignored unless n.is_a?(Integer) && n.between?(0,TARGET-1)
    return :ignored if @last && @last[0].equal?(g) && @last[1]==new_tile
    @last=[g,new_tile.dup.freeze]
    if n+1==TARGET
      @last=nil
      purse=C.state(g)
      g.instance_variable_set(A::STORE,before.reject { |k,_| k==ID }.merge(
        C::STATE=>purse.merge(bp:purse[:bp]+REWARD).freeze
      ).freeze)
      return :paid
    end
    g.instance_variable_set(A::STORE,before.merge(ID=>n+1).freeze)
    :counted
  end

  # Mount via the true native tile-step event only. Transfers/no-step movement
  # must reset the origin; the fixture does not install the callback globally.
  def self.reset; @origin=nil; end
  def self.on_native_step
    loc=[$game_map.map_id,$game_player.x,$game_player.y]
    last=@origin
    @origin=loc.freeze
    return :ignored unless defined?(BLUE_PALDEA_BB_WALK_CELLS) && last &&
      !$game_temp.in_battle && !$game_temp.player_transferring && !$game_map.interpreter.running?
    witness($PokemonGlobal,$bag,last,loc,cells:BLUE_PALDEA_BB_WALK_CELLS,normal_step:true)
  end
end
