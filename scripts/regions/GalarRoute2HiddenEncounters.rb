# Signed Galar route adapters own only completed native walking steps.
# Table weights follow Sword/Shield. The trigger frequency remains the stock
# Essentials Land rule; it is not represented as an original retail rate.
module BlueGalarRoute2HiddenEncounters
  MAP=7012
  EXPECTED_HIDDEN_ROWS={7012=>5,7013=>6,7015=>7}.freeze
  def self.install!(table:,isolated:,map_id:MAP)
    return false if !EXPECTED_HIDDEN_ROWS.key?(map_id)||!table.respond_to?(:table)||!isolated.is_a?(Proc)||isolated.call!=true||
      !defined?(PokemonEncounters)||!defined?(Game_Player)||!Game_Player.method_defined?(:update_event_triggering)||
      !Game_Player.method_defined?(:turn_generic)||!Object.private_method_defined?(:pbOnStepTaken)||
      !Object.private_method_defined?(:pbBattleOnStepTaken)||!Object.private_method_defined?(:pbEncounter)
    @bindings||={}
    return false if @bindings.key?(map_id)
    @bindings[map_id]={table:table,guard:isolated,expected_rows:EXPECTED_HIDDEN_ROWS.fetch(map_id)}.freeze
    unless @installed
      Game_Player.prepend(StepWitness)
      Object.prepend(EncounterGate)
      @installed=true
    end
    true
  end
  def self.managed?;@installed&&$game_map&&@bindings.key?($game_map.map_id);end
  def self.begin_update(actor)
    return nil unless managed? && !@update&&actor.equal?($game_player)&&$player&&
      $PokemonGlobal&&$game_temp&&!$PokemonGlobal.forced_movement? && !actor.move_route_forcing&&
      actor.instance_variable_get(:@moved_this_frame)==true&&actor.instance_variable_get(:@bumping)!=true&&
      !actor.moving? && !actor.jumping?
    cfg=@bindings[$game_map.map_id]
    return nil unless cfg[:guard].call==true
    @update={binding:cfg,map:$game_map,actor:actor,owner:$player,meta:$PokemonGlobal,pos:[actor.x,actor.y].freeze,used:false}
  end
  def self.end_update(token);@update=nil if token&&@update.equal?(token);end
  def self.turn
    @turns=(@turns||0)+1
    yield
  ensure
    @turns-=1
  end
  def self.begin_step(actor,triggered)
    f=@update
    return nil unless f&&!f[:used]&&!@step&&triggered==false&&context?(f)&&actor.equal?(f[:actor])
    f[:used]=true
    x=actor.instance_variable_get(:@move_initial_x)
    y=actor.instance_variable_get(:@move_initial_y)
    return nil unless x.is_a?(Integer)&&y.is_a?(Integer)&&(x-actor.x).abs+(y-actor.y).abs==1
    @step=f.merge(rolled:false)
  end
  def self.end_step(token);@step=nil if token&&@step.equal?(token);end
  def self.context?(f)
    f[:binding][:guard].call==true&&f[:map].equal?($game_map)&&f[:owner].equal?($player)&&f[:meta].equal?($PokemonGlobal)&&
      f[:actor].equal?($game_player)&&[$game_player.x,$game_player.y]==f[:pos]
  end
  def self.with_native_table(repel)
    f=@step
    return nil unless f&&!f[:rolled]&&(@turns||0)==0&&context?(f)&&[true,false].include?(repel)&&
      $game_temp&&!$game_temp.in_battle&&!$game_temp.player_transferring&&$PokemonEncounters.is_a?(PokemonEncounters)
    f[:rolled]=true
    rows=f[:binding][:table].table(:hidden_land,f[:pos])
    return nil unless rows.is_a?(Array)&&rows.length==f[:binding][:expected_rows]&&rows.sum{|r|r[2]}==100
    tiles=$game_map.terrain_tag(*f[:pos])
    return nil unless tiles&&tiles.id==:TallGrass&&tiles.id_number==10&&tiles.land_wild_encounters==true
    land=GameData::EncounterType.try_get(:Land)
    return nil unless land&&land.trigger_chance.is_a?(Numeric)&&land.trigger_chance>0
    list=rows.map do |sp,form,weight,min,max|
      return nil unless form==:base&&weight.is_a?(Integer)&&weight>0&&
        min.is_a?(Integer)&&max.is_a?(Integer)&&min.between?(1,max)&&max<=100&&GameData::Species.try_get(sp)
      [weight,sp,min,max]
    end
    mgr=$PokemonEncounters
    prev_rates=mgr.instance_variable_get(:@step_chances)
    prev_tables=mgr.instance_variable_get(:@encounter_tables)
    return nil unless prev_tables.is_a?(Hash)&&prev_rates.is_a?(Hash)&&prev_tables.empty? && prev_rates.empty?
    rates={Land:land.trigger_chance};tables={Land:list}
    prev_state=[:@step_count,:@chance_accumulator].map{|key|mgr.instance_variable_get(key)}
    hold=@state
    prior=hold&&[:map,:owner,:meta,:actor].all?{|k|f[k].equal?(hold[k])}&&hold[:encounters].equal?(mgr)
    state=prior ? hold[:values] : [0,0]
    mgr.instance_variable_set(:@step_chances,rates)
    mgr.instance_variable_set(:@encounter_tables,tables)
    mgr.instance_variable_set(:@step_count,state[0])
    mgr.instance_variable_set(:@chance_accumulator,state[1])
    begin
      yield
    ensure
      if mgr.instance_variable_get(:@step_chances).equal?(rates)&&mgr.instance_variable_get(:@encounter_tables).equal?(tables)
        values=[:@step_count,:@chance_accumulator].map{|key|mgr.instance_variable_get(key)}
        @state=(context?(f) ? f.merge(encounters:mgr,values:values.freeze).freeze : nil)
        mgr.instance_variable_set(:@step_chances,prev_rates)
        mgr.instance_variable_set(:@encounter_tables,prev_tables)
        mgr.instance_variable_set(:@step_count,prev_state[0])
        mgr.instance_variable_set(:@chance_accumulator,prev_state[1])
      else
        # The stock map loader installed another table; never put old
        # Route 2 numbers over that destination's choices or counters.
        @state=nil
      end
    end
  end
  module StepWitness
    def update_event_triggering(*args,&block)
      frame=BlueGalarRoute2HiddenEncounters.begin_update(self)
      super
    ensure
      BlueGalarRoute2HiddenEncounters.end_update(frame)
    end
    def turn_generic(*args,&block)
      BlueGalarRoute2HiddenEncounters.turn { super }
    end
  end
  module EncounterGate
    def pbOnStepTaken(*args,&block)
      step=BlueGalarRoute2HiddenEncounters.begin_step(self,args[0])
      super
    ensure
      BlueGalarRoute2HiddenEncounters.end_step(step)
    end
    def pbBattleOnStepTaken(*args,&block)
      return super unless BlueGalarRoute2HiddenEncounters.managed?
      BlueGalarRoute2HiddenEncounters.with_native_table(args[0]) { super }
    end
    def pbEncounter(*args,&block)
      return false if BlueGalarRoute2HiddenEncounters.managed?
      super
    end
    private :pbOnStepTaken,:pbBattleOnStepTaken,:pbEncounter
  end
end
