# Route 3 optional trainer teams, mapped from the original walkthrough.
# https://marriland.com/sword-shield/walkthrough/grass-badge/route-3/
module BlueGalarRoute3Trainers
  KEY=:@blue_galar_route3_trainer_wins_v1
  MAP=7013
  ROWS={
    rei:[:BLUE_GALAR_R03_LASS,"Rei",[[ :VULPIX,12,1]],84],
    hannah:[:BLUE_GALAR_R03_SCHOOLGIRL,"Hannah",[[ :PANCHAM,13,0]],72],
    marvin:[:BLUE_GALAR_R03_SCHOOLBOY,"Marvin",[[ :BUDEW,12,0],[:GOSSIFLEUR,12,0]],60],
    kayleigh:[:BLUE_GALAR_R03_SCHOOLGIRL,"Kayleigh",[[ :PURRLOIN,12,1],[:SKWOVET,13,0]],72],
    tad:[:BLUE_GALAR_R03_POSTMAN,"Tad",[[ :DELIBIRD,14,0]],96],
    peter:[:BLUE_GALAR_R03_SCHOOLBOY,"Peter",[[ :SIZZLIPEDE,13,0],[:DOTTLER,14,0]],60]
  }.transform_values{|type,name,team,money|[type,name.freeze,team.map(&:freeze).freeze,money].freeze}.freeze

  def self.bind_manifest!(manifest:,verify_map:,verify_party:)
    return false unless manifest.is_a?(Hash)&&verify_map.is_a?(Proc)&&verify_party.is_a?(Proc)
    pin=manifest["candidate"]
    positions=manifest["native_optional_trainers"]
    return false unless manifest["map"]==MAP&&pin.is_a?(String)&&pin.match?(/\A[a-f0-9]{64}\z/)&&
      positions.is_a?(Hash)&&positions.keys.sort==ROWS.keys.map(&:to_s).sort
    ids=[]
    contacts={}
    positions.each do |key,m|
      return false unless m.is_a?(Hash)&&m["event_id"].is_a?(Integer)&&m["event_id"]>0&&
        m["name"]=="GALAR_R03_TRAINER_#{key.upcase}"&&m["sprite"].is_a?(String)&&
        ["trainer_LASS","trainer_YOUNGSTER","trainer_GENTLEMAN"].include?(m["sprite"])&&
        [2,4,6,8].include?(m["face"])&&[m["at"],m["stand"]].all?{|xy|
          xy.is_a?(Array)&&xy.size==2&&xy.all?{|v|v.is_a?(Integer)&&v>=0}&&xy[0]<58&&xy[1]<36}
      a,b=m.values_at("at","stand")
      dx,dy={2=>[0,1],4=>[-1,0],6=>[1,0],8=>[0,-1]}.fetch(m["face"])
      return false unless a==[b[0]+dx,b[1]+dy]
      ids<<m["event_id"]
      contacts[key.to_sym]=m.transform_values{|v|v.is_a?(Array)||v.is_a?(String) ? v.dup.freeze : v}.freeze
    end
    return false unless ids.uniq==ids
    signature=pin.dup.freeze
    check=proc do |key,interpreter|
      row=contacts.fetch(key)
      next false unless $game_map&&$game_player&&verify_map.call($game_map,signature)==true
      e=$game_map.events[row["event_id"]]
      e&&e.equal?(interpreter.get_self)&&e.list.equal?(interpreter.instance_variable_get(:@list))&&
        e.name==row["name"]&&e.character_name==row["sprite"]&&e.map_id==MAP&&e.trigger==0&&
        [e.x,e.y]==row["at"]&&[$game_player.x,$game_player.y,$game_player.direction]==row["stand"]+[row["face"]]
    end
    owner=proc do
      if defined?(BlueGalarFirstMineStory)
        BlueGalarFirstMineStory.active&.route3_owner
      end
    end
    bind!(owner:owner,verify_contact:check,verify_party:verify_party)
  end

  def self.bind!(owner:,verify_contact:,verify_party:)
    return false if @binding || !defined?(EventHandlers) ||
      ![owner,verify_contact,verify_party].all?{|f|f.is_a?(Proc)}
    @binding={owner:owner,contact:verify_contact,party:verify_party}.freeze
    EventHandlers.add(:on_start_battle,:blue_galar_route3_trainer_start,proc{battle_started})
    EventHandlers.add(:on_end_battle,:blue_galar_route3_trainer_end,proc{|result,can_lose|battle_ended(result,can_lose)})
    true
  end

  def self.authored_opponents?(foes)
    run=@live
    teams=Array(foes)
    !!(run&&teams.size==1&&teams.first.equal?(run[:native_foe])&&
      run[:who]==current&&run[:map].equal?($game_map)&&signed_contact?(run[:key],run[:i]))
  end
  def self.authored_payout?(foe);authored_opponents?([foe]);end

  def self.offer(key,interpreter)
    return false if @live||!@binding||!ROWS.key?(key)||!$game_temp||
      $game_temp.in_battle||$game_temp.waiting_trainer||!$game_temp.battle_rules.empty? || 
      !signed_contact?(key,interpreter)
    owner=current
    memo=owner&&state(owner)
    return false unless memo && !memo[:won].include?(key)
    type,name,team,base=ROWS.fetch(key)
    profile=GameData::Trainer.try_get(type,name,0)
    return false unless profile&&profile.pokemon.map{|p|[p[:species],p[:level],p[:gender]]}==team&&
      GameData::TrainerType.get(type).base_money==base
    foe=profile.to_trainer
    return false unless foe&&foe.trainer_type==type&&foe.items.empty? && 
      foe.party.map{|pkmn|[pkmn.species,pkmn.level,pkmn.gender]}==team
    run={key:key,who:owner,map:$game_map,i:interpreter,team:team,type:type,name:name,native_foe:foe,starts:0,ends:0,
         valid:true,decision:nil}
    @live=run
    armed=true
    game_temp=$game_temp
    setBattleRule("noDynamax",:All) if defined?(Settings::NO_DYNAMAX)
    won=TrainerBattle.start(foe)
    return false unless won==true&&run[:starts]==1&&run[:ends]==1&&run[:valid]&&run[:decision]==1&&
      current==owner&&state(owner)==memo&&signed_contact?(key,interpreter)
    owner[0].instance_variable_set(KEY,memo.merge(won:(memo[:won]+[key]).freeze).freeze)
    true
  ensure
    if armed
      @live=nil
      game_temp.clear_battle_rules if game_temp && game_temp.equal?($game_temp) && !game_temp.in_battle
    end
  end

  def self.battle_started
    run=@live
    return unless run
    run[:starts]+=1
    run[:valid]&&=run[:map].equal?($game_map)&&run[:who]==current&&signed_contact?(run[:key],run[:i])&&
      @binding[:party].call(run[:type],run[:name],run[:team],run[:who])==true
  end

  def self.battle_ended(result,can_lose)
    run=@live
    return unless run
    run[:ends]+=1
    run[:decision]=result
    run[:valid]&&=result.is_a?(Integer)&&can_lose==false&&run[:map].equal?($game_map)&&run[:who]==current
  end

  def self.won?(key)
    o=current
    r=o&&state(o)
    !!(r&&r[:won].include?(key))
  end

  def self.current
    return nil unless @binding&&$player&&$PokemonGlobal&&$game_map&&$game_map.map_id==MAP
    o=@binding[:owner].call
    return nil unless o.is_a?(Array)&&o.size==4&&o[0].equal?($PokemonGlobal)&&
      o[1].equal?($player)&&o[2]==$player.id&&o[3].is_a?(Integer)
    o.dup.freeze
  end

  def self.signed_contact?(key,i)
    i&&$game_system&&i.equal?($game_system.map_interpreter)&&i.running? && 
      $PokemonGlobal&&!$PokemonGlobal.partner&&current&&@binding[:contact].call(key,i)==true
  end

  def self.state(o)
    default={schema:1,owner:o[2],starter:o[3],won:[].freeze}.freeze
    return default unless o[0].instance_variable_defined?(KEY)
    saved=o[0].instance_variable_get(KEY)
    return nil unless saved.is_a?(Hash)&&saved.keys.sort==default.keys.sort&&
      saved.values_at(:schema,:owner,:starter)==default.values_at(:schema,:owner,:starter)&&
      saved[:won].is_a?(Array)&&saved[:won].uniq==saved[:won]&&saved[:won].all?{|k|ROWS.key?(k)}
    saved
  end
  private_class_method :current,:signed_contact?,:state,:battle_started,:battle_ended
end
