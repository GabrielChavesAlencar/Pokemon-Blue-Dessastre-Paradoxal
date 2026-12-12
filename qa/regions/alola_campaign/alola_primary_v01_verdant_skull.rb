# frozen_string_literal: true
require_relative "alola_primary_v01_verdant_bridge_runtime"

module BlueAlolaV01VerdantSkull
  B=BlueAlolaV01VerdantBridge
  D=BlueAlolaV01VerdantSecondDen
  L=BlueAlolaPrimaryV01Lab
  S=BlueAlolaV01School
  A=BlueAlolaFirstHauPrimary
  TYPE=:ALOLAN_USUM_SKULL_GRUNT_MAN
  MOVE=:POUND
  ABILITY=:INSOMNIA
  SPRITE="AlolaV01SkullGrunt"
  FIELD=:@blue_alola_v01_verdant_skull
  KEY="alola:usum:verdant:team_skull"
  STEP=:blue_alola_v01_verdant_skull_step
  ENTER=:blue_alola_v01_verdant_skull_enter
  END_HOOK=:blue_alola_v01_verdant_skull_end
  AT=[6032,20,15].freeze
  LAST_DECK=[6032,19,15].freeze
  ACTORS={
    4=>["Alola V01: Recruta de Verdant",20,14,"challenge"].freeze,
    5=>["Alola V01: Segundo recruta de Verdant",21,14,"companion"].freeze
  }.freeze

  class << self
    attr_reader :outcome
    def active?; @active==true; end
    def say(line); pbMessage(line); end

    def state
      den=D.state
      owner=S.seal(KEY)
      return nil unless den && den["won"] && owner
      r=$PokemonGlobal.instance_variable_get(FIELD)
      return owner.merge("crossings"=>0,"won"=>false).freeze if r.nil?
      1.upto(2) do |n|
        return r if r==owner.merge("crossings"=>n,"won"=>false)
      end
      r if r==owner.merge("crossings"=>2,"won"=>true)
    end

    def call_for(method); "BlueAlolaV01VerdantSkull.#{method}"; end

    def exact_page?(e,id)
      name,x,y,method=ACTORS.fetch(id)
      return false unless e && [e.name,e.x,e.y]==[name,x,y] && e.pages.size==2
      p,q=e.pages
      p.trigger==0 && q.trigger==0 && p.through && !q.through &&
        !p.condition.self_switch_valid && q.condition.self_switch_valid && q.condition.self_switch_ch=="A" &&
        p.graphic.character_name=="" && q.graphic.character_name==SPRITE &&
        L.exact_commands?(p.list,[0],[[]]) && L.exact_commands?(q.list,[355,0],[[call_for(method)],[]])
    end

    def stage?
      return false unless B.gallery? && !$PokemonGlobal.surfing && @catalog_ok
      ids=$game_map.events.keys.sort
      return false unless ids==[1,2,3,4,5] || (ids==[1,2,3,4,5,6] && @final_catalog_ok) ||
        (ids==[1,2,3,4,5,6,7] && @final_catalog_ok && @chamber_catalog_ok)
      ACTORS.all? { |id,(name,x,y,_)| e=$game_map.events[id]; e && [e.name,e.x,e.y]==[name,x,y] }
    end

    def authorized_position?(id)
      e=$game_map.events[id]
      name,x,y,method=ACTORS.fetch(id)
      i=pbMapInterpreter
      e && i.running? && i.get_self.equal?(e) && A.position==[6032,x,y+1] &&
        $game_player.direction==8 && [e.name,e.character_name]==[name,SPRITE] &&
        L.exact_commands?(e.list,[355,0],[[call_for(method)],[]])
    end

    def reveal!
      ACTORS.each_key { |id| $game_self_switches[[6032,id,"A"]]=true }
      $game_map.need_refresh=true
    end

    def install!
      B.install!
      m=load_data("Data/Map6032.rxdata")
      @catalog_ok=ACTORS.keys.all? { |id| exact_page?(m.events[id],id) }
      @final_catalog_ok=defined?(BlueAlolaV01VerdantFinalDen) && BlueAlolaV01VerdantFinalDen.exact_page?(m.events[6])
      @chamber_catalog_ok=defined?(BlueAlolaV01VerdantChamber) && BlueAlolaV01VerdantChamber.gallery_page?(m.events[7])
      @last=A.position
      EventHandlers.add(:on_enter_map,ENTER,proc { |_| @last=A.position })
      EventHandlers.add(:on_player_step_taken_can_transfer,STEP,proc do |handled|
        prior=@last
        @last=A.position
        next if handled[0] || !stage? || prior!=LAST_DECK || @last!=AT ||
          $game_player.direction!=6 || !$scene.is_a?(Scene_Map) ||
          $game_player.move_route_forcing || pbMapInterpreterRunning? || $game_temp.in_menu ||
          $game_temp.player_transferring || $game_temp.in_battle
        r=state
        next unless r && r["crossings"]<2 && !r["won"]
        n=r["crossings"]+1
        $PokemonGlobal.instance_variable_set(FIELD,r.merge("crossings"=>n).freeze)
        next if n==1
        reveal!
        say("Recruta da Equipe Skull: Ei! Você de novo? Quero uma revanche!")
        say("Outro recruta: Vai nessa. Eu fico de olho no esconderijo.")
        @token=Object.new
        begin
          @outcome=play(@token)
          handled[0]=true if [:retry,:won].include?(@outcome)
        ensure
          @token=nil
          $game_temp.encounter_triggered=false if handled[0]
        end
      end)
    end

    def challenge
      return :unavailable unless stage? && authorized_position?(4)
      @outcome=play
    end

    def companion
      return unless stage? && authorized_position?(5)
      r=state
      return unless r && r["crossings"]==2
      say(r["won"] ? "Recruta: A gente vigia por aqui. Confira o último esconderijo!" : "Recruta: Meu parceiro quer uma revanche.")
    end

    def play(token=nil)
      owned=false
      return :unavailable unless stage? && ((@token && @token.equal?(token) && A.position==AT) || authorized_position?(4))
      r=state
      return :unavailable unless r && r["crossings"]==2
      if r["won"]
        say("Recruta: Já perdi. Vá ver o último esconderijo!")
        return :already_won
      end
      return :unavailable if active? || !$player.able_party.any? || $DEBUG ||
        !$game_temp.battle_rules.empty? || BattleCreationHelperMethods.skip_battle?
      return :missing_catalog unless GameData::TrainerType.exists?(TYPE) && GameData::Species.exists?(:DROWZEE) &&
        GameData::Ability.exists?(ABILITY) && GameData::Move.exists?(MOVE)
      mon=Pokemon.new(:DROWZEE,11)
      mon.gender=0
      mon.ability=ABILITY
      mon.moves=[Pokemon::Move.new(MOVE)]
      mon.item=nil
      foe=NPCTrainer.new("Recruta",TYPE,4)
      foe.party=[mon]
      foe.lose_text="Droga, perdi de novo!"
      owner=$PokemonGlobal
      location=A.position
      owned=@active=true
      observed=nil
      setBattleRule("single","canlose","cannotrun","outcomevar",-1)
      EventHandlers.add(:on_end_battle,END_HOOK,proc { |result,can_lose| observed=[result,can_lose] })
      result=TrainerBattle.start_core(foe)
      A.need(observed==[result,true] && owner.equal?($PokemonGlobal) && A.position==location &&
        state==r && !$game_temp.player_transferring,"verdant skull battle returned outside its authentic event")
      return :retry if result==2
      A.need(result==1,"verdant skull victory was not native")
      owner.instance_variable_set(FIELD,r.merge("won"=>true).freeze)
      say("Outro recruta: Vamos vigiar as tocas. Veja o último esconderijo!")
      :won
    ensure
      if owned
        EventHandlers.remove(:on_end_battle,END_HOOK)
        $game_temp.clear_battle_rules
        @active=false
      end
    end
  end
end
