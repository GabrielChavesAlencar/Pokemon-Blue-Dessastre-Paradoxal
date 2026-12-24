# Área Zero Android: activate only in the existing disposable clone.
module PaldeaZeroCloneScopeQA
  CLONE="/storage/emulated/0/Download/BlueMapID-Paldea-OFFLINE-QA-westroad00a1".freeze
  PREFIX="Paldea02-20261219-8f61-".freeze

  def self.owned?
    defined?(BlueKalosAndroidBoot) && defined?(Paldea02::PREFIX) &&
      Paldea02::PREFIX==PREFIX && BlueKalosAndroidBoot.owned?.equal?(true) &&
      File.realpath(Dir.pwd)==File.realpath(CLONE)
  rescue StandardError
    false
  end
end

# Dormant QA-only adapter. Does not load a map, write a flag, or perform a transfer.
module PaldeaZeroManualDoorQA
  TARGETS={
    [8050,4]=>["Paldea: Zero Gate to West Three [QA]",23,24].freeze,
    [8051,3]=>["Paldea: Area Zero station_1_in [QA]",49,57].freeze,
    [8051,4]=>["Paldea: Area Zero station_2_in [QA]",48,56].freeze,
    [8051,5]=>["Paldea: Area Zero station_3_in [QA]",47,57].freeze,
    [8051,6]=>["Paldea: Area Zero station_4_in [QA]",47,55].freeze
  }.freeze
  DIR={2=>[0,1],4=>[-1,0],6=>[1,0],8=>[0,-1]}.freeze

  def self.event_at_front(player, triggers)
    return nil unless @admit && PaldeaZeroCloneScopeQA.owned? && triggers.is_a?(Array) && triggers.include?(0) &&
      player.equal?($game_player) && $game_map && $game_system &&
      !$game_system.map_interpreter.running? && !$game_temp.message_window_showing
    mid=$game_map.map_id
    return nil unless @admit.call(mid).equal?(true)
    step=DIR[player.direction]
    return nil unless step
    x=player.x+step[0]; y=player.y+step[1]
    TARGETS.each do |(map,id),(name,ex,ey)|
      next unless mid==map && x==ex && y==ey
      event=$game_map.events[id]
      return nil unless event && event.name==name &&
        event.x==ex && event.y==ey && event.trigger==0 &&
        event.character_name.empty? && event.over_trigger?
      return event
    end
    nil
  end

  module FrontAction
    def check_event_trigger_there(triggers)
      native=super
      return native if native
      event=PaldeaZeroManualDoorQA.event_at_front(self,triggers)
      if $game_map && $game_map.map_id==8051 && (self.x-49).abs+(self.y-57).abs <= 1
        PaldeaStationR9Diag.note("front fallback=#{event ? event.id : :none}")
      end
      return native unless event
      event.start
      true
    end
  end

  def self.bind!(approved_copy:, verified_area_zero:)
    return false unless approved_copy.equal?(true) && !@admit &&
      verified_area_zero.respond_to?(:call) && defined?(PaldeaAreaZeroPhysical) &&
      defined?(Game_Player) && Game_Player.method_defined?(:check_event_trigger_there) &&
      PaldeaZeroCloneScopeQA.owned?
    return false unless [8050,8051].all? { |mid| verified_area_zero.call(mid).equal?(true) }
    Game_Player.prepend(FrontAction)
    @admit=verified_area_zero
    true
  rescue StandardError, ScriptError
    false
  end
end

# Detached Android QA battle adapter. No activation, map changes, transfers or state writes.
module PaldeaStationR9Diag
  def self.note(tag)
    Paldea02.note("R9STATION " + tag.to_s) if defined?(Paldea02) && PaldeaZeroCloneScopeQA.owned?
  rescue StandardError
    nil
  end
  def self.unavailable(tag)
    note(tag)
    :unavailable
  end
  def self.refuse(tag)
    note(tag)
    false
  end
  def self.decision_zero(tag)
    note(tag)
    0
  end
end

module PaldeaZeroStationDuelsQA
  ALLIES={1=>"Nemona",2=>"Penny",3=>"Arven"}.freeze
  FOES={
    [1,:Scarlet]=>[:GLIMMORA,62,:TOXICDEBRIS,%i[SLUDGEWAVE ACIDARMOR POWERGEM ROCKSLIDE].freeze].freeze,
    [1,:Violet]=>[:GLIMMORA,62,:TOXICDEBRIS,%i[SLUDGEWAVE ACIDARMOR POWERGEM ROCKSLIDE].freeze].freeze,
    [2,:Scarlet]=>[:SCREAMTAIL,62,:PROTOSYNTHESIS,%i[PSYCHICFANGS HYPERVOICE PLAYROUGH REST].freeze].freeze,
    [2,:Violet]=>[:IRONBUNDLE,62,:QUARKDRIVE,%i[ICEBEAM FLIPTURN FREEZEDRY HELPINGHAND].freeze].freeze,
    [3,:Scarlet]=>[:GREATTUSK,62,:PROTOSYNTHESIS,%i[GIGAIMPACT EARTHQUAKE KNOCKOFF STOMPINGTANTRUM].freeze].freeze,
    [3,:Violet]=>[:IRONTREADS,62,:QUARKDRIVE,%i[HEAVYSLAM EARTHQUAKE KNOCKOFF STOMPINGTANTRUM].freeze].freeze
  }.freeze

  # The campaign wildcard scaler clones and rerolls wild foes in Battle#initialize.
  # Only this encounter's exact, signed opponent may pass through unchanged.
  def self.owns_authored_foe?(foe)
    target=Thread.current[:paldea_zero_target]
    witness=Thread.current[:paldea_zero_ally_witness]
    return false unless target && foe.equal?(target) && witness && @running &&
      PaldeaZeroCloneScopeQA.owned? && ($game_map && $game_map.map_id==8051) &&
      witness[:map].equal?($game_map) && witness[:world].equal?($PokemonGlobal) &&
      witness[:temp].equal?($game_temp) && $PokemonGlobal && $game_temp &&
      witness[:partner].equal?($PokemonGlobal.partner) &&
      $game_temp.battle_rules["size"]=="2v1"
    true
  end

  def self.play(station, edition, id, event, verified_route:, partner_for:)
    return PaldeaStationR9Diag.unavailable(:duel_owner) unless PaldeaZeroCloneScopeQA.owned? && !@running &&
      verified_route.respond_to?(:call) && partner_for.respond_to?(:call) &&
      defined?(PaldeaAreaZeroPhysical) && defined?(WildBattle)
    key=:"station_#{station}_in"
    player=$player
    character=$game_player
    world=$PokemonGlobal
    temp=$game_temp
    map=$game_map
    party=player&.party
    foe=FOES[[station,edition]]
    PaldeaStationR9Diag.note("duel ready foe=#{!!foe} able=#{!!(party && party.any?(&:able?))} partner=#{!!(world && world.partner)} battle=#{!!(temp && temp.in_battle)} transfer=#{!!(temp && temp.player_transferring)} rules_empty=#{!!(temp && temp.battle_rules.empty?)}")
    return PaldeaStationR9Diag.unavailable(:duel_preconditions) unless foe && party && party.any?(&:able?) && world && temp &&
      verified_route.call(8051).equal?(true) && map&.map_id==8051 &&
      !world.partner && !temp.in_battle && !temp.player_transferring &&
      temp.battle_rules.empty? && !Thread.current[:paldea_zero_target]
    row=PaldeaAreaZeroPhysical.owned(key,id,event,map,character)
    return :unavailable unless row && PaldeaAreaZeroPhysical.allowed?(key,row,world)
    ally=partner_for.call(station,edition)
    return PaldeaStationR9Diag.unavailable(:duel_partner) unless ally.is_a?(Array) && ally.length==4 &&
      ally[1]==ALLIES[station] && GameData::TrainerType.exists?(ally[0]) &&
      ally[2].is_a?(Integer) && ally[3].is_a?(Array) && !ally[3].empty? &&
      ally[3].all?{|p| p.is_a?(Pokemon) && !party.any?{|o|o.equal?(p)}} && ally[3].any?(&:able?)
    species,level,ability,moves=foe
    return PaldeaStationR9Diag.unavailable(:duel_foe_registry) unless GameData::Species.exists?(species) &&
      GameData::Ability.exists?(ability) && moves.all?{|m| GameData::Move.exists?(m)}
    mon=Pokemon.new(species,level)
    mon.shiny=false
    mon.ability=ability
    mon.moves.replace(moves.map{|m|Pokemon::Move.new(m)})
    PaldeaStationR9Diag.note("duel foe actual_ability=#{mon.ability_id} moves=#{mon.moves.map(&:id).join(",")}")
    return PaldeaStationR9Diag.unavailable(:duel_foe_materialization) unless mon.ability_id==ability && mon.moves.map(&:id)==moves &&
      !mon.shiny? && !BattleCreationHelperMethods.skip_battle?
    return :unavailable unless $player.equal?(player) && $game_player.equal?(character) &&
      $PokemonGlobal.equal?(world) && $game_temp.equal?(temp) && $game_map.equal?(map) &&
      !world.partner && !temp.in_battle && !temp.player_transferring && temp.battle_rules.empty?
    row=PaldeaAreaZeroPhysical.owned(key,id,event,map,character)
    return :unavailable unless row && PaldeaAreaZeroPhysical.allowed?(key,row,world)
    prior_target=Thread.current[:paldea_zero_target]
    prior_win=Thread.current[:paldea_zero_win]
    prior_witness=Thread.current[:paldea_zero_ally_witness]
    begin
      @running=true
      world.partner=ally
      %w[2v1 canLose cannotRun noMoney disablePokeBalls].each{|rule|setBattleRule(rule)}
      setBattleRule("outcomeVar",0)
      Thread.current[:paldea_zero_target]=mon
      Thread.current[:paldea_zero_win]=false
      Thread.current[:paldea_zero_ally_witness]={world:world, map:map, temp:temp,
        partner:ally, party:ally[3].dup.freeze}.freeze
      PaldeaStationR9Diag.note(:native_start)
      outcome=WildBattle.start_core(mon)
      PaldeaStationR9Diag.note("native_result=#{outcome} witnessed=#{!!Thread.current[:paldea_zero_win]}")
      outcome==1 && Thread.current[:paldea_zero_win] ? :won : (outcome==2 ? :lost : :unfinished)
    ensure
      world.partner=nil if world.partner.equal?(ally)
      temp.clear_battle_rules
      Thread.current[:paldea_zero_target]=prior_target
      Thread.current[:paldea_zero_win]=prior_win
      Thread.current[:paldea_zero_ally_witness]=prior_witness
      @running=false
    end
  end
end

module PaldeaIntegrated
  module Stations
    A=PaldeaAreaZeroStoryGate::A
    def self.key(n,edition)
      "paldea.zero.duel.#{edition}.#{n}.v1"
    end
    def self.won?(world,n,edition)
      return false unless world && [:Scarlet,:Violet].include?(edition)
      return PaldeaAreaZeroStoryGate.station_allowed?(world,4) if n==4
      PaldeaZeroStationDuelsQA::FOES.key?([n,edition]) &&
        A.current_state(world)[key(n,edition)]==true
    end
    # Only previously authored party data. No edits to the player's team.
    def self.partner(n,edition)
      return unless PaldeaLegendsTrail.edition($PokemonGlobal)==edition
      type,source=case n
      when 1 then [:PALDEAN_SV_NEMONA,PaldeaLeagueRosters::TEAMS[:nemona].first]
      when 2
        penny=PaldeaIdentidadesProgramadas.register(PaldeaIdentidadesProgramadas::FINALE.fetch(:penny))
        [penny,PaldeaStarfallBattles::PENNY.first]
      when 3
        return unless PaldeaLegendsTrail.register_arven
        [PaldeaOpeningArven::TYPE,PaldeaLegendsTrail::TEAM.last]
      end
      if n==1
        PaldeaStationR9Diag.note("partner station_id=#{GameData::TrainerType.exists?(:PALDEAN_SV_NEMONA)} league_id=#{GameData::TrainerType.exists?(:PALDEA_QA_LEAGUE_NEMONA)} source=#{!!source}")
      end
      return unless type && source && GameData::TrainerType.exists?(type)
      ally=NPCTrainer.new(PaldeaZeroStationDuelsQA::ALLIES.fetch(n),type)
      form=(n==1 ? 0 : nil) # The Sand Rush roster is Midday Lycanroc.
      mon=PaldeaLegendsTrail.build([*source.first(4),source[4].is_a?(Integer) ? source[4] : 0,nil],form)
      PaldeaStationR9Diag.note(mon ? "partner actual=#{mon.species} form=#{mon.form} ability=#{mon.ability_id} moves=#{mon.moves.map(&:id).join(",")}" : :partner_build_refused)
      return unless mon
      mon.owner=Pokemon::Owner.new_from_trainer(ally)
      [type,ally.name,ally.id,[mon]]
    end
    def self.play(n,id,event)
      world=$PokemonGlobal
      map=$game_map
      player=$game_player
      PaldeaStationR9Diag.note("station_play n=#{n}")
      return PaldeaStationR9Diag.refuse(:station_scope) unless PaldeaZeroCloneScopeQA.owned? && world && n.is_a?(Integer) && n.between?(1,3) &&
        PaldeaIntegrated.approved?(8051) &&
        PaldeaAreaZeroPhysical.owned(:"station_#{n}_in",id,event,map,player) &&
        PaldeaAreaZeroStoryGate.station_allowed?(world,n)
      edition=PaldeaLegendsTrail.edition(world)
      PaldeaStationR9Diag.note("edition=#{edition}")
      return PaldeaStationR9Diag.refuse(:edition_not_bound) unless PaldeaZeroStationDuelsQA::FOES.key?([n,edition])
      return true if won?(world,n,edition)
      before=A.current_state(world).dup
      outcome=PaldeaZeroStationDuelsQA.play(n,edition,id,event,
        verified_route:PaldeaIntegrated.method(:approved?),partner_for:method(:partner))
      unless outcome==:won
        pbMessage("A estação continua fechada. Você pode tentar o encontro de novo.") if outcome==:lost
        return false
      end
      return false unless $game_map.equal?(map) && $game_player.equal?(player) &&
        world.equal?($PokemonGlobal) && before==A.current_state(world) &&
        PaldeaLegendsTrail.edition(world)==edition &&
        PaldeaAreaZeroPhysical.owned(:"station_#{n}_in",id,event,map,player) &&
        PaldeaAreaZeroStoryGate.station_allowed?(world,n)
      world.instance_variable_set(A::STORE,before.merge(key(n,edition)=>true).freeze)
      true
    end
    def portal?(key,id,event)
      original=super
      PaldeaStationR9Diag.note("portal key=#{key} base=#{!!original}") if [:station_1_in,:station_2_in,:station_3_in].include?(key)
      return false unless original
      m=/\Astation_([1-3])_in\z/.match(key.to_s)
      return true unless m
      Stations.play(m[1].to_i,id,event)
    end
    def record_station(key,id,event,map,player,world)
      row=owned(key,id,event,map,player)
      return :wrong_panel unless row && row[5]==:station_terminal
      return :locked unless world && Stations.won?(world,row[6],PaldeaLegendsTrail.edition(world))
      super
    end
  end
  # A numeric return from skip_battle is insufficient, even if the engine returns 1.
  module BattleWitness
    def pbStartBattle(*args,&block)
      mon=Thread.current[:paldea_zero_target]
      return super unless mon
      # Only while the owned station scopes a fight: a different encounter
      # may neither run inside this scope nor produce a receipt.
      PaldeaStationR9Diag.note("witness side_sizes=#{pbSideSize(0)}x#{pbSideSize(1)}")
      return PaldeaStationR9Diag.decision_zero(:witness_foe) unless wildBattle? && pbParty(1).compact.length==1 &&
        pbParty(1).compact.first.equal?(mon)
      witness=Thread.current[:paldea_zero_ally_witness]
      return PaldeaStationR9Diag.decision_zero(:witness_ally) unless witness && witness[:world].equal?($PokemonGlobal) &&
        witness[:map].equal?($game_map) && witness[:temp].equal?($game_temp) &&
        witness[:partner].equal?($PokemonGlobal.partner) &&
        pbSideSize(0)==2 && pbSideSize(1)==1 &&
        witness[:party].any? { |member| pbParty(0).any? { |entry| entry.equal?(member) } }
      return 0 if Thread.current[:paldea_zero_running_battle]
      begin
        Thread.current[:paldea_zero_running_battle]=self
        result=super
        if result==1 && mon.fainted? && !BattleCreationHelperMethods.skip_battle? &&
            witness[:world].equal?($PokemonGlobal) && witness[:map].equal?($game_map) &&
            witness.equal?(Thread.current[:paldea_zero_ally_witness]) &&
            mon.equal?(Thread.current[:paldea_zero_target])
          Thread.current[:paldea_zero_win]=true
        end
        result
      ensure
        Thread.current[:paldea_zero_running_battle]=nil
      end
    end
  end
  module FinalScene
    def act(role,id,event)
      if [:professor,:protocol].include?(role) && $game_map&.map_id==8056
        result=PaldeaRecursosFinais.use(role,id,event) { super(role,id,event) }
        pbMessage("Esta cena ainda aguarda a arte e as faixas originais.") if result==:media_sealed
        return result
      end
      super
    end
  end
end
module PaldeaZeroStationIntegrationQA
  REQUIRED_MAPS=(8050..8056).freeze

  def self.bind!(approved_copy:, verified_area_zero:)
    return false unless approved_copy.equal?(true) &&
      PaldeaZeroCloneScopeQA.owned? && verified_area_zero.respond_to?(:call) &&
      REQUIRED_MAPS.all? { |id| verified_area_zero.call(id).equal?(true) }
    return false unless defined?(Battle) && Battle.method_defined?(:pbStartBattle) &&
      defined?(PaldeaAreaZeroPhysical) && PaldeaAreaZeroPhysical.respond_to?(:record_station) &&
      defined?(PaldeaAreaZeroFinaleScene) && PaldeaAreaZeroFinaleScene.respond_to?(:act) &&
      defined?(PaldeaRecursosFinais) && PaldeaRecursosFinais.respond_to?(:use)
    physical=PaldeaAreaZeroPhysical.singleton_class
    finale=PaldeaAreaZeroFinaleScene.singleton_class
    patches=[[physical,PaldeaIntegrated::Stations],
      [Battle,PaldeaIntegrated::BattleWitness],
      [finale,PaldeaIntegrated::FinalScene]]
    patches.each { |owner,layer| owner.prepend(layer) unless owner.ancestors.include?(layer) }
    true
  end
end
# Draft only: explicit interaction for the four native research terminals.
# Do not change the station-entrance provider, geometry, battle triggers, or exits.
module PaldeaZeroPanelActionQA
  STATIONS = {
    8052 => [1, 27, 20].freeze,
    8053 => [2, 27, 20].freeze,
    8054 => [3, 23, 19].freeze,
    8055 => [4, 26, 20].freeze
  }.freeze
  PANEL = 2

  def self.exact?(map, event, raw, page)
    return false unless map && event && raw && page &&
      defined?(PaldeaIntegrated) && PaldeaIntegrated.approved?(map.map_id)
    row=STATIONS[map.map_id]
    return false unless row
    number,px,py=row
    return false unless raw.id==PANEL && event.id==PANEL &&
      [raw.x,raw.y,event.x,event.y]==[px,py,px,py] &&
      raw.name=="Paldea: Area Zero station_#{number}_terminal [QA]" &&
      raw.pages.length==1 && raw.pages[0].equal?(page) &&
      page.through && [0,1].include?(page.trigger) &&
      page.graphic.character_name.empty? && page.graphic.tile_id==0
    commands=page.list.map { |cmd| [cmd.code,cmd.indent,cmd.parameters] }
    commands==[
      [355,0,["PaldeaAreaZeroPhysical.panel(:station_#{number}_terminal, @event_id, get_character(0))"]],
      [0,0,[]]
    ]
  end

  module EventBinding
    def refresh(*args,&block)
      result=super
      @paldea_zero_panel_action_qa=PaldeaZeroPanelActionQA.exact?(map,self,@event,@page)
      @trigger=0 if @paldea_zero_panel_action_qa
      result
    end

    def over_trigger?
      # Invisible RPG event over an already existing map prop: allow talking
      # toward the panel instead of requiring the player to stand on it.
      return false if @paldea_zero_panel_action_qa && @trigger==0
      super
    end
  end

  def self.bind!(approved_copy:)
    return false unless approved_copy.equal?(true) &&
      defined?(Game_Event) && Game_Event.method_defined?(:refresh) &&
      defined?(PaldeaIntegrated) && STATIONS.keys.all? { |id| PaldeaIntegrated.approved?(id) }
    Game_Event.prepend(EventBinding) unless Game_Event.ancestors.include?(EventBinding)
    true
  end
end
