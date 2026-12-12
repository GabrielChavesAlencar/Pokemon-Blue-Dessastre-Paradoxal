# frozen_string_literal: true
require_relative "alola_primary_v01_verdant_second_den"

module BlueAlolaV01VerdantSecondDen
  P=BlueAlolaV01VerdantFirstDen
  A=BlueAlolaFirstHauPrimary
  S=BlueAlolaV01School
  L=BlueAlolaPrimaryV01Lab
  ID=3
  AT=[6032,23,6].freeze
  FACE=[23,5].freeze
  FIELD=:@blue_alola_v01_verdant_second_den
  KEY="alola:usum:verdant:second_den"
  NAME="Alola V01: Segundo esconderijo de Verdant"
  SPRITE="AlolaV01KukuiKanto"
  END_HOOK=:blue_alola_v01_verdant_second_den_end
  ROSTERS=P::ROSTERS
  STEP_HOOK=:blue_alola_v01_verdant_second_den_step

  class << self
    attr_reader :outcome

    def active?; !!@seed && !!@running; end

    def state
      first=P.state
      return nil unless first && first["won"]
      scope=S.seal(KEY)
      return nil unless scope && ROSTERS.key?(scope["edition"])
      receipt=$PokemonGlobal.instance_variable_get(FIELD)
      return scope.merge("won"=>false).freeze if receipt.nil?
      return receipt if receipt==scope.merge("won"=>true)
      nil
    end

    def exact_page?(e)
      p=e && e.pages.one? && e.pages.first
      p && e.name==NAME && [e.x,e.y]==FACE && p.trigger==0 && !p.through &&
        p.graphic.opacity==0 && p.graphic.character_name==SPRITE &&
        L.exact_commands?(p.list,[0],[[]])
    end

    def owned?
      return false unless A.position==AT && [$game_map.width,$game_map.height]==[36,29] &&
        !$PokemonGlobal.surfing
      e=$game_map.events[ID]
      e && [e.name,e.x,e.y,e.character_name,e.opacity,e.through,e.trigger]==[NAME,*FACE,SPRITE,0,false,0] &&
        L.exact_commands?(e.list,[0],[[]])
    end

    def install!
      sc=BattleCreationHelperMethods.singleton_class
      sc.prepend(SceneHook) unless sc.ancestors.include?(SceneHook)
      EventHandlers.add(:on_player_step_taken_can_transfer,STEP_HOOK,proc do |handled|
        next if handled[0] || @token || !owned? || !$scene.is_a?(Scene_Map) ||
          $game_player.move_route_forcing || pbMapInterpreterRunning? || $game_temp.in_menu ||
          $game_temp.player_transferring || $game_temp.in_battle
        r=state
        next unless r && !r["won"]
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

    def play(token)
      armed=false
      return :unavailable unless @token && @token.equal?(token)
      row=state
      return :unavailable unless row && owned?
      return :already_won if row["won"]
      return :unavailable if @running || !$player.able_party.any? ||
        BattleCreationHelperMethods.skip_battle? || $DEBUG || !$game_temp.battle_rules.empty?
      origin=$PokemonGlobal
      species,form,level=ROSTERS.fetch(row.fetch("edition"))
      @seed=Pokemon.new(species,level)
      @seed.form=form
      @seed.item=nil
      @running=true
      armed=true
      EventHandlers.add(:on_end_battle,END_HOOK,proc { |result,can_lose| @after=[result,can_lose] })
      setBattleRule("single","canlose","cannotrun","outcomevar",-1)
      result=WildBattle.start_core(@seed)
      A.need(@battle && @engaged.equal?(@battle) && result==@terminal && @after==[result,true] &&
        origin.equal?($PokemonGlobal) && state==row && A.position==AT,"second den lost native result, consent or position")
      return :retry unless result==1
      A.need(@battle.pbParty(1).compact.one? && @battle.pbParty(1).compact.first.fainted?,
        "second den recorded victory without defeating its own Pokemon")
      origin.instance_variable_set(FIELD,row.merge("won"=>true).freeze)
      :won
    ensure
      if armed
        EventHandlers.remove(:on_end_battle,END_HOOK)
        $game_temp.clear_battle_rules
        @running=@seed=@battle=@engaged=@terminal=@after=nil
      end
    end

    def keep_fixed?(battle,args)
      return false unless active? && owned? && (args[4].nil? || Array(args[4]).empty?) &&
        args[2].is_a?(Array) && args[2].one? && args[2].first.equal?(@seed)
      A.need(!@battle,"second den initialized twice")
      @battle=battle
      true
    end

    def started(battle)
      foe=battle.pbParty(1).compact
      mon=foe.first
      @battle=battle if active? && !@battle && !BlueCampaign.active? && mon.equal?(@seed)
      A.need(active? && @battle.equal?(battle) && !@engaged && battle.wildBattle? &&
        foe.one? && mon.personalID==@seed.personalID &&
        [mon.species,mon.form,mon.level]==ROSTERS.fetch(state.fetch("edition")),"wrong Verdant second den")
      battle.disablePokeBalls=true
      A.need(battle.disablePokeBalls && !battle.canRun,"trial must not allow catching or running")
      @engaged=battle
    end

    def ended(battle,result)
      A.need(@engaged.equal?(battle) && result==battle.decision && @terminal.nil?,"unowned second den result")
      @terminal=result
    end
  end

  module Witness
    def pbStartBattle(battle)
      BlueAlolaV01VerdantSecondDen.started(battle)
      super
    end
    def pbEndBattle(result)
      BlueAlolaV01VerdantSecondDen.ended(@battle,result)
      super
    end
  end

  module SceneHook
    def create_battle_scene
      scene=super
      scene.extend(Witness) if BlueAlolaV01VerdantSecondDen.active?
      scene
    end
  end
end
