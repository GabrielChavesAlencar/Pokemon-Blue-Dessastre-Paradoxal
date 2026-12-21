# Dormant QA-only adapter. Does not load a map, write a flag, or perform a transfer.
module PaldeaZeroManualDoorQA
  ROOT="/__PALDEA_QA_ARCHIVE_NOT_A_RUNTIME_ROOT__".freeze
  TARGETS={
    [8050,4]=>["Paldea: Zero Gate to West Three [QA]",23,24].freeze,
    [8051,3]=>["Paldea: Area Zero station_1_in [QA]",49,57].freeze,
    [8051,4]=>["Paldea: Area Zero station_2_in [QA]",48,56].freeze,
    [8051,5]=>["Paldea: Area Zero station_3_in [QA]",47,57].freeze,
    [8051,6]=>["Paldea: Area Zero station_4_in [QA]",47,55].freeze
  }.freeze
  DIR={2=>[0,1],4=>[-1,0],6=>[1,0],8=>[0,-1]}.freeze

  def self.event_at_front(player, triggers)
    return nil unless @admit && triggers.is_a?(Array) && triggers.include?(0) &&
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
      return native unless event
      event.start
      true
    end
  end

  def self.bind!(approved_copy:, verified_area_zero:)
    return false unless approved_copy.equal?(true) && !@admit &&
      verified_area_zero.respond_to?(:call) && defined?(PaldeaAreaZeroPhysical) &&
      defined?(Game_Player) && Game_Player.method_defined?(:check_event_trigger_there) &&
      File.realpath(Dir.pwd)==ROOT
    return false unless [8050,8051].all? { |mid| verified_area_zero.call(mid).equal?(true) }
    Game_Player.prepend(FrontAction)
    @admit=verified_area_zero
    true
  rescue StandardError, ScriptError
    false
  end
end

# Detached Android QA battle adapter. No activation, map changes, transfers or state writes.
module PaldeaZeroStationDuelsQA
  ROOT="/__PALDEA_QA_ARCHIVE_NOT_A_RUNTIME_ROOT__".freeze
  ALLIES={1=>"Nemona",2=>"Penny",3=>"Arven"}.freeze
  FOES={
    [1,:Scarlet]=>[:GLIMMORA,62,:TOXICDEBRIS,%i[SLUDGEWAVE ACIDARMOR POWERGEM ROCKSLIDE].freeze].freeze,
    [1,:Violet]=>[:GLIMMORA,62,:TOXICDEBRIS,%i[SLUDGEWAVE ACIDARMOR POWERGEM ROCKSLIDE].freeze].freeze,
    [2,:Scarlet]=>[:SCREAMTAIL,62,:PROTOSYNTHESIS,%i[PSYCHICFANGS HYPERVOICE PLAYROUGH REST].freeze].freeze,
    [2,:Violet]=>[:IRONBUNDLE,62,:QUARKDRIVE,%i[ICEBEAM FLIPTURN FREEZEDRY HELPINGHAND].freeze].freeze,
    [3,:Scarlet]=>[:GREATTUSK,62,:PROTOSYNTHESIS,%i[GIGAIMPACT EARTHQUAKE KNOCKOFF STOMPINGTANTRUM].freeze].freeze,
    [3,:Violet]=>[:IRONTREADS,62,:QUARKDRIVE,%i[HEAVYSLAM EARTHQUAKE KNOCKOFF STOMPINGTANTRUM].freeze].freeze
  }.freeze

  def self.play(station, edition, id, event, verified_route:, partner_for:)
    return :unavailable unless File.realpath(Dir.pwd)==ROOT && !@running &&
      verified_route.respond_to?(:call) && partner_for.respond_to?(:call) &&
      defined?(PaldeaAreaZeroPhysical) && defined?(WildBattle)
    key=:"station_#{station}_in"
    party=$player&.party
    foe=FOES[[station,edition]]
    return :unavailable unless foe && party && party.any?(&:able?) &&
      verified_route.call(8051).equal?(true) &&
      $game_map&.map_id==8051 && $PokemonGlobal &&
      !$PokemonGlobal.partner && $game_temp.battle_rules.empty?
    row=PaldeaAreaZeroPhysical.owned(key,id,event,$game_map,$game_player)
    return :unavailable unless row && PaldeaAreaZeroPhysical.allowed?(key,row,$PokemonGlobal)
    ally=partner_for.call(station,edition)
    return :unavailable unless ally.is_a?(Array) && ally.length==4 &&
      ally[1]==ALLIES[station] && GameData::TrainerType.exists?(ally[0]) &&
      ally[2].is_a?(Integer) && ally[3].is_a?(Array) && !ally[3].empty? &&
      ally[3].all?{|p| p.is_a?(Pokemon) && !party.any?{|o|o.equal?(p)}} && ally[3].any?(&:able?)
    species,level,ability,moves=foe
    return :unavailable unless GameData::Species.exists?(species) &&
      GameData::Ability.exists?(ability) && moves.all?{|m| GameData::Move.exists?(m)}
    mon=Pokemon.new(species,level)
    mon.shiny=false
    mon.ability=ability
    mon.moves.replace(moves.map{|m|Pokemon::Move.new(m)})
    return :unavailable unless mon.ability_id==ability && mon.moves.map(&:id)==moves &&
      !mon.shiny? && !BattleCreationHelperMethods.skip_battle?
    begin
      @running=true
      $PokemonGlobal.partner=ally
      %w[2v1 canLose cannotRun noMoney disablePokeBalls].each{|rule|setBattleRule(rule)}
      setBattleRule("outcomeVar",0)
      Thread.current[:paldea_zero_target]=mon
      Thread.current[:paldea_zero_win]=false
      outcome=WildBattle.start_core(mon)
      outcome==1 && Thread.current[:paldea_zero_win] ? :won : (outcome==2 ? :lost : :unfinished)
    ensure
      $PokemonGlobal.partner=nil if $PokemonGlobal.partner.equal?(ally)
      $game_temp.clear_battle_rules
      Thread.current[:paldea_zero_target]=Thread.current[:paldea_zero_win]=nil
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
      n==4 || (world && PaldeaZeroStationDuelsQA::FOES.key?([n,edition]) &&
        A.current_state(world)[key(n,edition)]==true)
    end
    # Only previously authored party data. No edits to the player's team.
    def self.partner(n,edition)
      return unless PaldeaLegendsTrail.edition($PokemonGlobal)==edition
      type,source=case n
      when 1 then [:PALDEAN_SV_NEMONA,PaldeaLeagueRosters::TEAMS[:nemona].first]
      when 2
        penny=PaldeaIdentidadesProgramadas.register(PaldeaIdentidadesProgramadas::FINALE.fetch(:penny))
        [penny,PaldeaStarfallBattles::PENNY.first]
      when 3 then [PaldeaOpeningArven::TYPE,PaldeaLegendsTrail::TEAM.last]
      end
      return unless type && source && GameData::TrainerType.exists?(type)
      ally=NPCTrainer.new(PaldeaZeroStationDuelsQA::ALLIES.fetch(n),type)
      mon=PaldeaLegendsTrail.build([*source.first(4),source[4].is_a?(Integer) ? source[4] : 0,nil])
      return unless mon
      mon.owner=Pokemon::Owner.new_from_trainer(ally)
      [type,ally.name,ally.id,[mon]]
    end
    def self.play(n,id,event)
      world=$PokemonGlobal
      edition=PaldeaLegendsTrail.edition(world)
      return true if won?(world,n,edition)
      before=A.current_state(world).dup
      map=$game_map
      player=$game_player
      return false unless PaldeaIntegrated.approved?(8051) &&
        PaldeaAreaZeroStoryGate.station_allowed?(world,n)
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
      return false unless super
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
      return super unless mon && wildBattle? && pbParty(1).first.equal?(mon)
      return 0 unless pbSideSize(0)==2 && pbSideSize(1)==1
      result=super
      Thread.current[:paldea_zero_win]=true if result==1 && mon.fainted? && !BattleCreationHelperMethods.skip_battle?
      result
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
PaldeaAreaZeroPhysical.singleton_class.prepend(PaldeaIntegrated::Stations)
Battle.prepend(PaldeaIntegrated::BattleWitness)
PaldeaAreaZeroFinaleScene.singleton_class.prepend(PaldeaIntegrated::FinalScene)
