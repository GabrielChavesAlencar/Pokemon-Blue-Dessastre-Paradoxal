# Verified local Route 3 optional pickups and mine-mouth healing contact.
# Does not open a door, write a center checkpoint or alter shared stock data.
module BlueGalarRoute3Optionals
  MAP=7013
  KEY=:@blue_galar_route3_optional_items_v1
  ROWS={
    heal_balls:[7411,[52,27],[52,28],8,:HEALBALL,3,"Object ball"],
    burn_heal:[7412,[55,27],[55,28],8,:BURNHEAL,1,""],
    super_potion:[7413,[16,9],[17,9],4,:SUPERPOTION,1,"Object ball"],
    mine_healer:[7414,[21,4],[20,4],6,nil,0,"BlueGalarRoute3HealerQA"]
  }.transform_values{|row|row.map{|v|v.is_a?(Array)||v.is_a?(String) ? v.freeze : v}.freeze}.freeze
  def self.bind!(verify:)
    return false if @verify||!verify.is_a?(Proc)
    @verify=verify
    true
  end
  def self.interact(key,i)
    return false if @busy
    who=owner
    return false unless who && exact?(key,i)
    @busy=true
    armed=true
    return heal(who,i) if key==:mine_healer
    saved=read(who)
    return false unless saved && !saved[:found].include?(key)
    eid,_,_,_,item,qty,_=ROWS.fetch(key)
    bag=$bag
    return false unless bag&&GameData::Item.try_get(item)&&$game_self_switches
    before=bag.quantity(item)
    result=bag.add_all(item,qty)
    accepted=result==true&&bag.quantity(item)==before+qty&&bag.equal?($bag)&&
      who==owner&&exact?(key,i)&&read(who)==saved
    unless accepted
      extra=bag.quantity(item)-before
      if extra>0
        raise "Route 3 item rollback failed" unless bag.remove_all(item,extra)&&bag.quantity(item)==before
      end
      return false
    end
    who[0].instance_variable_set(KEY,saved.merge(found:(saved[:found]+[key]).freeze).freeze)
    $game_self_switches[[MAP,eid,"A"]]=true
    $game_map.need_refresh=true
    true
  ensure
    @busy=false if armed
  end
  def self.owner
    return nil unless @verify && $game_map && $game_map.map_id==MAP && defined?(BlueGalarFirstMineStory)
    BlueGalarFirstMineStory.active&.route3_owner
  end
  def self.read(who)
    default={schema:1,owner:who[2],starter:who[3],found:[].freeze}.freeze
    return default unless who[0].instance_variable_defined?(KEY)
    saved=who[0].instance_variable_get(KEY)
    return nil unless saved.is_a?(Hash)&&saved.keys.sort==default.keys.sort&&
      saved.values_at(:schema,:owner,:starter)==default.values_at(:schema,:owner,:starter)&&
      saved[:found].is_a?(Array)&&saved[:found].uniq==saved[:found]&&
      saved[:found].all?{|k| k!=:mine_healer&&ROWS.key?(k)}
    saved
  end
  def self.exact?(key,i)
    row=ROWS[key]
    return false unless row && i && $game_map && $game_player && $game_system &&
      i.equal?($game_system.map_interpreter)&&i.running?
    eid,at,stand,dir,_,_,sprite=row
    e=$game_map.events[eid]
    label="GALAR_R03_OPTIONAL_#{key.to_s.upcase}"
    label+=" HiddenItem" if key==:burn_heal
    e && e.name==label && e.map_id==MAP &&
      e.trigger==0 && [e.x,e.y]==at && e.character_name==sprite &&
      e.equal?(i.get_self)&&e.list.equal?(i.instance_variable_get(:@list))&&
      [$game_player.x,$game_player.y,$game_player.direction]==stand+[dir]&&
      @verify.call($game_map,key,e)==true
  end
  def self.heal(who,i)
    list=who[1].party.dup.freeze
    return false if list.empty?
    pbMessage("Seus Pokémon podem descansar antes de entrar na mina.")
    return false unless who==owner&&exact?(:mine_healer,i)&&
      list.size==who[1].party.size&&list.zip(who[1].party).all?{|a,b|a.equal?(b)}
    list.each(&:heal)
    true
  end
  private_class_method :owner,:read,:exact?,:heal
end
