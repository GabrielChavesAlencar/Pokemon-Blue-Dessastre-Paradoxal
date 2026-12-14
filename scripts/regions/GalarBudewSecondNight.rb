# Second Budew visit shares the original Marnie and desk actions, never the first-night ledger.
module BlueGalarBudewSecondNight
  MAP=7102
  PINS={}.freeze
  ROLES={marnie:[7336,15,12,15,13],desk:[7337,13,4,13,5]}.transform_values(&:freeze).freeze
  HOOK=:blue_galar_second_budew_marnie
  TRAINER=[:BLUE_GALAR_BUDEW_MARNIE,"Marnie",0].freeze
  def self.prepare(revision:,pin:,story:,owner:,first_rested:,verify:,catalog:,reward:,enabled:)
    return nil unless PINS[revision]==pin&&pin.is_a?(String)&&pin.match?(/\A[a-f0-9]{64}\z/)&&
      [owner,first_rested,verify,catalog,reward,enabled].all?{|f|f.is_a?(Proc)}&&
      [:next_event,:observe,:kabu_mission_open?].all?{|k|story.respond_to?(k)}
    Binding.new(pin.dup.freeze,story,owner,first_rested,verify,catalog,reward,enabled)
  end
  def self.publish!(binding)
    return false if @active||!binding.is_a?(Binding)
    @active=binding
    true
  end
  def self.interact(key,i)
    if @active&&@active.claims?
      return @active.interact(key,i)
    end
    defined?(BlueGalarBudewFirstNight)&&BlueGalarBudewFirstNight.active&.interact(key,i)
  end
  class Binding
    def initialize(pin,story,owner,first,verify,catalog,reward,enabled)
      @pin,@story,@owner,@first,@verify,@catalog,@reward,@enabled=pin,story,owner,first,verify,catalog,reward,enabled
    end
    def claims?
      @enabled.call==true&&@first.call($PokemonGlobal)==true&&
        ([:marnie,:second_rest,:morning].include?(@story.next_event)||@story.kabu_mission_open?)
    end
    def interact(key,i)
      return false if @busy||!claims?
      own=@owner.call
      step=@story.next_event
      return false unless same?(own,key,i)&&{marnie: :marnie,second_rest: :desk,morning: :marnie}[step]==key
      @busy=true
      receipt=case step
      when :marnie then fight(own,i)
      when :second_rest then rest(own,i)
      when :morning then morning(own,i)
      end
      return false unless receipt&&same?(own,key,i)&&@story.next_event==step
      @issued=receipt
      @story.observe(step,receipt)==true
    ensure
      if receipt
        @issued=nil if @issued.equal?(receipt)
      end
      @busy=false if own
    end
    def attest(key,receipt,own)
      !!(receipt.is_a?(Hash)&&receipt.equal?(@issued)&&receipt[:chapter]==key&&receipt.values_at(:owner,:starter)==own[2,2])
    end
    private
    def data(key,kind,own,extra)
      {chapter:key,kind:kind,map:MAP,owner:own[2],starter:own[3]}.merge(extra).freeze
    end
    def same?(own,key,i)
      row=ROLES[key]
      return false unless row&&own.is_a?(Array)&&own.size==4&&own==@owner.call&&
        own[0].equal?($PokemonGlobal)&&own[1].equal?($player)&&own[2]==$player.id&&
        $game_map&&$game_map.map_id==MAP&&$game_player&&
        $game_system&&i&&i.equal?($game_system.map_interpreter)&&i.running?&&
        [$game_player.x,$game_player.y,$game_player.direction]==[row[3],row[4],8]&&@verify.call($game_map,MAP,@pin)==true
      e=i.get_self
      e&&e.id==row[0]&&e.map_id==MAP&&[e.x,e.y]==row[1,2]&&e.trigger==0&&
        e.name=="GALAR_BUDEW_"+key.to_s.upcase&&$game_map.events[e.id].equal?(e)&&
        e.list.equal?(i.instance_variable_get(:@list))
    end
    def fight(o,i)
      return nil unless $game_temp&&!$game_temp.in_battle&&!$game_temp.player_transferring&&
        $game_temp.battle_rules.empty?&&!$game_temp.waiting_trainer&&$PokemonGlobal.partner.nil?&&$player.party.any?(&:able?)
      row=GameData::Trainer.try_get(*TRAINER)
      return nil unless row&&row.items.empty?&&@catalog.call(TRAINER,row)==true
      f=row.to_trainer
      observed=f.party.map{|p|[p.species,p.form,p.level]}
      expected=BlueGalarMine2Story::MARNIE.map{|sp,_,lv|[sp,0,lv]}
      return nil unless f.trainer_type==TRAINER[0]&&observed==expected&&
        pbConfirmMessage("Marnie: Que tal uma batalha antes de descansar?")&&same?(o,:marnie,i)
      starts=0;ends=[];armed=true
      EventHandlers.add(:on_start_battle,HOOK,proc{starts+=1 if same?(o,:marnie,i)})
      EventHandlers.add(:on_end_battle,HOOK,proc{|v,can_lose,*|ends<<v if can_lose==true&&same?(o,:marnie,i)})
      setBattleRule("single","canLose","cannotRun","setStyle","outcomeVar",0)
      return nil unless TrainerBattle.start_core(f)==1&&starts==1&&ends==[1]
      data(:marnie,:real_trainer_win,o,{opponent: :second_budew_marnie,roster:BlueGalarMine2Story::MARNIE,
        real_battle:true,result:1})
    ensure
      if armed
        EventHandlers.remove(:on_start_battle,HOOK);EventHandlers.remove(:on_end_battle,HOOK)
        $game_temp.clear_battle_rules if $game_temp
      end
    end
    def rest(o,i)
      return nil unless pbConfirmMessage("Quer descansar antes do desafio de Kabu?")&&same?(o,:desk,i)
      p=$player.party.dup
      return nil if p.empty?
      $player.heal_party
      return nil unless same?(o,:desk,i)&&p.size==$player.party.size&&p.zip($player.party).all?{|a,b|a.equal?(b)}&&p.all?{|v|v.hp==v.totalhp}
      data(:second_rest,:native_sleep,o,{visit: :after_mine2,real_heal:true,first_ceremony_stay:false})
    end
    def morning(o,i)
      return nil unless same?(o,:marnie,i)&&@reward.call(o,i,{card: :kabu,items:{BURNHEAL:2}.freeze}.freeze)==true
      data(:morning,:completed_scene,o,{speaker: :marnie,visit: :after_mine2,kabu_card_registered:true,
        burn_heals_offered:2,completed:true})
    end
  end
  private_constant :Binding
end
