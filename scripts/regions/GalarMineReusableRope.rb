# Reusable Galar Rope, scoped to the actual first Mine and its approved Route 3 mouth.
# This never calls or changes the Kanto/general Escape Rope or global escapePoint.
module BlueGalarMineReusableRope
  ITEM=:BLUE_GALAR_ESCAPE_ROPE
  MINE=7026
  ROUTE=7013
  RETURN=[ROUTE,19,1,2].freeze
  def self.install!(pins:,map_check:,scope:,owner:,guard:)
    return false if @binding||!pins.is_a?(Hash)||pins.keys.sort!=[:mine,:route3]||
      !pins.values.all?{|p|p.is_a?(String)&&p.match?(/\A[0-9a-f]{64}\z/)}||
      ![scope,map_check,owner,guard].all?{|f| f.is_a?(Proc)}||guard.call!=true||
      !defined?(ItemHandlers)||!defined?(EventHandlers)
    item=GameData::Item.try_get(ITEM)
    return false unless item&&item.pocket==8&&item.field_use==2&&item.has_flag?("KeyItem")&&!item.consumed_after_use?
    @binding={map_check:map_check,scope:scope,owner:owner,guard:guard,
      pins:pins.transform_values{|v|v.dup.freeze}.freeze}.freeze
    ItemHandlers::UseFromBag.add(ITEM,proc {|_| use_ready? ? 2 : (pbMessage("Não dá para usar a corda aqui.");0)})
    ItemHandlers::ConfirmUseInField.add(ITEM,proc {|_| use_ready?})
    ItemHandlers::UseInField.add(ITEM,proc {|_| use})
    EventHandlers.add(:on_leave_map,:blue_galar_first_mine_rope_witness,proc {|mid,map| observe(mid,map)})
    true
  end
  def self.allowed_request?(req,who)
    use_ready? && @use&&@use[:token].equal?(req)&&@use[:owner]==who&&@use[:map].equal?($game_map)&&
      !@use[:inflight]&&@binding[:owner].call==who
  end
  def self.execute!(evidence,target,who,pins)
    return false unless evidence.is_a?(Hash)&&target==RETURN&&pins.is_a?(Hash)&&pins.slice(:mine,:route3)==@binding[:pins]&&
      allowed_request?(evidence[:native_request],who)==true
    f=@use
    f[:inflight]=true
    pbUseItemMessage(ITEM)
    pbFadeOutIn do
      next unless use_ready? && @binding[:owner].call==who&&f[:map].equal?($game_map)&&
        f[:scene].equal?($scene)&&f[:factory].equal?($map_factory)
      $game_temp.player_new_map_id,$game_temp.player_new_x,$game_temp.player_new_y,$game_temp.player_new_direction=RETURN
      pbCancelVehicles
      $scene.transfer_player
      if f[:arriving].equal?($game_map)&&!f[:invalid]&&[$game_map.map_id,$game_player.x,$game_player.y,$game_player.direction]==RETURN&&
         @binding[:guard].call==true&&@binding[:owner].call==who&&
         @binding[:map_check].call($game_map,ROUTE,@binding[:pins][:route3])==true
        $game_map.autoplay
        $game_map.refresh
        f[:accepted]=true
      end
    end
    f[:accepted]==true
  ensure
    f[:inflight]=false if f
  end
  def self.observe(mid,map)
    f=@use
    return unless f&&f[:inflight]
    if mid!=ROUTE||!map||map.map_id!=0||f[:arriving]||!f[:map].equal?($game_map)||
       !f[:scene].equal?($scene)||!f[:factory].equal?($map_factory)
      f[:invalid]=true
    else
      f[:arriving]=map
    end
  end
  def self.use
    return false unless !@use&&use_ready? && pbConfirmMessage("Voltar para a entrada da Mina na Rota 3?")&&use_ready?
    who=@binding[:owner].call
    return false unless who&&$scene&&$map_factory
    f={token:Object.new.freeze,owner:who,map:$game_map,scene:$scene,factory:$map_factory,inflight:false,
      invalid:false,arriving:nil,accepted:false}
    @use=f
    @binding[:scope].call.rope?(f[:token])==true&&f[:accepted]==true
  ensure
    @use=nil if f&&@use.equal?(f)
  end
  def self.use_ready?
    c=@binding
    c&&c[:guard].call==true&&$game_map&&$game_map.map_id==MINE&&
      c[:map_check].call($game_map,MINE,c[:pins][:mine])==true&&$game_temp&&!$game_temp.in_battle&&
      !$game_temp.player_transferring&&$game_player&&$game_player.can_map_transfer_with_follower? && 
      $bag&&$bag.has?(ITEM)&&c[:scope].call&.rope_available? == true
  end
  private_class_method :use,:use_ready?,:observe
end
