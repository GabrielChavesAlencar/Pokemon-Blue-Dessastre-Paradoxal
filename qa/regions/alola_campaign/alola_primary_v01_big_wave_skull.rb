# frozen_string_literal: true
require_relative "alola_primary_v01_route2_beach"

module BlueAlolaV01BigWaveSkull
  X=BlueAlolaV01Route2Beach
  A=BlueAlolaFirstHauPrimary
  S=BlueAlolaV01School
  TYPE=:ALOLAN_USUM_SKULL_GRUNT_MAN
  KEY="alola:usum:big_wave_beach:team_skull"
  FIELD=:@blue_alola_v01_big_wave_skull
  HANDLER=:blue_alola_v01_big_wave_skull_outcome
  GIFT=:FRESHWATER
  CALL="BlueAlolaV01BigWaveSkull.challenge"
  REWARD="BlueAlolaV01BigWaveSkull.reward"
  EXIT_NAME="Alola V01: Praia Big Wave para Rota 2"
  GIFT_NAME="Alola V01: Atendente da Praia Big Wave"
  GIFT_ID=4
  GIFT_TILE=[25,17].freeze
  GIFT_STAND=[25,18].freeze

  class << self
    attr_reader :outcome
    def active?; @active==true; end
    def say(line); pbMessage(line); end
    def accept?; pbConfirmMessage("Quer enfrentar o recruta da Team Skull?"); end

    def state
      k=S.seal(KEY)
      return nil unless X::NORTH.ready? && k
      r=$PokemonGlobal.instance_variable_get(FIELD)
      return k.merge("won"=>false,"gift"=>false).freeze unless r
      return nil unless r.is_a?(Hash) && r.size==6 && r.slice("owner","edition","starter","key")==k &&
        [true,false].include?(r["won"]) && [true,false].include?(r["gift"]) && (!r["gift"] || r["won"])
      r
    end

    def exit_actor
      e=X.actor(6035,[46,43],1,[45,40],X::BEACH_STAND,6,EXIT_NAME)
      e if e && e.list.map(&:code)==[355,0] && e.list[0].parameters==[CALL]
    end

    def can_leave?
      st=state
      return false unless st && st["won"] && $game_self_switches[[6035,1,"A"]]==true &&
        $game_self_switches[[6011,21,"A"]]==true
      e=X.actor(6035,[46,43],1,[45,40],X::BEACH_STAND,6,EXIT_NAME)
      return false unless e && e.list.map(&:code)==[111,201,412,0] &&
        e.list[0].parameters==[12,"BlueAlolaV01BigWaveSkull.can_leave?"]
      e.list[1].parameters==[0,6011,*X::ENTRY,6,0]
    end

    def gift_actor
      e=X.actor(6035,[46,43],GIFT_ID,GIFT_TILE,GIFT_STAND,8,GIFT_NAME)
      e if e && e.list.map(&:code)==[355,0] && e.list[0].parameters==[REWARD]
    end

    def challenge
      @outcome=play
    end

    def play
      owner=false
      current=state
      e=exit_actor
      return :unavailable unless e && current && !current["won"] && !active? &&
        !$player.party.empty? && $game_temp.battle_rules.empty? && !BattleCreationHelperMethods.skip_battle?
      return :missing_catalog unless GameData::TrainerType.exists?(TYPE) && GameData::Species.exists?(:DROWZEE)
      say("Atendente: Por favor, deixem o Mantine em paz!")
      say("Recruta da Team Skull: Se vai se meter, encare a gente!")
      return :declined unless accept?
      return :unavailable unless exit_actor.equal?(e) && state==current
      mon=Pokemon.new(:DROWZEE,9)
      mon.gender=0
      mon.item=nil
      foe=NPCTrainer.new("Recruta",TYPE,e.id)
      foe.party=[mon]
      foe.lose_text="Tá bom, vamos deixar o Mantine em paz."
      owner=@active=true
      observed=nil
      setBattleRule("single","canlose","cannotrun","outcomevar",-1)
      EventHandlers.add(:on_end_battle,HANDLER,proc { |d,can_lose| observed=d if can_lose })
      result=TrainerBattle.start_core(foe)
      A.need(result==observed && exit_actor.equal?(e) && state==current && !$game_temp.player_transferring,
        "Big Wave battle returned outside its authentic event")
      return :retry if result==2
      A.need(result==1,"Big Wave Skull victory was not native")
      $PokemonGlobal.instance_variable_set(FIELD,current.merge("won"=>true).freeze)
      $game_self_switches[[6035,1,"A"]]=true
      $game_self_switches[[6035,5,"A"]]=true
      $game_self_switches[[6011,21,"A"]]=true
      $game_map.need_refresh=true
      say("Atendente: Obrigado por ajudar! Passe no quiosque para pegar sua recompensa.")
      :won
    ensure
      if owner
        EventHandlers.remove(:on_end_battle,HANDLER)
        $game_temp.clear_battle_rules
        @active=false
      end
    end

    def reward
      @outcome=claim
    end

    def claim
      st=state
      return :not_yet unless gift_actor && st && st["won"]
      return :already_given if st["gift"]
      return :missing_catalog unless GameData::Item.exists?(GIFT)
      inv=BlueAlolaPrimaryHalaHandoff::REWARD
      before=inv.inventory
      if !($bag.can_add?(GIFT,1) && $bag.add(GIFT,1))
        A.need(inv.inventory==before,"Big Wave bag changed without the reward")
        say("Atendente: Sua bolsa está cheia. Guardo a recompensa para quando você voltar.")
        return :bag_full
      end
      after=inv.inventory
      unless after==before.merge(GIFT=>before.fetch(GIFT,0)+1)
        delta=after.fetch(GIFT,0)-before.fetch(GIFT,0)
        $bag.remove(GIFT,delta) if delta>0
        A.need(inv.inventory==before,"Big Wave reward rollback failed")
        return :unavailable
      end
      $PokemonGlobal.instance_variable_set(FIELD,st.merge("gift"=>true).freeze)
      say("Você recebeu uma Fresh Water.")
      :granted
    end
  end
end
