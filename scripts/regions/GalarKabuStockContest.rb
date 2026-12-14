# Drive the Kabu 2-vs-1 contract through stock WildBattle, not an emulation.
# No authority, starter, engine hooks or battle are active on require.
module BlueGalarKabuStockContest
  MissionRejected=Class.new(StandardError)
  private_constant :MissionRejected
  VERSIONS={vulpix:[:BLUE_GALAR_KABU_COMPETITOR_VULPIX,"Darren",
      [[:ROLYCOLY,24,0],[:GROWLITHE,24,0]].freeze],
    litwick:[:BLUE_GALAR_KABU_COMPETITOR_LITWICK,"Chaka",
      [[:SIZZLIPEDE,24,1],[:SALANDIT,24,1]].freeze],
    sizzlipede:[:BLUE_GALAR_KABU_COMPETITOR_SIZZLIPEDE,"Elle",
      [[:SALANDIT,24,1]].freeze]}.transform_values(&:freeze).freeze
  def self.prepare(armed:,owner:,attest_contact:,attest_trainer:,outcome_variable:)
    return nil unless [armed,owner,attest_contact,attest_trainer].all?{|x|x.is_a?(Proc)}&&
      outcome_variable.is_a?(Integer)&&outcome_variable>1
    Driver.new(armed,owner,attest_contact,attest_trainer,outcome_variable)
  end
  def self.publish!(driver)
    return false if @driver||!driver.is_a?(Driver)||!defined?(BattleCreationHelperMethods)||
      !BattleCreationHelperMethods.respond_to?(:prepare_battle)||!BattleCreationHelperMethods.respond_to?(:after_battle)||
      !defined?(WildBattle)||!WildBattle.respond_to?(:start_core)||!driver.armed?
    BattleCreationHelperMethods.singleton_class.prepend(NativeHooks)
    @driver=driver
    true
  end
  def self.call(req);@driver&.call(req);end
  def self.verify(req,answer,owner);@driver&.verify(req,answer,owner)==true;end
  def self.native_prepared(battle);@driver&.native_prepared(battle);end
  def self.before_stock_after_battle(outcome);@driver&.before_stock_after_battle(outcome);end
  module NativeHooks
    def prepare_battle(battle)
      result=super
      BlueGalarKabuStockContest.native_prepared(battle)
      result
    end
    def after_battle(outcome,can_lose)
      BlueGalarKabuStockContest.before_stock_after_battle(outcome)
      super
    end
  end
  class Driver
    def initialize(armed,owner,contact,trainer,variable)
      @armed,@owner,@contact,@trainer,@variable=armed,owner,contact,trainer,variable
    end
    def armed?;@armed.call==true;end
    def call(req)
      who=@owner.call
      @certified=nil
      return nil unless !@frame&&armed?&&same?(who)&&$game_temp&&!$game_temp.in_battle&&
        !$game_temp.player_transferring&&$game_temp.battle_rules.empty?&&
        $PokemonGlobal.respond_to?(:partner)&&$PokemonGlobal.partner.nil?&&$player.able_pokemon_count>0&&
        valid_contact?(req,who)
      row=VERSIONS[req[:actor]]
      data=GameData::Trainer.try_get(row[0],row[1],0)
      return nil unless data&&data.id==[row[0],row[1],0]&&data.items.empty?&&
        @trainer.call(req[:actor],data,who)==true
      rival=data.to_trainer
      return nil unless rival.is_a?(NPCTrainer)&&rival.id.is_a?(Integer)&&rival.id!=$player.id&&
        rival.party.map{|p|[p.species,p.level,p.gender]}==row[2]
      wild=pbGenerateWildPokemon(req[:species],req[:level])
      return nil unless wild.is_a?(Pokemon)&&wild.species==req[:species]&&wild.level==req[:level]
      # Restore this temporary engine partner before stock after_battle,
      # because the helper otherwise heals both parties automatically.
      temp=$game_temp
      partner=[rival.trainer_type,rival.name,rival.id,rival.party]
      frame={request:req,owner:who,wild:wild,roster:rival.party,partner:partner,temp:temp}
      @frame=frame
      begin
        who[0].partner=partner
        setBattleRule("2v1")
        setBattleRule("outcomeVar",@variable)
        outcome=WildBattle.start_core(wild)
        return nil unless @frame.equal?(frame)&&frame[:restored]&&frame[:finish]==outcome&&
          same?(who)&&frame[:proof]&&@armed.call==true
        went=frame[:proof].finish!(outcome)
        return nil unless went
        answer={request:req,native_battle:true,map:req[:map],owner:who[2],starter:who[3],actor:req[:actor],
          species:req[:species],level:req[:level],battle_size:[2,1].freeze,partner_id:rival.id,
          wild_object:wild,wild_object_id:wild.object_id,outcome:went}.freeze
        @certified=[req,answer,who].freeze
        answer
      rescue MissionRejected
        nil
      ensure
        if @frame.equal?(frame)
          clear_partner(frame)
          temp.clear_battle_rules if temp.equal?($game_temp)&&!temp.in_battle
          @frame=nil
        end
      end
    end
    def verify(req,answer,who)
      old,@certified=@certified,nil
      old&&old[0].equal?(req)&&old[1].equal?(answer)&&old[2]==who&&same?(who)&&armed?
    end
    def native_prepared(b)
      f=@frame
      return unless f
      unless !f[:battle]&&f[:partner].equal?($PokemonGlobal.partner)&&armed?&&same?(f[:owner])&&
        b.is_a?(Battle)&&Array(b.party2).length==1&&Array(b.party2).first.equal?(f[:wild])
        raise MissionRejected,"Kabu encounter identity mismatch"
      end
      ally=Array(b.player)[1]
      unless ally&&ally.id==f[:partner][2]&&ally.party.equal?(f[:roster])
        raise MissionRejected,"Kabu partner identity mismatch"
      end
      f[:battle]=b
      check=->(_phase,battle,wild,player,partner){
        @frame.equal?(f)&&f[:battle].equal?(battle)&&f[:wild].equal?(wild)&&
          player.equal?(f[:owner][1])&&ally.equal?(partner)&&same?(f[:owner])&&armed?
      }
      f[:proof]=BlueGalarKabuOutcomeWitness.bind_live!(b,f[:wild],f[:owner][1],ally,check)
      raise MissionRejected,"Kabu native observer unavailable" unless f[:proof]
    end
    def before_stock_after_battle(outcome)
      f=@frame
      return unless f
      # Restore our own known object even if this aftermath no longer attests.
      f[:restored]=clear_partner(f)
      f[:finish]=outcome if f[:restored]&&f[:battle]&&f[:battle].decision==outcome&&same?(f[:owner])&&armed?
    end
    private
    def clear_partner(f)
      p=f[:owner][0]
      return false unless p.respond_to?(:partner)&&p.partner.equal?(f[:partner])
      p.partner=nil
      p.partner.nil?
    end
    def same?(who)
      who.is_a?(Array)&&who.size==4&&who[0]&&who[1]&&who[0].equal?($PokemonGlobal)&&who[1].equal?($player)&&
        who[2].is_a?(Integer)&&who[2]==$player.id&&who[3].is_a?(Integer)&&@owner.call==who
    end
    def valid_contact?(req,who)
      return false unless req.is_a?(Hash)&&req.frozen?&&req[:callback_nonce]&&$game_map&&$game_system&&
        req.values_at(:scope,:owner,:starter,:map,:require_competing_trainer,:retain_actual_capture)==
          [:kabu_fire_challenge,who[2],who[3],$game_map.map_id,true,true]&&VERSIONS.key?(req[:actor])&&
        req[:interpreter].equal?($game_system.map_interpreter)&&
        @contact.call(req,who)==true
      sp,lv,eid=BlueGalarKabuMissionHost::BATTLE.fetch(req[:actor]).first(3)
      req.values_at(:species,:level,:event)==[sp,lv,eid]
    end
  end
  private_constant :Driver
end
