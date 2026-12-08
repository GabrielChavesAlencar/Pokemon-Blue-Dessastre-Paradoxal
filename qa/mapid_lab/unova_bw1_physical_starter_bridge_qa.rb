# Detached QA only: requiring this source does not register hooks.
module BlueUnovaBW1PhysicalStarterBridgeQA
  CHOSEN = "UNOVA_BW1_CHOSEN_STARTER".freeze
  GIFT_DONE = "UNOVA_U07_STARTER_GIFT".freeze
  BW1 = :@blue_unova_bw1_prologue
  PROLOGUE = "mapid_physical_prologue".freeze
  REGION = "UNOVA".freeze
  SPECIES = [:SNIVY,:TEPIG,:OSHAWOTT].freeze
  PENDING = {"version"=>1,"region"=>REGION,"phase"=>"pending"}.freeze

  def self.open_history(meta)
    history=meta.instance_variable_get(BW1)
    return {} if history.nil?
    return nil unless history.instance_of?(Hash) && !history.frozen? &&
      history.keys.all? { |key| key.instance_of?(String) } &&
      !history.key?(CHOSEN) && !history.key?(GIFT_DONE)
    history
  end

  def self.owns_region?(regions)
    regions.instance_of?(Hash) && regions["version"].equal?(1) &&
      regions.values_at("initial","current")==[REGION,REGION]
  end

  def self.at_owned_action?
    return false unless defined?($game_map) && $game_map && $game_map.map_id==4000 &&
      defined?($game_player) && $game_player &&
      [$game_player.x,$game_player.y,$game_player.direction]==[8,6,8]
    gift=$game_map.events[2]
    interp=pbMapInterpreter
    gift && interp && interp.running? && interp.instance_variable_get(:@event_id)==2 &&
      [gift.x,gift.y]==[8,5] && gift.trigger==0 && gift.list.count { |cmd|
        cmd.code==355 && cmd.parameters==["BlueUnovaMapIDPhysicalGift.play"]
      }==1
  end

  # Observe the original Action and recorder in the same call stack. A saved
  # {phase,region,starter,version} object alone cannot attest the physical event.
  # The observer only mirrors the two pre-existing historical BW1 keys.
  def self.observe_action!
    return false if @active || !block_given?
    return false unless defined?(BlueMapIDLabRegionalStart) && defined?(BlueUnovaMapIDPhysicalGift) &&
      defined?($PokemonGlobal) && $PokemonGlobal && $PokemonGlobal.respond_to?(:blue_regions) &&
      defined?($player) && $player && $player.party.instance_of?(Array) && $player.party.empty?
    meta=$PokemonGlobal
    regions=meta.blue_regions
    return false unless owns_region?(regions) && regions[PROLOGUE]==PENDING &&
      regions[PROLOGUE]["version"].equal?(1) && open_history(meta) && at_owned_action? &&
      BlueMapIDLabRegionalStart.prologue_pending?(REGION)
    initial=meta.instance_variable_get(BW1)
    prior=open_history(meta).dup
    gift_module=BlueUnovaMapIDPhysicalGift
    recorder_module=BlueMapIDLabRegionalStart
    gift_class=gift_module.singleton_class
    recorder_class=recorder_module.singleton_class
    gifts,records=0,0
    inside=false
    valid=true
    witnessed=false
    mon=nil
    index=nil
    trace=TracePoint.new(:call,:return) do |point|
      if point.self.equal?(gift_module) && point.defined_class.equal?(gift_class) && point.method_id==:play
        if point.event==:call
          gifts+=1
          valid=false unless gifts==1 && at_owned_action? && regions[PROLOGUE]==PENDING
          inside=true
        else
          witnessed=inside && point.return_value.equal?(true) && at_owned_action? && records==1 &&
            index && receipt_matches?(meta,regions,mon,index)
          inside=false
        end
      elsif point.self.equal?(recorder_module) && point.defined_class.equal?(recorder_class) &&
          point.method_id==:record_prologue_starter!
        if point.event==:call
          records+=1
          if inside && records==1 && at_owned_action? && point.binding.local_variable_get(:region)==REGION
            mon=point.binding.local_variable_get(:mon)
            index=mon && SPECIES.index(mon.species)
            valid=false unless index && $player.party.length==1 && $player.party.first.equal?(mon) && mon.level.equal?(5)
          else
            valid=false
          end
        else
          valid=false unless inside && point.return_value.equal?(true) &&
            index && receipt_matches?(meta,regions,mon,index)
        end
      end
    end
    @active=true
    begin
      trace.enable { yield }
      return false unless valid && witnessed && gifts==1 && records==1 &&
        receipt_matches?(meta,regions,mon,index) &&
        meta.instance_variable_get(BW1).equal?(initial) && open_history(meta)==prior
      meta.instance_variable_set(BW1,prior.merge(CHOSEN=>SPECIES.fetch(index).to_s,GIFT_DONE=>true))
      true
    ensure
      @active=false
    end
  end

  def self.receipt_matches?(meta,regions,mon,index)
    return false unless $PokemonGlobal.equal?(meta) && meta.blue_regions.equal?(regions) &&
      owns_region?(regions) && $player.party.length==1 && $player.party.first.equal?(mon) &&
      mon.species.equal?(SPECIES.fetch(index)) && mon.level.equal?(5)
    receipt=regions[PROLOGUE]
    receipt.instance_of?(Hash) && receipt["version"].equal?(1) &&
      receipt=={"version"=>1,"region"=>REGION,"phase"=>"starter_received","starter"=>SPECIES.fetch(index).to_s}
  end
end
