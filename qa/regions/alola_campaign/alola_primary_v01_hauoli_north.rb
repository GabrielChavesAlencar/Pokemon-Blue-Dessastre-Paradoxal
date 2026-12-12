# frozen_string_literal: true
require_relative "alola_primary_v01_hauoli_battles"

# This gate controls northbound travel only. It never creates a Route 2 map.
module BlueAlolaV01HauoliNorth
  A=BlueAlolaFirstHauPrimary
  B=BlueAlolaV01HauoliBattles
  L=BlueAlolaPrimaryV01Lab
  S=BlueAlolaV01School
  FIELD=:@blue_alola_v01_hauoli_north
  KEY="alola:usum:hauoli:north"
  CALL="BlueAlolaV01HauoliNorth.interact"
  FLOW=%w[lillie hala tauros].freeze
  ROWS={
    11=>["Lillie na saída norte",[12,8],[12,9],8,"AlolaV01LillieKanto",:lillie],
    12=>["Hala na saída norte",[12,4],[13,4],4,"AlolaV01KukuiKanto",:hala],
    13=>["Tauros na saída norte",[11,3],[11,4],8,"AlolaV01SchoolTauros",:tauros]
  }.freeze
  GIFT=:REVIVE
  COUNT=3

  class << self
    attr_reader :outcome
    def say(text); pbMessage(text); end
    def horns?
      pbMessage("Como você vai acalmar o Tauros?",
        ["Segurar pelos chifres","Fazer carinho na cabeça","Tocar na cauda","Agora não"],4)==0
    end

    def state
      battles=B.state
      k=S.seal(KEY)
      return nil unless battles && battles["wins"]==B::VICTORIES && k
      row=$PokemonGlobal.instance_variable_get(FIELD)
      return k.merge("cues"=>[].freeze,"gift"=>false).freeze unless row
      return nil unless row.is_a?(Hash) && row.size==6 && row.slice("owner","edition","starter","key")==k
      c=row["cues"]
      return nil unless c.is_a?(Array) && c==FLOW.first(c.size) &&
        (row["gift"]==false || (row["gift"]==true && c.include?("lillie")))
      row
    end

    def ready?
      r=state
      r && r["cues"]==FLOW && $game_self_switches[[6001,13,"A"]]==true
    end

    def owned?(event,row)
      name,xy,stand,face,sprite,_=row
      [$game_map.width,$game_map.height]==[86,51] && A.position==[6001,*stand] &&
        $game_player.direction==face && L.actor?(event.id,"Alola V01: "+name,*xy,sprite) &&
        L.exact_commands?(event.list,[355,0],[[CALL],[]])
    end

    def transact!
      return :missing_catalog unless GameData::Item.exists?(GIFT)
      prior=BlueAlolaPrimaryHalaHandoff::REWARD.inventory
      return :bag_full unless $bag.can_add?(GIFT,COUNT) && $bag.add(GIFT,COUNT)
      after=BlueAlolaPrimaryHalaHandoff::REWARD.inventory
      wanted=prior.merge(GIFT=>prior.fetch(GIFT,0)+COUNT)
      unless after==wanted
        delta=after.fetch(GIFT,0)-prior.fetch(GIFT,0)
        $bag.remove(GIFT,delta) if delta>0
        A.need(BlueAlolaPrimaryHalaHandoff::REWARD.inventory==prior,"Lillie Revive rollback failed")
        return :unavailable
      end
      :granted
    end

    def interact
      @outcome=play
    end

    def play
      i=pbMapInterpreter
      event=i.running? && i.get_self
      row=event && ROWS[event.id]
      st=state
      return :unavailable unless row && st && owned?(event,row)
      cues=st.fetch("cues")
      role=row.last.to_s
      if role=="lillie"
        return :already_given if st["gift"]
        unless cues.include?(role)
          st=st.merge("cues"=>[role.freeze].freeze).freeze
          $PokemonGlobal.instance_variable_set(FIELD,st)
          say("Lillie: Boa sorte na Verdant Cavern! Trouxe algo para ajudar a sua equipe.")
        end
        return :unavailable unless owned?(event,row) && state.equal?(st)
        result=transact!
        if result==:granted
          $PokemonGlobal.instance_variable_set(FIELD,st.merge("gift"=>true).freeze)
          say("Você recebeu 3 Revives.")
        elsif result==:bag_full
          say("Lillie: A bolsa está cheia. Você pode voltar para buscar os Revives.")
        end
        return result
      end
      return :already_recorded if cues.include?(role)
      return :not_yet unless FLOW[cues.size]==role
      if role=="tauros"
        return :not_yet if $game_player.passable?(11,4,8)
        return :declined unless horns?
        return :unavailable unless owned?(event,row) && state.equal?(st)
        event.move_generic(4)
        return :occupied unless [event.x,event.y]==[10,3] && $game_player.passable?(11,4,8)
        $game_self_switches[[6001,13,"A"]]=true
        $game_map.need_refresh=true
      end
      $PokemonGlobal.instance_variable_set(FIELD,st.merge("cues"=>(cues+[role.freeze]).freeze).freeze)
      say(role=="hala" ? "Hala: O Tauros quer a sua atenção outra vez." : "Hala: Pronto! Agora podemos liberar o caminho.")
      role=="hala" ? :recorded : :cleared
    end
  end
end
