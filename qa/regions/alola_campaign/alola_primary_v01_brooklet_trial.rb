# frozen_string_literal: true
require_relative "alola_primary_v01_brooklet_lana"

module BlueAlolaV01BrookletTrial
  P=BlueAlolaV01BrookletLana
  MAP=P::MAP
  A=BlueAlolaFirstHauPrimary
  L=P::L
  X=P::X
  FIELD=:@blue_alola_v01_brooklet_trial
  GIFT=:@blue_alola_v01_brooklet_lana_reward
  INV=BlueAlolaV01VerdantReward::INV
  CRYSTAL=:WATERIUMZ
  ROD=:SUPERROD
  BALL=:DIVEBALL
  END_HOOK=:blue_alola_v01_brooklet_trial_end
  GATES={
    into_den:[10,[27,46],[27,45],2,"Alola V01: entrada do Totem de Brooklet",[0,MAP,20,41,8,0]],
    out_den:[11,[20,42],[20,41],2,"Alola V01: saída do Totem de Brooklet",[0,MAP,27,45,8,0]]
  }.freeze
  ACTORS={
    second:[6,[30,20],[30,21],8,"Alola V01: Cardume do segundo lago","NPC_SM_Wishiwashi"],
    optional_second:[7,[30,22],[30,21],2,"Alola V01: Dewpider do segundo lago","NPC_SM_Wishiwashi"],
    third:[8,[41,35],[42,35],4,"Alola V01: Cardume do terceiro lago","NPC_SM_Wishiwashi"],
    optional_third:[9,[41,36],[40,36],6,"Alola V01: Dewpider do terceiro lago","NPC_SM_Wishiwashi"],
    totem:[13,[16,40],[17,40],4,"Alola V01: Totem de Brooklet","object_ARAQUANID"]
  }.freeze
  WISH=[:HELPINGHAND,:FEINTATTACK,:BRINE,:AQUARING].freeze
  SPIDER=[:INFESTATION,:SPIDERWEB,:BUGBITE,:BUBBLEBEAM].freeze
  ROSTERS={
    second:[:WISHIWASHI,17,:SCHOOLING,WISH,nil],
    third:[:WISHIWASHI,18,:SCHOOLING,WISH,nil],
    optional_second:[:DEWPIDER,17,:WATERBUBBLE,SPIDER,nil],
    optional_third:[:DEWPIDER,18,:WATERBUBBLE,SPIDER,nil],
    totem:[:ARAQUANID,20,:WATERBUBBLE,[:LEECHLIFE,:BUBBLE,:BITE,:AURORABEAM],:WACANBERRY]
  }.freeze
  ALLIES=[
    {species: :DEWPIDER,level:18,ability: :WATERBUBBLE,moves:[:STICKYWEB,:RAINDANCE,:BUGBITE,:BUBBLE]},
    {species: :MASQUERAIN,level:18,ability: :INTIMIDATE,moves:[:SCARYFACE,:STUNSPORE,:TAILWIND,:BUGBITE]}
  ].freeze

  class << self
    attr_reader :outcome,:battle,:key
    def active?; !!@seed; end
    def state
      return nil unless P.state==:lapras
      row=$PokemonGlobal.instance_variable_get(FIELD)
      row=[] if row.nil?
      return nil unless row.is_a?(Array) && row.uniq==row && (row-ACTORS.keys).empty? &&
        (!row.include?(:third) || row.include?(:second)) &&
        (!row.include?(:totem) || row.include?(:third))
      flags=ACTORS.select { |_,tuple| $game_self_switches[[MAP,tuple.first,"A"]]==true }.keys
      row.dup.freeze if row.sort==flags.sort
    end

    def event(id,tile,stand,dir,name); X.actor(MAP,[58,48],id,tile,stand,dir,name); end

    def passage?(key)
      row=state
      return false unless row && row.include?(:third) && !$PokemonGlobal.surfing && P::R.ready?
      id,tile,stand,dir,name,args=GATES.fetch(key)
      e=event(id,tile,stand,dir,name)
      !!(e && e.character_name.empty? && e.opacity==0 &&
        L.exact_commands?(e.list,[111,201,412,0],[[12,"BlueAlolaV01BrookletTrial.#{key}?"],args,[],[]]))
    end
    def into_den?; passage?(:into_den); end
    def out_den?; passage?(:out_den); end

    def launch_den
      @outcome=:blocked
      row=state
      return @outcome unless row && row.include?(:third) && !$PokemonGlobal.surfing && !$PokemonGlobal.diving
      e=event(12,[18,41],[19,41],4,"Alola V01: Lapras no lago do Totem")
      return @outcome unless e && e.character_name.empty? &&
        L.exact_commands?(e.list,[355,0],[["BlueAlolaV01BrookletTrial.launch_den"],[]]) &&
        $game_player.pbFacingTerrainTag.can_surf_freely
      pbStartSurfing
      @outcome=$PokemonGlobal.surfing ? :paddling : :blocked
    end

    def second; @outcome=play(:second); end
    def third; @outcome=play(:third); end
    def optional_second; @outcome=play(:optional_second); end
    def optional_third; @outcome=play(:optional_third); end
    def totem; @outcome=play(:totem); end
    def reward; @outcome=claim; end

    def trial_complete?
      row=state
      row && row.include?(:totem) && $PokemonGlobal.instance_variable_get(GIFT)==[CRYSTAL,ROD,BALL,10]
    end

    def claim
      row=state
      return :unavailable unless row && row.include?(:totem) && !$PokemonGlobal.surfing &&
        event(14,[21,41],[20,41],6,"Alola V01: Lana após o Totem")&.character_name=="NPC_USUM_Lana"
      return :already_granted if trial_complete?
      return :missing_catalog unless [CRYSTAL,ROD,BALL].all? { |i| GameData::Item.exists?(i) } &&
        GameData::Item.get(CRYSTAL).has_flag?("ZCrystal")
      bag=INV.inventory
      gifts={BALL=>10}
      gifts[CRYSTAL]=1 if bag.fetch(CRYSTAL,0)==0
      gifts[ROD]=1 if bag.fetch(ROD,0)==0
      unless gifts.all? { |i,n| $bag.can_add?(i,n) }
        pbMessage("Lana: Abra espaço na bolsa e fale comigo novamente.")
        return :bag_full
      end
      target=bag.merge(gifts) { |_item,current,delta| current+delta }
      unless gifts.all? { |i,n| $bag.add(i,n) } && INV.inventory==target
        after=INV.inventory
        gifts.each_key do |i|
          delta=after.fetch(i,0)-bag.fetch(i,0)
          $bag.remove(i,delta) if delta>0
        end
        A.need(INV.inventory==bag,"Lana reward rollback failed")
        pbMessage("Lana: Abra espaço na bolsa e fale comigo novamente.")
        return :bag_full
      end
      $PokemonGlobal.instance_variable_set(GIFT,[CRYSTAL,ROD,BALL,10].freeze)
      pbMessage("Lana: Sua prova terminou! Este Waterium Z ativa Hydro Vortex com o golpe do tipo Água certo.")
      pbMessage("Lana: Aqui estão a vara de pesca e 10 Dive Balls. A próxima prova é a de Kiawe, no Parque Vulcânico Wela.")
      :granted
    end

    def owns?(key)
      id,tile,stand,dir,name,graphic=ACTORS.fetch(key)
      e=event(id,tile,stand,dir,name)
      e && e.character_name==graphic && $PokemonGlobal.surfing &&
        L.exact_commands?(e.list,[355,0],[["BlueAlolaV01BrookletTrial.#{key}"],[]])
    end

    def catalog?(sp,ab,moves,item=nil)
      GameData::Species.exists?(sp) && GameData::Ability.exists?(ab) &&
        moves.all? { |m| GameData::Move.exists?(m) } && (!item || GameData::Item.exists?(item))
    end

    def play(key)
      armed=false
      row=state
      return :unavailable unless row && P::R.ready? && owns?(key) && !row.include?(key) &&
        !active? && !$DEBUG && $player.able_party.any? && $game_temp.battle_rules.empty? &&
        !BattleCreationHelperMethods.skip_battle?
      return :out_of_order if ([:third,:optional_third].include?(key) && !row.include?(:second)) ||
        (key==:totem && !row.include?(:third))
      spec,level,ability,moves,item=ROSTERS.fetch(key)
      return :missing_catalog unless catalog?(spec,ability,moves,item) &&
        (key!=:totem || ALLIES.all? { |a| catalog?(a[:species],a[:ability],a[:moves]) })
      origin=$PokemonGlobal
      @seed=Pokemon.new(spec,level)
      armed=true
      @seed.gender=0 unless spec==:DEWPIDER
      @seed.ability=ability
      @seed.item=item
      @seed.moves=moves.map { |v| Pokemon::Move.new(v) }
      @key=key
      @joins=[]
      sc=BattleCreationHelperMethods.singleton_class
      sc.prepend(SceneHook) unless sc.ancestors.include?(SceneHook)
      EventHandlers.add(:on_end_battle,END_HOOK,proc { |decision,can_lose| @after=[decision,can_lose] })
      setBattleRule("single","canlose","cannotrun","outcomevar",-1)
      if key==:totem
        setBattleRule("weather",:Rain,"sosbattle","totembattle",[:SPEED,1],
                      "setsospokemon",ALLIES[0],"addsospokemon",ALLIES[1])
      elsif [:second,:third].include?(key)
        setBattleRule("sosbattle","setsospokemon",{species: :WISHIWASHI,level:level,ability: :SCHOOLING,moves:WISH})
      else
        setBattleRule("nososbattle")
      end
      result=WildBattle.start_core(@seed)
      A.need(@battle && @engaged.equal?(@battle) && @after==[result,true] && @decision==result &&
        origin.equal?($PokemonGlobal) && owns?(key) && state==row && !$game_temp.player_transferring,
        "Brooklet fight did not preserve native battle and event ownership")
      return :retry if result==2
      A.need(result==1 && @seed.fainted? && @battle.pbParty(1).compact.all?(&:fainted?),
        "Brooklet progressed without defeating the scripted wild battle")
      origin.instance_variable_set(FIELD,(row+[key]).freeze)
      $game_self_switches[[MAP,ACTORS.fetch(key).first,"A"]]=true
      $game_map.need_refresh=true
      if key==:third
        $game_screen.weather(:Rain,5,30)
        pbMessage("A chuva começou. A passagem da capitã para a área do Totem está aberta.")
      elsif key==:totem
        $game_screen.weather(:None,0,30)
      end
      :won
    ensure
      if armed
        EventHandlers.remove(:on_end_battle,END_HOOK)
        $game_temp.clear_battle_rules
        @seed=@key=@battle=@engaged=@decision=@after=@joins=nil
      end
    end

    def keep_fixed?(battle,args)
      return false unless active? && owns?(@key) && (args[4].nil? || Array(args[4]).empty?) &&
        args[2].is_a?(Array) && args[2].one? && args[2].first.equal?(@seed)
      A.need(!@battle,"Brooklet initialized battle twice")
      @battle=battle
      true
    end

    def started(b)
      p=b.pbParty(1).compact
      mon=p.first
      @battle=b if !@battle && !BlueCampaign.active? && mon.equal?(@seed)
      A.need(active? && @battle.equal?(b) && @engaged.nil? && b.wildBattle? &&
        p.one? && mon.personalID==@seed.personalID,"wrong Brooklet battle")
      sp,lv,ab,moves,item=ROSTERS.fetch(@key)
      A.need([mon.species,mon.level,mon.ability_id,mon.moves.map(&:id),mon.item_id]==[sp,lv,ab,moves,item],
        "Brooklet USUM roster differs")
      b.disablePokeBalls=true
      A.need(!b.canRun,"Brooklet trial can be fled")
      @engaged=b
    end

    def joined(b,index)
      A.need(@engaged.equal?(b),"Brooklet observed an unrelated ally")
      ally=b.battlers[index]
      allowed=@key==:totem ? ALLIES.map { |h| h[:species] } : [:WISHIWASHI]
      A.need(allowed.include?(ally.species),"wrong Brooklet SOS species")
      @joins<<ally.species
      b.sosBattle=false if @key==:totem && @joins.include?(:MASQUERAIN)
    end

    def ended(b,result)
      A.need(@engaged.equal?(b) && @decision.nil? && result==b.decision,"unowned Brooklet result")
      @decision=result
    end
  end

  module Witness
    def pbStartBattle(b)
      BlueAlolaV01BrookletTrial.started(b)
      super
    end
    def pbSOSJoin(index)
      BlueAlolaV01BrookletTrial.joined(@battle,index)
      super
    end
    def pbEndBattle(result)
      BlueAlolaV01BrookletTrial.ended(@battle,result)
      super
    end
  end

  module SceneHook
    def create_battle_scene
      scene=super
      scene.extend(Witness) if BlueAlolaV01BrookletTrial.active?
      scene
    end
  end
end
