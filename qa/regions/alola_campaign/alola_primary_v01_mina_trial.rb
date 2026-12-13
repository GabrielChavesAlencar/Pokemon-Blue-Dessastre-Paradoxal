# frozen_string_literal: true
require_relative "alola_primary_v01_mina_houseboat"
module BlueAlolaV01MinaTrial
  H=BlueAlolaV01MinaHouseboat
  A=H::R::U::A
  X=H::X; L=H::L
  W=BlueAlolaV01OwnedWild
  INV=H::R::T::INV
  FIELD=:@blue_alola_v01_mina_trial
  HOOK=:blue_alola_v01_mina_trial_end
  NPC=[2,[12,7],[12,8],"Mina no ateliê do barco Whiscash","AlolaV01MomKanto"].freeze
  TYPE=:ALOLA_V01_MINA_QA
  PETALS={
    pink:[:ALOLAUSUM_PINKPETAL,"Pétala Rosa"],
    orange:[:ALOLAUSUM_ORANGEPETAL,"Pétala Laranja"],
    blue:[:ALOLAUSUM_BLUEPETAL,"Pétala Azul"],
    green:[:ALOLAUSUM_GREENPETAL,"Pétala Verde"],
    red:[:ALOLAUSUM_REDPETAL,"Pétala Vermelha"],
    yellow:[:ALOLAUSUM_YELLOWPETAL,"Pétala Amarela"],
    purple:[:ALOLAUSUM_PURPLEPETAL,"Pétala Roxa"],
    rainbow:[:ALOLAUSUM_RAINBOWFLOWER,"Flor Arco-íris"]
  }.freeze
  ORDER=[:won_mina,:pink,:won_ilima,:orange,:won_lush,:blue_green,:won_kiawe,:won_david,:red,:sophocles_done,:yellow,:nanu_done,:purple,:rainbow,:won_totem,:fairium].freeze
  TEAM=[
    [:MAWILE,0,51,1,:INTIMIDATE,[:IRONHEAD,:PLAYROUGH,:SUCKERPUNCH],nil],
    [:GRANBULL,0,51,0,:INTIMIDATE,[:STONEEDGE,:PLAYROUGH,:EARTHQUAKE],nil],
    [:RIBOMBEE,0,51,1,:SHIELDDUST,[:POLLENPUFF,:DAZZLINGGLEAM,:PSYCHIC],:FAIRIUMZ],
  ].freeze
  class << self
    attr_reader :outcome,:battle_key
    def active?; !!@battle_key; end
    def say(line); pbMessage(line.dup); end
    def prepare_catalog!
      base=GameData::Item.try_get(:TOWNMAP)
      return false unless base && base.is_key_item?
      PETALS.values.all? do |id,name|
        unless GameData::Item.exists?(id)
          GameData::Item.register(id:id,real_name:name,real_name_plural:name,pocket:base.pocket,price:0,
            sell_price:0,consumable:false,show_quantity:false,flags:["KeyItem"],real_description:"Parte da prova de Mina em Alola.")
        end
        entry=GameData::Item.get(id)
        entry.is_key_item? && !entry.consumed_after_use? && entry.pocket==base.pocket
      end
    end
    def state
      return unless H.ready?
      steps=$PokemonGlobal.instance_variable_get(FIELD) || []
      steps if steps.is_a?(Array) && steps.length<=ORDER.size && steps==ORDER.take(steps.length)
    end
    def next_step; s=state; ORDER[s.length] if s; end
    def done?(k); state && state.include?(k); end
    def step(k)
      raise "Mina trial out of order" unless next_step==k
      $PokemonGlobal.instance_variable_set(FIELD,state+[k])
    end
    def owns?
      i,xy,at,label,art=NPC
      e=X.actor(6111,[23,18],i,xy,at,8,"Alola V01: "+label)
      e && e.character_name==art && L.exact_commands?(e.list,[355,0],[["BlueAlolaV01MinaTrial.mina"],[]])
    end
    def build_trainer(name,type,gender,base,team)
      return unless pbResolveBitmap("Graphics/Trainers/#{type}")
      return if team.any? { |row| row[1] > 0 && !GameData::Species.exists?(row[0]) }
      GameData::TrainerType.register(id:type,real_name:name,gender:gender,base_money:base,skill_level:75) unless
        GameData::TrainerType.exists?(type)
      mons=team.map { |s| W.build(s) }
      return if mons.any?(&:nil?)
      trainer=NPCTrainer.new(name,type,0)
      trainer.party=mons
      trainer.lose_text="Foi uma excelente luta."
      trainer
    end
    def trainer_battle(key,trainer,owner:)
      armed=false
      return :unavailable if active? || $DEBUG || $PokemonGlobal.partner || $player.able_party.empty? ||
        !$game_temp.battle_rules.empty? || BattleCreationHelperMethods.skip_battle? || !owner.call
      return :missing_catalog unless trainer
      armed=true
      @battle_key=key
      receipt=nil
      EventHandlers.add(:on_end_battle,HOOK,proc { |d,can_lose| receipt=[d,can_lose] })
      setBattleRule("single","canlose","cannotrun","outcomevar",-1)
      result=TrainerBattle.start_core(trainer)
      A.need(receipt==[result,true] && owner.call,"Mina trial event did not own the native result")
      return :retry if result==2
      A.need(result==1,"Mina trial requires an actual trainer victory")
      :won
    ensure
      if armed
        EventHandlers.remove(:on_end_battle,HOOK)
        $game_temp.clear_battle_rules
        @battle_key=nil
      end
    end
    def petal(k,phase=k)
      return :blocked unless next_step==phase
      return :missing_catalog unless prepare_catalog!
      id,_=PETALS.fetch(k)
      return :bag_full unless $bag.has?(id) || ($bag.can_add?(id,1) && pbReceiveItem(id,1))
      step(phase)
      :received
    end
    def mina
      @outcome=:blocked
      return unless H.ready? && owns?
      if next_step==:won_mina
        return @outcome=:missing_catalog unless prepare_catalog!
        t=build_trainer("Mina",TYPE,1,120,TEAM)
        result=trainer_battle(:mina,t,owner:proc { owns? && next_step==:won_mina })
        return @outcome=result unless result==:won
        step(:won_mina)
      end
      if next_step==:pink
        result=petal(:pink)
        if result==:received
          say("Mina: Leve a Pétala Rosa e procure os outros capitães. Comece com Ilima, no cemitério de Hau’oli.")
        else
          say("Mina: Guarde um espaço para a pétala; ela fica comigo até você poder levar.")
        end
        return @outcome=result
      end
      if defined?(BlueAlolaV01MinaTotem) && BlueAlolaV01MinaTotem.ready?
        return @outcome=BlueAlolaV01MinaTotem.mina
      end
      say("Mina: Ainda faltam as outras pétalas dos capitães.") if done?(:pink)
      @outcome=:wait
    end
  end
end
