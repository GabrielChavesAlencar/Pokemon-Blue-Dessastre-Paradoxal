# frozen_string_literal: true
require_relative "alola_primary_v01_verdant_skull"

module BlueAlolaV01VerdantFinalDen
  K=BlueAlolaV01VerdantSkull
  A=BlueAlolaFirstHauPrimary
  S=BlueAlolaV01School
  L=BlueAlolaPrimaryV01Lab
  ID=6
  AT=[6032,29,22].freeze
  FACE=[29,21].freeze
  FIELD=:@blue_alola_v01_verdant_final_den
  KEY="alola:usum:verdant:final_den"
  CALL="BlueAlolaV01VerdantFinalDen.interact"
  NAME="Alola V01: Ultimo esconderijo de Verdant"
  SPRITE="AlolaV01KukuiKanto"
  END_HOOK=:blue_alola_v01_verdant_final_den_end
  ROSTERS={
    "ULTRA_SUN"=>[:GUMSHOOS,0,11,:ADAPTABILITY,[:SANDATTACK,:BITE,:SUPERFANG,:LEER].freeze].freeze,
    "ULTRA_MOON"=>[:RATICATE,1,11,:GLUTTONY,[:FOCUSENERGY,:TAILWHIP,:SUPERFANG,:TACKLE].freeze].freeze
  }.freeze

  class << self
    attr_reader :outcome

    def active?; !!@seed && !!@running; end

    def state
      trial=K.state
      return nil unless trial && trial["won"]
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
        L.exact_commands?(p.list,[355,0],[[CALL],[]])
    end

    def owned?
      return false unless A.position==AT && [$game_map.width,$game_map.height]==[36,29] &&
        $game_player.direction==8 && !$PokemonGlobal.surfing
      e=L.actor?(ID,NAME,*FACE,SPRITE)
      e && e.opacity==0 && L.exact_commands?(e.list,[355,0],[[CALL],[]])
    end

    def install!
      sc=BattleCreationHelperMethods.singleton_class
      sc.prepend(SceneHook) unless sc.ancestors.include?(SceneHook)
    end

    def interact
      @outcome=play
    end

    def play
      armed=false
      row=state
      return :unavailable unless row && owned?
      return :already_won if row["won"]
      return :unavailable if @running || !$player.able_party.any? ||
        BattleCreationHelperMethods.skip_battle? || $DEBUG || !$game_temp.battle_rules.empty?
      origin=$PokemonGlobal
      species,form,level,ability,moves=ROSTERS.fetch(row.fetch("edition"))
      return :missing_catalog unless GameData::Species.exists?(species) &&
        GameData::Ability.exists?(ability) && moves.all? { |m| GameData::Move.exists?(m) }
      @seed=Pokemon.new(species,level)
      @seed.form=form
      @seed.item=nil
      @seed.ability=ability
      @seed.moves=moves.map { |m| Pokemon::Move.new(m) }
      install!
      @running=true
      armed=true
      EventHandlers.add(:on_end_battle,END_HOOK,proc { |result,can_lose| @after=[result,can_lose] })
      setBattleRule("single","canlose","cannotrun","outcomevar",-1)
      result=WildBattle.start_core(@seed)
      A.need(@battle && @engaged.equal?(@battle) && result==@terminal && @after==[result,true] &&
        origin.equal?($PokemonGlobal) && state==row && A.position==AT,"final den lost native result, consent or position")
      return :retry unless result==1
      A.need(@battle.pbParty(1).compact.one? && @battle.pbParty(1).compact.first.fainted?,
        "final den recorded victory without defeating its own Pokemon")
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
      A.need(!@battle,"final den initialized twice")
      @battle=battle
      true
    end

    def started(battle)
      foe=battle.pbParty(1).compact
      mon=foe.first
      @battle=battle if active? && !@battle && !BlueCampaign.active? && mon.equal?(@seed)
      A.need(active? && @battle.equal?(battle) && !@engaged && battle.wildBattle? &&
        foe.one? && mon.personalID==@seed.personalID &&
        [mon.species,mon.form,mon.level,mon.ability_id,mon.moves.map(&:id)]==ROSTERS.fetch(state.fetch("edition")) &&
        mon.item_id.nil?,"wrong Verdant final den")
      battle.disablePokeBalls=true
      A.need(battle.disablePokeBalls && !battle.canRun,"trial must not allow catching or running")
      @engaged=battle
    end

    def ended(battle,result)
      A.need(@engaged.equal?(battle) && result==battle.decision && @terminal.nil?,"unowned final den result")
      @terminal=result
    end
  end

  module Witness
    def pbStartBattle(battle)
      BlueAlolaV01VerdantFinalDen.started(battle)
      super
    end
    def pbEndBattle(result)
      BlueAlolaV01VerdantFinalDen.ended(@battle,result)
      super
    end
  end

  module SceneHook
    def create_battle_scene
      scene=super
      scene.extend(Witness) if BlueAlolaV01VerdantFinalDen.active?
      scene
    end
  end
end
