# Test-drive the actual stock battle menus. Accept a genuine win or loss;
# never replace a battle decision, NPC stats, save data or a menu return.
module BlueGalarG02NativeContinuation
  def self.install
    raise "G02 continuation only in hosted disposable native profile" unless
      ENV["GITHUB_ACTIONS"]=="true" && ENV["BLUE_GALAR_L_MODE"]=="weald_continue" &&
      $player && $player.save_slot=="File A" && BlueGalarG01W.writes.empty?
    a=proc do |map,i,owner|
      key={7292=>:hop_outdoors,7293=>:star,7294=>:band}[i.get_self.id]
      row=BlueGalarG02NativeStory.binding[key]
      role=map.map_id==7012 ? :r02 : :magnolia
      row && row[:map]==map.map_id && owner[0].equal?($player) && owner[1].equal?($PokemonGlobal) &&
        [$game_player.x,$game_player.y,$game_player.direction]==[*row[:approach],row[:direction]] &&
        BlueGalarG02NativeSonia.attest(map,role,row[:sha256])
    end
    digest=ENV.fetch("BLUE_GALAR_G02_STORY_REVISION")
    BlueGalarRoute2HopCheckpoint.configure!(revision:digest,authenticate:a)
    BlueGalarRoute2AfterBattle.configure!(revision:digest,authenticate:a,
      chapter_stage:proc{BlueGalarG02NativeStory.stage})
    unless Battle.ancestors.include?(BlueGalarG01R::EngineBattleTap)
      Battle.prepend(BlueGalarG01R::EngineBattleTap)
    end
    unless Battle::Scene.ancestors.include?(BlueGalarG01R::RealBattleMenus)
      Battle::Scene.prepend(BlueGalarG01R::RealBattleMenus)
    end
    unless Input.singleton_class.ancestors.include?(BlueGalarG01R::RealBattleInput)
      Input.singleton_class.prepend(BlueGalarG01R::RealBattleInput)
    end
  end
  def self.hop(owner,i)
    a=BlueGalarRoute2HopCheckpoint.active
    return nil unless a
    p=BlueGalarG01R
    raise "Unsafe simultaneous native pilot" if p.battle_mode || BlueGalarG01V.kind
    p.battle_mode=true
    p.battle_deadline=System.uptime+150
    p.engine_starts=0
    p.engine_end=nil
    p.battle_ops=0
    p.engine_roster=nil
    p.engine_faints=nil
    p.fight_moves=[]
    p.battle_messages=[]
    p.target_window=nil
    p.battle_scene=nil
    p.next_heartbeat=System.uptime+12
    before=$player.money
    result=a.outcome(owner,i)
    if result
      want=result[:team]
      observed=p.engine_roster&.map{|x|x.first(2)}
      raise "Route 2 native battle or result wasn't observed" unless p.engine_starts==1 &&
        p.battle_ops>0 && !p.fight_moves.empty? && observed==want &&
        p.engine_end==result[:outcome] && [1,2].include?(p.engine_end) &&
        result[:native_money_change]==$player.money-before &&
        (p.engine_end==1 ? result[:native_money_change]==640 : result[:native_money_change]<=0)
      @first_battle={result:p.engine_end,party:observed,reward:result[:native_money_change]}.freeze
    end
    result
  ensure
    if p
      p.battle_mode=false
      p.target_window=nil
      p.battle_scene=nil
    end
  end
  def self.witness
    @first_battle
  end
end

module BlueGalarG01LWindows
  def self.g02_story_hop_and_band
    ch=BlueGalarG02NativeStory
    box=$bag
    owner=$player
    wanted=[:BLUE_GALAR_ENDORSEMENT,:BLUE_GALAR_WISHINGSTAR,:BLUE_GALAR_DYNAMAXBAND]
    stock=proc{wanted.map{|key|box.quantity(key)}}
    x=BlueGalarG02NativeContinuation
    need(ch.stage==:magnolia_healed && stock.call==[0,0,0] && x.witness.nil?,
         "new story key appeared before the real Hop battle")
    BlueGalarG01W.deadline=System.uptime+260
    g02_story_face(:hop_outdoors,Input::BACK)
    need(ch.stage==:magnolia_healed && stock.call==[0,0,0] && x.witness.nil?,
         "declining Hop launched a battle or granted a key")
    g02_story_face(:hop_outdoors,Input::USE)
    native=x.witness
    need(ch.stage==:endorsed && stock.call==[1,0,0] && native &&
         [1,2].include?(native[:result]),"same-save Hop or Endorsement not observed")
    balance=$player.money
    g02_story_face(:hop_outdoors)
    need(x.witness.equal?(native) && stock.call==[1,0,0] && $player.money==balance,
         "repeat Hop action duplicated battle or prize")
    g02_story_face(:star)
    need(ch.stage==:star_granted && stock.call==[1,1,0],"native Star not received in order")
    g02_story_face(:star)
    need(stock.call==[1,1,0],"duplicated native Wishing Star")
    g02_walk(42,12)
    g02_native_action(7253,[7012,42,12],8,[7025,11,16])
    g02_story_face(:band,Input::BACK)
    need(ch.stage==:star_granted && stock.call==[1,1,0],"cancelled Band conversion mutated inventory")
    g02_story_face(:band,Input::USE)
    need(ch.stage==:band_ready && stock.call==[1,0,1] &&
         owner.equal?($player) && box.equal?($bag) && BlueGalarG01W.writes.empty?,
         "actual Band conversion consumed the wrong item or changed save ownership")
    g02_story_face(:band)
    need(stock.call==[1,0,1],"duplicate native Band conversion")
    @g02_hop_band_native=true
    BlueGalarG01R.checkpoint("g02-native-Hop-#{native[:result]}-Endorsement-Star-exchange-Band")
    g02_walk(11,16)
  end
end
