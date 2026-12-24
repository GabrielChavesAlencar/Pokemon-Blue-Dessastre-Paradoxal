# Campaign blackout rule. Clone QA only; native wins and non-story modes are untouched.
module PaldeaBlackoutTravelQA
  MULTIPLIERS=[8,16,24,36,48,64,80,100,120].freeze
  MARK=:@paldea_qa_blackout_owner
  CENTER=[:pokecenterMapId,:pokecenterX,:pokecenterY,:pokecenterDirection].freeze
  def self.owned_profile?
    BlueKalosAndroidBoot.owned? && defined?(Paldea02::PREFIX) &&
      Paldea02::PREFIX=="Paldea02-20261219-8f61-"
  end

  def self.owned?
    owned_profile? && $PokemonGlobal && $player && $game_temp && $game_map && $scene.is_a?(Scene_Map)
  end

  def self.good?(point)
    return false unless point.is_a?(Array) && point.length==4 && point.all?{|v|v.is_a?(Integer)}
    id,x,y,dir=point
    return false unless id>0 && [2,4,6,8].include?(dir)
    dims=if defined?(BluePocoPaldeaNative) && BluePocoPaldeaNative.active?(id)
      BluePocoPaldeaNative.dimensions(id)
    else
      MapFactoryHelper.getMapDims(id)
    end
    dims.is_a?(Array) && dims.length>=2 && dims[0].is_a?(Integer) && dims[1].is_a?(Integer) &&
      x.between?(0,dims[0]-1) && y.between?(0,dims[1]-1)
  rescue StandardError
    false
  end

  def self.native_center(global)
    CENTER.map{|method|global.public_send(method)}
  end

  def self.write_center(global,data)
    CENTER.zip(data).each{|method,value|global.public_send("#{method}=",value)}
  end

  def self.origin(global)
    registry=global.instance_variable_get(:@blue_regions)
    p=registry.is_a?(Hash) ? (registry["mapid_physical_prologue"] || registry[:mapid_physical_prologue]) : nil
    r=p.is_a?(Hash) ? (p["region"] || p[:region]) : nil
    r.to_s.upcase
  end

  def self.target(global,player)
    center=native_center(global)
    return [center,:center] if good?(center)
    if defined?(BluePocoPaldeaNative::INITIAL) &&
        (origin(global)=="PALDEA" || (origin(global).empty? && $game_map && BluePocoPaldeaNative.active?($game_map.map_id)))
      mom=BluePocoPaldeaNative::INITIAL
      return [mom,:mother] if good?(mom) && BluePocoPaldeaNative.boot_point?(mom)
    end
    home=GameData::PlayerMetadata.get(player.character_ID)&.home || GameData::Metadata.get.home
    return [home,:mother] if good?(home)
    nil
  end

  # Metadata of interior centers records the public safe return point; actually
  # using any center's nurse still calls the engine's pbSetPokemonCenter.
  def self.visit
    return unless owned? && !@transferring
    m=$game_map.metadata
    data=m&.teleport_destination
    return unless m && !m.outdoor_map && data.is_a?(Array) && data.length>=3
    center=[data[0],data[1],data[2],2]
    return unless good?(center)
    write_center($PokemonGlobal,center)
    Paldea02.note("BLACKOUT_QA_CENTER_VISITED #{center.join(',')}")
  end

  def self.prepare(battle)
    return unless owned? && !@pending
    t=target($PokemonGlobal,$player)
    return unless t
    levels=$player.party.select{|m|m && !m.egg?}.map(&:level)
    return if levels.empty?
    badges=$player.badge_count
    return unless badges.is_a?(Integer) && badges>=0
    ctx={:global=>$PokemonGlobal,:player=>$player,:temp=>$game_temp,
         :target=>t[0].dup.freeze,:kind=>t[1],:level=>levels.max,:badges=>badges}
    @active=ctx
    battle.instance_variable_set(MARK,ctx)
  end

  def self.matches?(battle)
    ctx=battle.instance_variable_get(MARK)
    !!(ctx && ctx.equal?(@active) && valid_context?(ctx))
  end

  def self.valid_context?(ctx)
    owned_profile? && ctx[:global].equal?($PokemonGlobal) && ctx[:player].equal?($player) && ctx[:temp].equal?($game_temp)
  end

  def self.take
    ctx=@active
    @active=nil
    ctx if ctx && valid_context?(ctx)
  end

  def self.queue(ctx)
    @pending=ctx unless @pending
  end

  # For the Protocol's battle-local party only. Normal after_battle walks
  # $player.party, which did not participate in this fight.
  def self.finish_detached(battle, outcome)
    return false unless battle && matches?(battle)
    ctx=take
    return false unless ctx
    queue(ctx) if [2,5].include?(outcome)
    true
  end

  def self.fee(level,badge_count,money)
    [money,level*MULTIPLIERS[[badge_count,MULTIPLIERS.length-1].min]].min
  end

  def self.tick
    return unless @pending
    return if !$scene.is_a?(Scene_Map) || $game_temp.in_battle || $game_temp.player_transferring ||
      $game_temp.message_window_showing || $game_system.map_interpreter.running? || $game_player.moving?
    ctx=@pending
    @pending=nil
    return unless valid_context?(ctx)
    global=ctx[:global]
    player=ctx[:player]
    point=ctx[:target]
    raise "Invalid blackout destination" unless good?(point)
    old=native_center(global)
    before=player.money
    paid=fee(ctx[:level],ctx[:badges],before)
    begin
      @transferring=true
      player.money=before-paid
      charged=before-player.money
      write_center(global,point)
      where=ctx[:kind]==:center ? "ao \u00faltimo Centro Pok\u00e9mon" : "\u00e0 casa da sua m\u00e3e"
      shown=charged.to_s_formatted
      pbMessage("Voc\u00ea perdeu #{shown} Pok\u00e9moedas na derrota. Voltando #{where}.")
      pbFadeOutIn { pbStartOver(true) }
      raise "Blackout did not reach chosen tile" unless [$game_map.map_id,$game_player.x,$game_player.y]==point.take(3)
      $stats.battle_money_lost+=charged
      Paldea02.note("BLACKOUT_QA_DONE kind=#{ctx[:kind]} fee=#{charged} before=#{before} after=#{player.money} dst=#{point.join(',')}")
    rescue StandardError=>e
      player.money=before
      Paldea02.fail_at("BLACKOUT_QA_TRANSFER_FAIL",e)
      $player.heal_party
    ensure
      write_center(global,old)
      @transferring=false
    end
  rescue StandardError=>e
    @pending=nil
    Paldea02.fail_at("BLACKOUT_QA_FAIL",e)
  end

  module StartFinish
    def prepare_battle(battle)
      result=super
      PaldeaBlackoutTravelQA.prepare(battle)
      result
    end
    def after_battle(outcome,can_lose)
      ctx=PaldeaBlackoutTravelQA.take
      return super unless ctx && [2,5].include?(outcome)
      # Suppress only the engine's immediate second transfer; keep regular cleanup.
      result=super(outcome,true)
      PaldeaBlackoutTravelQA.queue(ctx)
      result
    end
  end
  module LoseMoney
    def pbLoseMoney
      return if PaldeaBlackoutTravelQA.matches?(self)
      super
    end
  end
end
if BlueKalosAndroidBoot.owned?
  BattleCreationHelperMethods.singleton_class.prepend(PaldeaBlackoutTravelQA::StartFinish)
  Battle.prepend(PaldeaBlackoutTravelQA::LoseMoney)
  EventHandlers.add(:on_enter_map,:paldea_qa_blackout_center,proc { PaldeaBlackoutTravelQA.visit })
  EventHandlers.add(:on_frame_update,:paldea_qa_blackout_return,proc { PaldeaBlackoutTravelQA.tick })
  Paldea02.note("BLACKOUT_QA_BOUND")
end
