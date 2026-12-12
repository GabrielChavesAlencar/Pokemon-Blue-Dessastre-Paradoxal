# frozen_string_literal: true
require_relative "alola_primary_v01_big_wave_skull"

module BlueAlolaV01BerryFields
  X=BlueAlolaV01Route2Beach
  G=BlueAlolaV01BigWaveSkull
  A=BlueAlolaFirstHauPrimary
  S=BlueAlolaV01School
  B=BlueAlolaPrimaryHalaHandoff::REWARD
  KEY="alola:usum:berry_fields:elder"
  FIELD=:@blue_alola_v01_berry_fields
  CALL="BlueAlolaV01BerryFields.talk"
  class << self
    attr_reader :outcome
    def say(text); pbMessage(text); end
    def master?; pbConfirmMessage("Você quer se tornar um mestre das frutas?"); end
    def story?
      state=G.state
      state && state["won"] && $game_self_switches[[6011,21,"A"]]==true &&
        $game_self_switches[[6035,1,"A"]]==true
    end
    def state
      k=S.seal(KEY)
      return nil unless story? && k
      r=$PokemonGlobal.instance_variable_get(FIELD)
      return k.merge("oran"=>false,"sitrus"=>false).freeze unless r
      return nil unless r.is_a?(Hash) && r.size==6 && r.slice("owner","edition","starter","key")==k &&
        [true,false].include?(r["oran"]) && [true,false].include?(r["sitrus"]) && (!r["sitrus"] || r["oran"])
      r
    end
    def portal?(e,operation,args)
      e && e.list.map(&:code)==[111,201,412,0] &&
        e.list[0].parameters==[12,"BlueAlolaV01BerryFields.#{operation}?"] &&
        e.list[1].parameters==args
    end
    def can_enter?
      story? && portal?(X.actor(6011,[40,36],22,[15,16],[14,16],6,"Alola V01: Rota 2 para Campos de Frutas"),
        "can_enter",[0,6034,1,13,6,0])
    end
    def can_return?
      story? && portal?(X.actor(6034,[36,31],1,[0,13],[1,13],4,"Alola V01: Campos de Frutas para Rota 2"),
        "can_return",[0,6011,14,16,4,0])
    end
    def elder
      e=X.actor(6034,[36,31],2,[19,12],[19,13],8,"Alola V01: Idoso dos Campos")
      e if e && e.list.map(&:code)==[355,0] && e.list[0].parameters==[CALL]
    end
    def give(item,st,flag)
      return :missing_catalog unless GameData::Item.exists?(item)
      before=B.inventory
      unless $bag.can_add?(item,1) && $bag.add(item,1)
        A.need(B.inventory==before,"Berry Fields bag changed without accepting reward")
        say("Sua bolsa está cheia. Volte para buscar a fruta.")
        return :bag_full
      end
      now=B.inventory
      unless now==before.merge(item=>before.fetch(item,0)+1)
        delta=now.fetch(item,0)-before.fetch(item,0)
        $bag.remove(item,delta) if delta>0
        A.need(B.inventory==before,"Berry Fields reward rollback failed")
        return :unavailable
      end
      $PokemonGlobal.instance_variable_set(FIELD,st.merge(flag=>true).freeze)
      say(flag=="oran" ? "Você recebeu uma Oran Berry." : "Você recebeu uma Sitrus Berry.")
      flag=="oran" ? :oran : :sitrus
    end
    def talk
      @outcome=meet
    end
    def meet
      e=elder
      st=state
      return :unavailable unless e && st
      return give(:ORANBERRY,st,"oran") unless st["oran"]
      return :completed if st["sitrus"]
      return :declined unless master?
      return :unavailable unless elder.equal?(e) && state==st
      if $bag.quantity(:PERSIMBERRY)<1
        say("Traga uma Persim Berry e mostre para mim.")
        return :no_persim
      end
      give(:SITRUSBERRY,st,"sitrus")
    end
  end
end
