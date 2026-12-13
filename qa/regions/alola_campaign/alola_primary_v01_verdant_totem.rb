# frozen_string_literal: true
require_relative "alola_primary_v01_verdant_chamber"

module BlueAlolaV01VerdantTotem
  C=BlueAlolaV01VerdantChamber
  X=BlueAlolaV01Route2Beach
  L=BlueAlolaPrimaryV01Lab
  A=BlueAlolaFirstHauPrimary
  S=BlueAlolaV01School
  ID=2
  FACE=[11,8].freeze
  AT=[C::MAP,*C::PEDESTAL].freeze
  NAME="Alola V01: Pedestal de Verdant"
  SPRITE="AlolaV01KukuiKanto"
  CALL="BlueAlolaV01VerdantTotem.interact"
  FIELD=:@blue_alola_v01_verdant_totem
  KEY="alola:usum:verdant:totem"
  END_HOOK=:blue_alola_v01_verdant_totem_end
  BERRY=:PECHABERRY
  ROSTER={
    "ULTRA_SUN"=>[
      [:GUMSHOOS,0,12,:ADAPTABILITY,[:SUPERFANG,:BITE,:TACKLE,:SCARYFACE].freeze].freeze,
      [:YUNGOOS,0,10,:STAKEOUT,[:LEER,:TACKLE,:PURSUIT,:ODORSLEUTH].freeze].freeze].freeze,
    "ULTRA_MOON"=>[
      [:RATICATE,1,12,:GLUTTONY,[:SUPERFANG,:BITE,:FURYSWIPES,:SCARYFACE].freeze].freeze,
      [:RATTATA,1,10,:HUSTLE,[:TACKLE,:TAILWHIP,:QUICKATTACK,:PURSUIT].freeze].freeze].freeze
  }.freeze

  class << self
    attr_reader :outcome,:battle
    def active?; !!@running && !!@seed; end

    def state
      s=S.seal(KEY)
      return nil unless C.ready? && s && ROSTER.key?(s["edition"])
      r=$PokemonGlobal.instance_variable_get(FIELD)
      return s.merge("won"=>false).freeze if r.nil?
      r if r==s.merge("won"=>true)
    end

    def exact_page?(e)
      p=e && e.pages.one? && e.pages.first
      p && e.name==NAME && [e.x,e.y]==FACE && p.trigger==0 && !p.through &&
        p.graphic.opacity==0 && p.graphic.character_name==SPRITE &&
        L.exact_commands?(p.list,[355,0],[[CALL],[]])
    end

    def owned?
      return false unless [$game_map.width,$game_map.height]==[22,19] &&
        [[1,2],[1,2,3]].include?($game_map.events.keys.sort) && !$PokemonGlobal.surfing
      e=X.actor(C::MAP,[22,19],ID,FACE,C::PEDESTAL,8,NAME)
      e && e.opacity==0 && e.character_name==SPRITE && L.exact_commands?(e.list,[355,0],[[CALL],[]])
    end

    def legal(row)
      spec,form,level,ability,moves=row
      actual=moves.map { |i| i==:PURSUIT && !GameData::Move.exists?(i) ? :PAYBACK : i }
      return nil unless GameData::Species.exists?(spec) && GameData::Ability.exists?(ability) &&
        actual.all? { |m| GameData::Move.exists?(m) }
      [spec,form,level,ability,actual]
    end

    def interact
      @outcome=play
    end

    def install!
      sc=BattleCreationHelperMethods.singleton_class
      sc.prepend(SceneHook) unless sc.ancestors.include?(SceneHook)
    end

    def play
      armed=false
      r=state
      return :unavailable unless r && owned? && A.position==AT && C.chamber?
      return :already_won if r["won"]
      return :unavailable if @running || !$player.able_party.any? || $DEBUG ||
        !$game_temp.battle_rules.empty? || BattleCreationHelperMethods.skip_battle?
      boss,ally=ROSTER.fetch(r["edition"]).map { |row| legal(row) }
      return :missing_catalog unless boss && ally && GameData::Item.exists?(BERRY)
      origin=$PokemonGlobal
      spec,form,level,ability,moves=boss
      @seed=Pokemon.new(spec,level)
      @seed.form=form
      @seed.gender=0
      @seed.ability=ability
      @seed.moves=moves.map { |m| Pokemon::Move.new(m) }
      @seed.item=BERRY
      @boss,@ally=boss,ally
      @joins=0
      install!
      @running=armed=true
      EventHandlers.add(:on_end_battle,END_HOOK,proc { |decision,can_lose| @after=[decision,can_lose] })
      species,form,level,ability,moves=ally
      setBattleRule("single","canlose","cannotrun","outcomevar",-1,"sosbattle","totembattle",[:DEFENSE,1],
        "setsospokemon",{species:species,form:form,level:level,ability:ability,moves:moves})
      result=WildBattle.start_core(@seed)
      A.need(@battle && @engaged.equal?(@battle) && @decision==result && @after==[result,true] &&
        @joins<=1 && origin.equal?($PokemonGlobal) && A.position==AT && state==r &&
        !$game_temp.player_transferring,"Totem result or encounter ownership did not match")
      return :retry if result==2
      A.need(result==1 && @leader && @leader.fainted? && @battle.pbParty(1).compact.all?(&:fainted?),
        "Totem victory before all native opponents fainted")
      origin.instance_variable_set(FIELD,r.merge("won"=>true).freeze)
      :won
    ensure
      if armed
        EventHandlers.remove(:on_end_battle,END_HOOK)
        $game_temp.clear_battle_rules
        @running=@seed=@boss=@ally=@leader=@battle=@engaged=@decision=@after=@joins=nil
      end
    end

    def keep_fixed?(b,args)
      return false unless active? && owned? && (args[4].nil? || Array(args[4]).empty?) &&
        args[2].is_a?(Array) && args[2].one? && args[2].first.equal?(@seed)
      A.need(!@battle,"Totem initialized twice")
      @battle=b
      true
    end

    def started(b)
      p=b.pbParty(1).compact
      mon=p.first
      @battle=b if active? && !@battle && !BlueCampaign.active? && mon.equal?(@seed)
      identity=[active?,@battle.equal?(b),@engaged.nil?,b.wildBattle?,p.length,mon && @seed && mon.personalID==@seed.personalID]
      A.need(identity==[true,true,true,true,1,true],"wrong Totem battle ownership: #{identity.inspect}")
      roster=[mon.species,mon.form,mon.level,mon.ability_id,mon.moves.map(&:id)]
      A.need(roster==@boss && mon.gender==0 && mon.item_id==BERRY,
        "wrong native Totem roster: #{roster.inspect}, gender=#{mon.gender.inspect}, item=#{mon.item_id.inspect}; expected #{@boss.inspect}, gender=0, item=#{BERRY}")
      # SOS controls reinforcements, not the trial's ball policy at scene entry.
      # This belongs to the exact scripted encounter, just as in the final den.
      b.disablePokeBalls=true
      A.need(!b.canRun && b.disablePokeBalls,
        "wrong Totem trial rules: canRun=#{b.canRun.inspect}, disablePokeBalls=#{b.disablePokeBalls.inspect}")
      @leader=mon
      @engaged=b
    end

    def joined(b)
      A.need(@engaged.equal?(b) && @joins.zero?,"Totem received an unauthorized second ally")
      @joins+=1
    end

    def ended(b,result)
      A.need(@engaged.equal?(b) && @decision.nil? && result==b.decision,"unowned Totem decision")
      @decision=result
    end
  end

  module Witness
    def pbStartBattle(b)
      BlueAlolaV01VerdantTotem.started(b)
      super
    end
    def pbSOSJoin(index)
      BlueAlolaV01VerdantTotem.joined(@battle)
      super
    end
    def pbEndBattle(result)
      BlueAlolaV01VerdantTotem.ended(@battle,result)
      super
    end
  end

  module SceneHook
    def create_battle_scene
      scene=super
      scene.extend(Witness) if BlueAlolaV01VerdantTotem.active?
      scene
    end
  end
end
