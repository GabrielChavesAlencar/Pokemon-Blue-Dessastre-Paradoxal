# Owned native battles for new Paldea gyms. No shared content is edited during a fight.
module PaldeaGymBattleKit
  module AceTeraOnly
    def pbRegisterEnemySpecialAction(index)
      result=super
      ace=PaldeaGymBattleKit.active_ace
      return result unless ace && index.odd?
      actor=@battle.battlers[index]
      if actor && actor.species==ace[0] && actor.tera_type==ace[1]
        if @battle.pbCanTerastallize?(index) && !@battle.pbRegisteredTerastallize?(index)
          @battle.pbRegisterTerastallize(index)
        end
      elsif @battle.pbRegisteredTerastallize?(index)
        @battle.pbUnregisterTerastallize(index)
      end
      result
    end
  end

  module OwnedTypes
    def types
      PaldeaGymBattleKit.battle_types_for(self) || super
    end
  end

  # The typed object is a specific temporary enemy, not species-wide or Pokemon save data.
  def self.battle_types_for(pokemon)
    types=@profile && @profile[pokemon]
    types&.dup
  end

  def self.with_owned_types(owned)
    prior=@profile
    @profile={}.compare_by_identity
    owned.each { |pokemon,types| @profile[pokemon]=types.dup.freeze }
    yield
  ensure
    @profile=prior
  end

  def self.active_ace
    @active_ace
  end

  def self.register(type,flag,title,gender)
    existing=GameData::TrainerType.try_get(type)
    return existing.flags.include?(flag) if existing
    identity=type.to_s
    return false unless pbResolveBitmap("Graphics/Trainers/#{identity}") &&
                        pbResolveBitmap("Graphics/Characters/trainer_#{identity}")
    GameData::TrainerType.register({id:type,real_name:title,gender:gender,
      base_money:1,skill_level:100,flags:[flag]})
    true
  end

  def self.battle(type,name,team,types:{})
    return nil if @in_match || BattleCreationHelperMethods.skip_battle? || !$game_temp.battle_rules.empty?
    return nil unless GameData::TrainerType.exists?(type)
    return nil unless team.count { |row| row[5] }<=1
    tera=team.find { |row| row[5] }
    if tera
      return nil unless GameData::Item.exists?(:TERAORB) &&
        Battle::AI.method_defined?(:pbRegisterEnemySpecialAction) &&
        Battle.method_defined?(:pbCanTerastallize?)
    end
    party=team.map do |species,level,ability,moves,gender,tera_type|
      return nil unless GameData::Species.exists?(species) &&
        (!ability || GameData::Ability.exists?(ability)) &&
        (!moves || moves.all? { |id| GameData::Move.exists?(id) })
      out={species:species,level:level,gender:gender,no_tera:!tera_type,tera_type:tera_type}
      out[:moves]=moves.dup if moves
      out
    end
    trainer=GameData::Trainer.new({id:[type,name,0],trainer_type:type,real_name:name,version:0,
                     items:tera ? [:TERAORB] : [],pokemon:party}).to_trainer
    return nil unless trainer.party.length==team.length
    team.zip(trainer.party).each do |(species,level,ability,moves,gender,tera_type),foe|
      return nil unless foe.species==species && foe.level==level && foe.gender==gender
      foe.ability=ability if ability
      return nil if ability && foe.ability_id!=ability
      return nil if moves && foe.moves.map(&:id)!=moves
      return nil if tera_type && foe.tera_type!=tera_type
    end
    if tera && !Battle::AI.ancestors.include?(AceTeraOnly)
      Battle::AI.prepend(AceTeraOnly)
    end
    return nil unless types.keys.all? { |i| i.is_a?(Integer) && i>=0 && i<trainer.party.length }
    if !types.empty? && !Pokemon.ancestors.include?(OwnedTypes)
      Pokemon.prepend(OwnedTypes)
    end
    qualified=types.map { |index,profile| [trainer.party[index],profile] }
    begin
      @in_match=true
      @active_ace=tera ? [tera[0],tera[5]].freeze : nil
      %w[single canLose cannotRun noPartner noMoney].each { |rule| setBattleRule(rule) }
      setBattleRule("outcomeVar",0)
      with_owned_types(qualified) { TrainerBattle.start_core(trainer) }
    ensure
      @active_ace=nil
      @in_match=false
      $game_temp.clear_battle_rules
    end
  end

  def self.machine(id,flag,number,move)
    item=GameData::Item.try_get(id)
    return item.is_TM? && item.move==move && item.has_flag?(flag) if item
    donor=GameData::Item.try_get(:TM021)
    return false unless donor && donor.is_machine? && GameData::Move.exists?(move)
    GameData::Item.register({id:id,real_name:number,real_name_plural:number,
      real_description:"Ensina o golpe #{GameData::Move.get(move).name}.",move:move,
      pocket:donor.pocket,field_use:3,price:0,sell_price:0,consumable:false,flags:[flag]})
    item=GameData::Item.try_get(id)
    item && item.is_TM? && item.move==move && item.has_flag?(flag)
  end
end

# Story contract only. No map, runtime event or saved progress is written here.
module PaldeaAreaZeroStoryGate
  H=PaldeaTreasureHunt
  A=H::A
  ARCS={
    victory_road:"paldea.story.victory.nemona_final.v1",
    path_of_legends:"paldea.story.legends.arven_final.v1",
    starfall_street:"paldea.story.starfall.penny_final.v1",
  }.freeze
  STATIONS=(1..4).map { |n| "paldea.story.area_zero.station_#{n}.v1".freeze }.freeze
  AI_CLEARED="paldea.story.area_zero.professor_won.v1".freeze
  PROTOCOL_CLEARED="paldea.story.area_zero.protocol_won.v1".freeze
  TEAM={
    Scarlet:{professor: :SADA,guardian: :KORAIDON}.freeze,
    Violet:{professor: :TURO,guardian: :MIRAIDON}.freeze,
  }.freeze

  def self.available?(global)
    H.briefed?(global) && ARCS.values.all? { |k| A.current_state(global)[k]==true }
  end

  def self.station_allowed?(global,n)
    return false unless available?(global) && n.is_a?(Integer) && n.between?(1,4)
    state=A.current_state(global)
    STATIONS.first(n-1).all? { |key| state[key]==true }
  end

  def self.lab_allowed?(global)
    available?(global) && STATIONS.all? { |k| A.current_state(global)[k]==true }
  end

  def self.guardian_allowed?(global,edition)
    expected=TEAM[edition]
    !!(expected && lab_allowed?(global) &&
       A.current_state(global)[AI_CLEARED]==expected[:professor])
  end

  def self.credits_allowed?(global,edition)
    guardian_allowed?(global,edition) &&
      A.current_state(global)[PROTOCOL_CLEARED]==TEAM.fetch(edition)[:guardian]
  end
end

# frozen_string_literal: true
# Owned Path of Legends actors. Stage compiler supplies the exact physical event
# identities. No badge, warp, item or save flag is initialized on script load.
module PaldeaLegendsTrail
  H = PaldeaTreasureHunt
  A = H::A
  F = H::F
  OWNER = { sky: 8018, steel: 8023, dragon: 8036, finale: 8030, lighthouse: 8028 }.freeze
  PHASES = {
    sky: %i[first rematch meal].freeze,
    steel: %i[trace1 trace2 first trace3 trace4 rematch meal].freeze,
    dragon: %i[bait first rematch tatsugiri meal].freeze
  }.freeze
  KEYS = {
    sky: "paldea.path_of_legends.bombirdier.v1",
    steel: "paldea.path_of_legends.orthworm.v1",
    dragon: "paldea.path_of_legends.false_dragon.v1"
  }.freeze
  LAB = "paldea.path_of_legends.arven_lab.v1"
  FINAL = "paldea.story.legends.arven_final.v1"
  TITAN_ROWS = {
    sky: [:BOMBIRDIER,20,:ROCKYPAYLOAD,%i[ROCKTHROW WINGATTACK PLUCK].freeze,1,nil].freeze,
    steel: [:ORTHWORM,29,:EARTHEATER,%i[IRONTAIL HEADBUTT WRAP].freeze,0,nil].freeze,
    dragon: [:DONDOZO,56,:OBLIVIOUS,%i[AQUATAIL BODYSLAM KNOCKOFF].freeze,0,nil].freeze,
    tatsugiri: [:TATSUGIRI,57,:COMMANDER,%i[MUDDYWATER ICYWIND TAUNT].freeze,0,nil].freeze,
  }.freeze
  PARTNERS = {
    sky: [:NACLI,19,:PURIFYINGSALT,%i[HEADBUTT ROCKPOLISH SMACKDOWN ROCKTHROW].freeze,0,nil].freeze,
    steel: [:TOEDSCOOL,28,:MYCELIUMMIGHT,%i[GRASSKNOT HEX SUPERSONIC SCREECH].freeze,1,nil].freeze,
    dragon: [:GREEDENT,55,:CHEEKPOUCH,%i[BODYSLAM BULLETSEED TAILWHIP TAKEDOWN].freeze,0,nil].freeze,
  }.freeze
  TYPES = {
    BOMBIRDIER: %i[FLYING DARK].freeze, ORTHWORM: [:STEEL].freeze,
    DONDOZO: [:WATER].freeze, TATSUGIRI: %i[DRAGON WATER].freeze,
    NACLI: [:ROCK].freeze, TOEDSCOOL: %i[GROUND GRASS].freeze, GREEDENT: [:NORMAL].freeze
  }.freeze
  TEAM = [
    [:GREEDENT,58,:CHEEKPOUCH,%i[BULLETSEED BODYSLAM PSYCHICFANGS EARTHQUAKE].freeze,0,nil].freeze,
    [:CLOYSTER,59,:SKILLLINK,%i[ROCKBLAST ICICLESPEAR LIQUIDATION LIGHTSCREEN].freeze,0,nil].freeze,
    [:SCOVILLAIN,60,:CHLOROPHYLL,%i[FIREBLAST ENERGYBALL ZENHEADBUTT CRUNCH].freeze,1,nil].freeze,
    [:TOEDSCRUEL,61,:MYCELIUMMIGHT,%i[POWERWHIP EARTHPOWER SPORE SLUDGEBOMB].freeze,1,nil].freeze,
    [:GARGANACL,62,:PURIFYINGSALT,%i[STONEEDGE EARTHQUAKE BODYPRESS STEALTHROCK].freeze,0,nil].freeze,
    [:MABOSSTIFF,63,:INTIMIDATE,%i[CRUNCH PSYCHICFANGS FIREFANG PLAYROUGH].freeze,0,:DARK].freeze,
  ].freeze
  TEAM_TYPES = {0=>[:NORMAL].freeze, 1=>%i[WATER ICE].freeze, 2=>%i[GRASS FIRE].freeze,
                3=>%i[GROUND GRASS].freeze, 4=>[:ROCK].freeze, 5=>[:DARK].freeze}.freeze
  HERBS = { sky:"Amarga", steel:"Salgada", dragon:"Picante" }.freeze
  HINTS = {
    bait:"Um Tatsugiri chama do meio do lago. Dondozo salta e o engole!",
    trace1:"O solo treme. Orthworm desaparece por um túnel.",
    trace2:"A vibração reaparece adiante. Siga as marcas da escavação.",
    trace3:"Orthworm abriu outra passagem depois de recuar.",
    trace4:"Arven: O rastro chega à entrada da câmara. Vamos juntos.",
  }.freeze
  FIGHT_STEPS = %i[first rematch tatsugiri].freeze
  EXTRA = {enter: :lighthouse, leave: :finale, lab: :finale, duel: :lighthouse, coast_launch: :dragon, island_launch: :dragon}.freeze

  def self.bind!(rows)
    raise ArgumentError, "Legends actor binding already loaded" if @bindings
    owned = {}
    footprints = {}
    rows.each do |quest, step, map_id, id, name, x, y, sx, sy|
      accepted = if PHASES.key?(quest)
        PHASES[quest].include?(step) || %i[den_in den_out].include?(step) || (quest==:dragon && %i[coast_launch island_launch].include?(step))
      else
        quest==:story && %i[enter leave lab duel].include?(step)
      end
      wanted = OWNER[quest] || OWNER[EXTRA[step]]
      raise ArgumentError, "Unowned Legends actor" unless accepted && map_id==wanted &&
        id.is_a?(Integer) && id.positive? && [x,y,sx,sy].all? { |n| n.is_a?(Integer) && n>=0 } &&
        name.is_a?(String) && name.start_with?("Paldea: Legends ") &&
        (x-sx).abs+(y-sy).abs==1
      key=[quest,step]
      raise ArgumentError, "Duplicate Legends actor" if owned.key?(key) || footprints[[map_id,x,y]] ||
        owned.values.any? { |r| r[0,2]==[map_id,id] }
      footprints[[map_id,x,y]]=true
      owned[key]=[map_id,id,name.dup.freeze,x,y,sx,sy].freeze
    end
    expected=PHASES.flat_map { |q,p| (p+%i[den_in den_out]).map { |k| [q,k] } }+
             [[:dragon,:coast_launch],[:dragon,:island_launch]]+%i[enter leave lab duel].map { |k| [:story,k] }
    raise ArgumentError, "Incomplete Legends binding" unless owned.keys.sort==expected.sort
    @bindings=owned.freeze
  end

  def self.owner?(quest, step, map, event, id, hero)
    row=@bindings && @bindings[[quest,step]]
    return false unless row && map && event && hero
    mid,eid,name,x,y,sx,sy=row
    map.map_id==mid && id==eid && F.owner?(map,event,id,name) &&
      [event.x,event.y]==[x,y] && [hero.x,hero.y]==[sx,sy] &&
      { [0,1]=>2,[-1,0]=>4,[1,0]=>6,[0,-1]=>8 }[[x-sx,y-sy]]==hero.direction
  end

  def self.edition(global)
    PaldeaKlawfNative.edition(global)
  end

  def self.cursor(global,quest)
    raw=A.current_state(global)[KEYS.fetch(quest)]
    return 0 if raw.nil?
    raise ArgumentError,"Unrecognized Legends phase" unless raw.is_a?(Integer) && raw.between?(1,PHASES.fetch(quest).length)
    raw
  end

  def self.titan_receipt?(global,quest)
    H.briefed?(global) && cursor(global,quest)==PHASES.fetch(quest).length
  end

  def self.swim_receipt?(global)
    titan_receipt?(global,:sky)
  end

  def self.ready?(global)
    H.briefed?(global) &&
      PaldeaKlawfTrial.dash_unlocked?(global) && PaldeaAsadoTitan.glide_receipt?(global) &&
      PHASES.keys.all? { |quest| titan_receipt?(global,quest) } &&
      %i[Scarlet Violet].include?(edition(global))
  end

  def self.active_step?(global,quest,step)
    return false unless H.briefed?(global) && %i[Scarlet Violet].include?(edition(global))
    return false if quest==:dragon && !swim_receipt?(global)
    PHASES.fetch(quest)[cursor(global,quest)]==step
  end

  def self.gate_owned(quest, step, map:,event:,id:,hero:,global:)
    return false unless owner?(quest,step,map,event,id,hero)
    return true if step==:den_out
    return PaldeaIntegrated.approved?(8028) if quest==:story && step==:leave
    return PaldeaIntegrated.approved?(8030) && ready?(global) if quest==:story && step==:enter
    quest!=:story && step==:den_in && H.briefed?(global) &&
      cursor(global,quest)>=PHASES.fetch(quest).index(:meal)
  end

  def self.run(quest:,step:,global:,map:,event:,id:,hero:,battle:,feed:,narrate:,heal:)
    return :wrong_owner unless PHASES.key?(quest) && owner?(quest,step,map,event,id,hero)
    return :phase_locked unless active_step?(global,quest,step)
    return :busy if @working
    @working=true
    begin
      before=A.current_state(global)
      next_index=cursor(global,quest)+1
      if FIGHT_STEPS.include?(step)
        result=battle.call(quest,step)
        return :state_changed unless A.current_state(global)==before
        if result==2
          heal.call
          return :lost_retry
        end
        return :unfinished unless result==1
      elsif step==:meal
        return :unfinished unless feed.call(quest,edition(global))==true
      else
        return :unfinished unless narrate.call(HINTS.fetch(step))==true
      end
      return :state_changed unless A.current_state(global)==before && $game_map.equal?(map) &&
        owner?(quest,step,map,event,id,hero)
      global.instance_variable_set(A::STORE,before.merge(KEYS.fetch(quest)=>next_index).freeze)
      step==:meal ? :titan_complete : :advanced
    ensure
      @working=false
    end
  end

  def self.lab_visit(global:,map:,event:,id:,hero:,scene:)
    return :wrong_owner unless owner?(:story,:lab,map,event,id,hero)
    return :titans_missing unless ready?(global)
    before=A.current_state(global)
    chosen=edition(global).to_s
    return :already_seen if before[LAB]==chosen
    return :bad_lab unless before[LAB].nil?
    return :busy if @working
    @working=true
    begin
      return :unfinished unless scene.call(chosen)==true && A.current_state(global)==before &&
        $PokemonGlobal.equal?(global) && $game_map.equal?(map) && $game_player.equal?(hero) &&
        !$game_temp.player_transferring && edition(global).to_s==chosen &&
        owner?(:story,:lab,map,event,id,hero)
      global.instance_variable_set(A::STORE,before.merge(LAB=>chosen).freeze)
      :lab_seen
    ensure
      @working=false
    end
  end

  def self.finale(global:,map:,event:,id:,hero:,player:,battle:,scene:,heal:)
    return :wrong_owner unless owner?(:story,:duel,map,event,id,hero)
    return :titans_missing unless ready?(global)
    before=A.current_state(global)
    return :lab_required unless before[LAB]==edition(global).to_s
    return :already_won if before[FINAL]==true
    return :busy if @working
    @working=true
    begin
      outcome=battle.call(TEAM)
      return :state_changed unless A.current_state(global)==before
      if outcome==2
        heal.call
        return :lost_retry
      end
      return :unfinished unless outcome==1 && scene.call==true
      return :state_changed unless A.current_state(global)==before && $game_map.equal?(map) &&
        owner?(:story,:duel,map,event,id,hero)
      cash=player.money
      begin
        player.money=cash+12_600
        global.instance_variable_set(A::STORE,before.merge(FINAL=>true).freeze)
      rescue StandardError
        player.money=cash
        return :payout_failed
      end
      :final_won
    ensure
      @working=false
    end
  end

  module Retreat
    def pbJudge
      super
      return unless @decision==0
      team=pbParty(1).compact
      return unless team.length==1 && PaldeaLegendsTrail.retreating?(team[0])
      foe=team[0]
      @decision=1 if foe.hp>0 && foe.hp*10<=foe.totalhp
    end
  end

  def self.retreating?(foe)
    @battle_step==:first && @titan.equal?(foe)
  end

  def self.build(row, form=nil)
    species,level,ability,moves,gender,=row
    return nil unless GameData::Species.exists?(species) && GameData::Ability.exists?(ability) &&
      moves.all? { |move| GameData::Move.exists?(move) }
    p=Pokemon.new(species,level)
    p.form=form unless form.nil?
    p.ability=ability
    p.gender=gender
    p.moves.clear
    moves.each { |move| p.learn_move(move) }
    return nil unless p.species==species && p.ability_id==ability && p.moves.map(&:id)==moves &&
      (form.nil? || p.form==form)
    p
  end

  def self.register_arven
    PaldeaOpeningLighthouse.register_arven(GameData::TrainerType,->(k) {
      pbResolveBitmap("Graphics/Trainers/#{k}") && pbResolveBitmap("Graphics/Characters/trainer_#{k}") })
  end

  def self.paired_partner(quest)
    return nil unless register_arven && GameData::TrainerType.back_sprite_filename(PaldeaOpeningArven::TYPE)
    p=build(PARTNERS.fetch(quest))
    return nil unless p
    npc=NPCTrainer.new("Arven",PaldeaOpeningArven::TYPE)
    npc.party=[p]
    p.owner=Pokemon::Owner.new_from_trainer(npc)
    [PaldeaOpeningArven::TYPE,"Arven",npc.id,npc.party]
  end

  def self.native_titan(quest,step)
    return nil unless $game_map&.map_id==OWNER[quest] && active_step?($PokemonGlobal,quest,step)
    return nil if BattleCreationHelperMethods.skip_battle? || !$game_temp.battle_rules.empty? ||
      $PokemonGlobal.partner || @titan
    row=TITAN_ROWS.fetch(step==:tatsugiri ? :tatsugiri : quest)
    # The Titan Curly Form uses form 0 in Essentials. Reject a custom mapping that disagrees.
    titan=build(row,step==:tatsugiri ? 0 : nil)
    return nil unless titan
    partner=step==:rematch ? paired_partner(quest) : nil
    return nil if step==:rematch && !partner
    # Store scaling only on this ephemeral, non-catchable opponent instance.
    if step!=:first
      hp=titan.totalhp*(quest==:dragon && step==:tatsugiri ? 1 : 2)
      titan.instance_variable_set(:@totalhp,hp)
      titan.hp=hp
      return nil unless titan.totalhp==hp && titan.hp==hp
    end
    Battle.prepend(Retreat) unless Battle.ancestors.include?(Retreat)
    kit=PaldeaGymBattleKit
    Pokemon.prepend(kit::OwnedTypes) unless Pokemon.ancestors.include?(kit::OwnedTypes)
    owned=[[titan,TYPES.fetch(row[0])]]
    owned << [partner[3].first,TYPES.fetch(PARTNERS.fetch(quest)[0])] if partner
    begin
      @titan=titan
      @battle_step=step
      $PokemonGlobal.partner=partner if partner
      setBattleRule(partner ? "2v1" : "single")
      %w[canLose cannotRun disablePokeBalls].each { |rule| setBattleRule(rule) }
      setBattleRule("outcomeVar",0)
      kit.with_owned_types(owned) { MapIDPaldeaTitan.start(titan) }
    ensure
      @titan=nil
      @battle_step=nil
      $PokemonGlobal.partner=nil if partner && $PokemonGlobal.partner.equal?(partner)
      $game_temp.clear_battle_rules
    end
  end

  def self.native_finale(team)
    return nil unless team.equal?(TEAM) && ready?($PokemonGlobal) && register_arven
    PaldeaGymBattleKit.battle(PaldeaOpeningArven::TYPE,"Arven",team,types:TEAM_TYPES)
  end

  def self.guard?(quest,step,id,event)
    open=gate_owned(quest,step,map:$game_map,event:event,id:id,hero:$game_player,global:$PokemonGlobal)
    pbMessage("Ainda falta concluir esta parte do Caminho das Lendas.") if !open &&
      owner?(quest,step,$game_map,event,id,$game_player)
    open
  end

  def self.swim(id,event,key,expected_x,expected_y)
    return false unless %i[coast_launch island_launch].include?(key) && owner?(:dragon,key,$game_map,event,id,$game_player)
    unless swim_receipt?($PokemonGlobal)
      pbMessage("Seu parceiro ainda não consegue atravessar este lago.")
      return false
    end
    return false if $PokemonGlobal.surfing || !$game_player.can_ride_vehicle_with_follower? ||
      $game_map.metadata&.always_bicycle || !$game_player.pbFacingTerrainTag.can_surf_freely
    return false unless $map_factory.getFacingCoords($game_player.x,$game_player.y,$game_player.direction)==
      [expected_x,expected_y]
    pbStartSurfing
    true
  end

  def self.action(quest,step,id,event)
    if quest==:story
      context={global:$PokemonGlobal,map:$game_map,event:event,id:id,hero:$game_player}
      if step==:lab
        result=lab_visit(**context,scene:->(chosen) {
          professor=chosen=="Scarlet" ? "Sada" : "Turo"
          pbMessage("#{professor}: Arven, tragam o livro e venham à Área Zero. Não façam a viagem sozinhos.")
          true
        })
        pbMessage("Arven: Antes de partir, quero ver se estamos prontos. Vamos batalhar lá fora.") if result==:lab_seen
      elsif step==:duel
        result=finale(**context,player:$player,battle:method(:native_finale),heal:-> { $player.heal_party },scene:-> {
          pbMessage("Arven: Você venceu. Vamos chamar a Nemona e a Penny. Encontro vocês no Portão Zero.")
          true
        })
        case result
        when :titans_missing then pbMessage("Arven: Ainda faltam Ervas Místicas. Vamos terminar a busca antes do nosso duelo.")
        when :lab_required then pbMessage("Arven: Antes do duelo, vamos escutar a mensagem no laboratório do farol.")
        when :lost_retry then pbMessage("Arven: Recupere sua equipe e volte quando quiser tentar de novo.")
        when :already_won then pbMessage("Arven: Encontro você no Portão Zero.")
        end
      end
      return result
    end
    result=run(quest:quest,step:step,global:$PokemonGlobal,map:$game_map,event:event,id:id,hero:$game_player,
      battle:method(:native_titan),narrate:->(message) { pbMessage(message); true },
      heal:-> { $player.heal_party },feed:->(q,ver) {
        mount=ver==:Scarlet ? "Koraidon" : "Miraidon"
        next false unless pbConfirmMessage("Dividir o sanduíche de Erva Mística #{HERBS.fetch(q)} com #{mount}?")
        pbMessage("Arven prepara os sanduíches e oferece um pedaço a Mabosstiff.")
        true
      })
    if result==:advanced && step==:first
      pbMessage("O Titã recuou. Siga o rastro para encontrar Arven.")
    elsif result==:advanced && quest==:dragon && step==:rematch
      pbMessage("Dondozo caiu, mas o verdadeiro Titã ainda está aqui!")
    elsif result==:titan_complete && quest==:sky
      pbMessage("Seu parceiro já pode entrar na água no ponto demarcado do Lago Casseroya.")
    elsif result==:lost_retry
      pbMessage("Arven: Vamos nos recuperar e tentar mais uma vez.")
    elsif result==:phase_locked && owner?(quest,step,$game_map,event,id,$game_player)
      if titan_receipt?($PokemonGlobal,quest)
        pbMessage("A Erva Mística deste local já foi encontrada.")
      else
        pbMessage("Ainda não chegamos a esta parte da busca. Siga os rastros anteriores.")
      end
    end
    result
  end
end

PALDEA_ANDROID_LEGENDS_ACTORS=[
[:sky,:first,8018,3,"Paldea: Legends sky first [QA]",30,35,30,34],
[:sky,:rematch,8018,4,"Paldea: Legends sky rematch [QA]",22,27,22,26],
[:sky,:den_in,8018,5,"Paldea: Legends sky den_in [QA]",18,26,19,26],
[:sky,:meal,8018,6,"Paldea: Legends sky meal [QA]",129,13,129,14],
[:sky,:den_out,8018,7,"Paldea: Legends sky den_out [QA]",128,21,128,20],
[:steel,:den_in,8023,1,"Paldea: Legends steel den_in [QA]",66,25,65,25],
[:steel,:rematch,8023,2,"Paldea: Legends steel rematch [QA]",63,25,63,26],
[:steel,:trace4,8023,3,"Paldea: Legends steel trace4 [QA]",60,25,61,25],
[:steel,:trace3,8023,4,"Paldea: Legends steel trace3 [QA]",58,28,58,27],
[:steel,:first,8023,5,"Paldea: Legends steel first [QA]",56,29,56,28],
[:steel,:trace2,8023,6,"Paldea: Legends steel trace2 [QA]",52,32,51,32],
[:steel,:trace1,8023,7,"Paldea: Legends steel trace1 [QA]",48,36,48,35],
[:steel,:meal,8023,8,"Paldea: Legends steel meal [QA]",125,13,125,14],
[:steel,:den_out,8023,9,"Paldea: Legends steel den_out [QA]",124,21,124,20],
[:dragon,:bait,8036,1,"Paldea: Legends dragon bait [QA]",38,32,38,31],
[:dragon,:first,8036,2,"Paldea: Legends dragon first [QA]",39,30,38,30],
[:dragon,:rematch,8036,3,"Paldea: Legends dragon rematch [QA]",42,30,41,30],
[:dragon,:tatsugiri,8036,4,"Paldea: Legends dragon tatsugiri [QA]",41,31,40,31],
[:dragon,:den_in,8036,5,"Paldea: Legends dragon den_in [QA]",37,30,37,31],
[:dragon,:meal,8036,6,"Paldea: Legends dragon meal [QA]",101,13,101,14],
[:dragon,:den_out,8036,7,"Paldea: Legends dragon den_out [QA]",100,21,100,20],
[:dragon,:coast_launch,8036,8,"Paldea: Legends dragon coast_launch [QA]",51,46,51,47],
[:dragon,:island_launch,8036,9,"Paldea: Legends dragon island_launch [QA]",40,33,40,32],
[:story,:enter,8028,14,"Paldea: Legends story enter [QA]",22,9,23,9],
[:story,:leave,8030,1,"Paldea: Legends story leave [QA]",9,19,10,19],
[:story,:lab,8030,2,"Paldea: Legends story lab [QA]",13,17,12,17],
[:story,:duel,8028,15,"Paldea: Legends story duel [QA]",22,12,23,12]
].map(&:freeze).freeze

PaldeaLegendsTrail.bind!(PALDEA_ANDROID_LEGENDS_ACTORS)
