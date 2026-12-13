# Native Route 5 contacts. Caller seals the compiled PBS and installs this only
# in a reviewed campaign. No map is registered or battle started on load.
module BlueGalarRoute5NativePages
  ROLES={
    yell_first:[7511,"trainer_YOUNGSTER",[37,11],[37,12]],
    yell_second:[7512,"trainer_YOUNGSTER",[38,11],[38,12]],
    doctor:[7513,"trainer_GENTLEMAN",[39,11],[39,12]],
    hop:[7514,"trainer_BLUE_GALAR_HOP_QA",[52,12],[52,13]]
  }.transform_values{|id,g,a,s|[id,g.freeze,a.freeze,s.freeze].freeze}.freeze
  TRAINERS={
    yell_first:[:BLUE_GALAR_ROUTE5_YELL,"Grunt A",0],
    yell_second:[:BLUE_GALAR_ROUTE5_YELL,"Grunt B",0],
    hop:[:BLUE_GALAR_ROUTE5_HOP,"Hop",nil]
  }.transform_values(&:freeze).freeze
  EDITIONS=[:GROOKEY,:SCORBUNNY,:SOBBLE].freeze

  def self.bind!(manifest:,pin:,validate_manifest:,verify_map:,verify_foe:,check_port:,
                 owner:,grass_badge:,bike_status:,grant_land:,bag:,armed:)
    tools=[validate_manifest,verify_map,verify_foe,check_port,owner,grass_badge,bike_status,grant_land,bag,armed]
    return false if @binding || @attempted || !defined?(EventHandlers)||
      !tools.all?{|f|f.is_a?(Proc)}||!pin.is_a?(String)||!pin.match?(/\A[0-9a-f]{64}\z/)||
      !manifest.is_a?(Hash)||validate_manifest.call(manifest,pin)!=true||manifest["map"]!=7015||
      manifest["contacts"]!=ROLES.transform_keys(&:to_s)||!manifest["map_sha256"].is_a?(String)||
      !manifest["map_sha256"].match?(/\A[0-9a-f]{64}\z/)
    scope={owner:owner,map:verify_map,foe:verify_foe,port:check_port,armed:armed,
      body:manifest["map_sha256"].dup.freeze}.freeze
    verifier=->(key,receipt,o) do
      if [:enter,:leave].include?(key)
        armed.call==true && check_port.call(key,receipt,o)==true
      else
        tag=key==:revive ? :hop : key
        interpreter=receipt[:interpreter]
        @binding.equal?(scope)&&contact?(tag,interpreter)&&receipt[:auth].equal?(@nonce)
      end
    end
    ledger=BlueGalarRoute5Story.bind(owner:owner,grass_badge:grass_badge,verify_contact:verifier,
          bike_status:bike_status,grant_land:grant_land,bag:bag)
    return false unless ledger
    @attempted=true
    EventHandlers.add(:on_start_battle,:blue_galar_route5_start,proc{observe_start})
    EventHandlers.add(:on_end_battle,:blue_galar_route5_end,proc{|result,can_lose|observe_end(result,can_lose)})
    @ledger=ledger
    @binding=scope
    true
  rescue StandardError
    false
  end

  def self.action(key,i)
    return false if @nonce||!contact?(key,i)||!$game_temp||$game_temp.in_battle||
      $game_temp.waiting_trainer||!$game_temp.battle_rules.empty?
    entry=@ledger.pending
    return false unless entry==key || (key==:hop&&entry.nil?)
    o=@binding[:owner].call
    return false unless o.is_a?(Array)&&o.size==5&&o.first.equal?($PokemonGlobal)&&o[1].equal?($player)
    @nonce=Object.new
    ticket={owner:o[2],starter:o[3],map:7015,auth:@nonce,interpreter:i}
    if key==:doctor
      result=@ledger.doctor!(ticket.merge(kind: :real_action))
      pbMessage(_INTL("Pode usar a bicicleta em terra firme.").dup) if [:granted_land,:already_owned].include?(result)
      return result
    end
    return @ledger.revive!(ticket.merge(kind: :real_action)) if key==:hop&&entry.nil?
    t,n,v=TRAINERS.fetch(key)
    if key==:hop
      v=EDITIONS.index(o[4])
      return false unless v&&pbConfirmMessage(_INTL("Hop: Vamos batalhar?").dup)
    end
    data=GameData::Trainer.try_get(t,n,v)
    return false unless data&&data.items.empty?&&contact?(key,i)
    enemy=data.to_trainer
    roster=native_roster(enemy)
    return false unless roster==expected_roster(key,o[4])&&@binding[:foe].call(:before,enemy,roster,o)==true
    temp=$game_temp
    @trial={actor:enemy,roster:roster,who:o,location:$game_map,int:i,key:key,starts:0,ends:0,valid:true}
    setBattleRule("single")
    setBattleRule("noDynamax",:All) if defined?(Settings::NO_DYNAMAX)
    won=TrainerBattle.start(enemy)
    r=@trial
    return false unless won==true&&r[:starts]==1&&r[:ends]==1&&r[:result]==1&&r[:valid]&&
      r[:location].equal?($game_map)&&contact?(key,i)&&@binding[:owner].call==o
    @ledger.battle!(key,ticket.merge(opponent:key,result:1,kind: :real_trainer_result,single:true,roster:roster))
  ensure
    if ticket
      @trial=nil
      @nonce=nil
      temp.clear_battle_rules if temp&&temp.equal?($game_temp)&&!temp.in_battle
    end
  end

  def self.enter_from_turffield?(r)
    @binding&&@binding[:armed].call==true&&@ledger.enter_from_turffield?(r)
  end
  def self.leave?(id,r)
    @binding&&@binding[:armed].call==true&&@ledger.leave?(id,r)
  end
  def self.contact?(key,i)
    row=ROLES[key]
    return false unless row&&@binding&&@binding[:armed].call==true&&$game_system&&$game_player&&$game_map&&
      $game_map.map_id==7015&&i&&i.equal?($game_system.map_interpreter)&&i.running?&&
      $PokemonGlobal&&!$PokemonGlobal.partner&&@binding[:map].call($game_map,@binding[:body])==true
    e=$game_map.events[row[0]]
    e&&e.equal?(i.get_self)&&e.list.equal?(i.instance_variable_get(:@list))&&e.trigger==0&&e.map_id==7015&&
      e.name=="GALAR_R05_#{key.to_s.upcase}"&&e.character_name==row[1]&&[e.x,e.y]==row[2]&&
      [$game_player.x,$game_player.y,$game_player.direction]==row[3]+[8]
  end
  def self.native_roster(trainer)
    trainer.party.map{|p|[p.species,p.form,p.level,p.gender]}
  end
  def self.expected_roster(key,species)
    m=BlueGalarRoute5Story
    case key
    when :yell_first then m::FIRST
    when :yell_second then m::SECOND
    when :hop then m::HOP+[[m::STARTERS.fetch(species),0,21,0]]
    end
  end
  def self.observe_start
    q=@trial
    return unless q
    q[:starts]+=1
    q[:valid]&&=contact?(q[:key],q[:int])&&@binding[:owner].call==q[:who]&&
      @binding[:foe].call(:battle,q[:actor],q[:roster],q[:who])==true
  end
  def self.observe_end(result,can_lose)
    q=@trial
    return unless q
    q[:ends]+=1
    q[:result]=result
    q[:valid]&&=can_lose==false&&q[:location].equal?($game_map)&&@binding[:owner].call==q[:who]
  end
  private_class_method :contact?,:native_roster,:expected_roster,:observe_start,:observe_end
end
