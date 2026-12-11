# frozen_string_literal: true
require_relative "alola_primary_v01_lab_runtime"

module BlueAlolaV01Outskirts
  L=BlueAlolaPrimaryV01Lab
  A=BlueAlolaFirstHauPrimary
  H=BlueAlolaPrimaryHalaHandoff
  V=:@blue_alola_v01_outskirts_trainers
  CALL="BlueAlolaV01Outskirts.interact"
  ITEM_CALL="BlueAlolaV01Outskirts.item_ready?"
  ROWS={
    8=>["Kevin",48,42,47,42,6,"AlolaV01KukuiKanto",:YOUNGSTER,:INKAY,6,0].freeze,
    9=>["Madison",57,48,57,47,2,"AlolaV01LillieKanto",:LASS,:YUNGOOS,6,1].freeze,
    10=>["Natasha",62,55,61,55,6,"AlolaV01LillieKanto",:SWIMMER_F,:WINGULL,7,1].freeze
  }.freeze
  HANDLER=:blue_alola_v01_outskirts_native

  class << self
    attr_reader :outcome, :active_party

    def activate?
      input=L.context
      return nil unless input && L::P.expected(**input)
      H.loan_owner
    end

    def item_ready?
      return false unless A.position==[6010,55,43] && $game_player.direction==6 && activate?
      e=L.actor?(103,"Alola V01: Awakening",56,43,"AlolaV01ItemBallKanto")
      e && L.exact_commands?(e.list,[111,111,123,412,412,0],
        [[12,ITEM_CALL],[12,"pbItemBall(:AWAKENING)"],["A",0],[],[],[]])
    end

    def active?
      !@foe.nil?
    end

    def say(line); pbMessage(line); end
    def ask(name); pbConfirmMessage("#{name}: Quer batalhar?"); end

    def interact
      @outcome=play
    end

    def play
      return :unavailable if active? || A.position[0]!=6010 || [$game_map.width,$game_map.height]!=[68,65]
      interpreter=pbMapInterpreter
      e=interpreter.running? && interpreter.get_self
      row=e && ROWS[e.id]
      return :unavailable unless row && (owner=activate?)
      name,x,y,px,py,d,sprite,type,species,level,gender=row
      return :unavailable unless A.position==[6010,px,py] && $game_player.direction==d &&
        L.actor?(e.id,"Alola V01: "+name,x,y,sprite) &&
        L.exact_commands?(e.list,[355,0],[[CALL],[]])
      old=$PokemonGlobal.instance_variable_get(V)
      return :unavailable if old && (!old.is_a?(Hash) || old.keys.any? { |key| !ROWS.key?(key) })
      records=old || {}
      entry=owner.merge("key"=>"alola:usum:route_01b:#{name.downcase}","stage"=>"won").freeze
      return (records[e.id]==entry ? :already_won : :unavailable) if records.key?(e.id)
      return :unavailable unless GameData::TrainerType.exists?(type) && GameData::Species.exists?(species) &&
        !BattleCreationHelperMethods.skip_battle? && $game_temp.battle_rules.empty? && !$player.party.empty?
      return :declined unless ask(name)
      return :unavailable unless L.actor?(e.id,"Alola V01: "+name,x,y,sprite) && activate? == owner &&
        $PokemonGlobal.instance_variable_get(V).equal?(old) && $game_temp.battle_rules.empty?
      @foe=NPCTrainer.new(name,type,e.id)
      mon=Pokemon.new(species,level)
      mon.gender=gender
      @foe.party=[mon]
      @foe.lose_text="Boa batalha!"
      @active_party=@foe.party
      @decision=nil
      setBattleRule("single","canlose","cannotrun","outcomevar",-1)
      EventHandlers.add(:on_end_battle,HANDLER,proc { |decision,can_lose|
        A.need(can_lose && [1,2].include?(decision),"route trainer did not finish as a native battle")
        @decision=decision
      })
      outcome=TrainerBattle.start_core(@foe)
      A.need(outcome==@decision && A.position==[6010,px,py] && !$game_temp.player_transferring,
        "route trainer battle returned outside its event")
      return :retry if outcome==2
      A.need(outcome==1,"route trainer did not emit victory")
      $PokemonGlobal.instance_variable_set(V,records.merge(e.id=>entry).freeze)
      :won
    ensure
      if @foe && row && @foe.name==row.first
        @foe=@active_party=@decision=nil
        EventHandlers.remove(:on_end_battle,HANDLER)
        $game_temp.clear_battle_rules
      end
    end
  end
end
