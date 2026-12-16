# Windows binding for the approved lower cove (QA 9ff202bd).
# Read the Victory Road receipt, never award it here.
module PaldeaCoveLegendaryPair
  V = PaldeaOpeningCove
  A = V::A
  F = V::F
  CAPTURE = "paldea.story.legendary.opposite_cove_capture.v1".freeze
  OTHER = {"scarlet"=>:MIRAIDON, "violet"=>:KORAIDON}.freeze
  LEVEL = 72
  EVENT = 6
  GEETA = "paldea.story.victory.geeta_clear.v1".freeze
  STAGE = "paldea.story.victory.assessment.v1".freeze
  WINS = %w[rika poppy larry hassel geeta].map { |role| "paldea.story.victory.payout.#{role}.v1".freeze }.freeze

  def self.available(global)
    return unless global && V.fed?(global)
    rows = A.current_state(global)
    return if rows.key?(CAPTURE)
    edition = rows[V::VERSION]
    mount = V::VARIANTS[edition]
    return unless mount && rows[V::ACTOR] == mount.to_s
    return unless [6, 7].include?(rows[STAGE]) && WINS.all? { |k| rows[k] == true }
    return if rows.key?(GEETA) && rows[GEETA] != true
    # The original provider checks all eight local badges, the briefing and
    # genuine payouts. It alone can attest an old pre-receipt save.
    return unless defined?(PaldeaLeagueVictory) &&
                  PaldeaLeagueVictory.respond_to?(:league_clear?) &&
                  PaldeaLeagueVictory.league_clear?(global)
    OTHER.fetch(edition)
  end

  def self.owned?(map, event, id)
    id == EVENT && map && map.map_id == V::MAP && F.owner?(map, event, id, V::NAME) &&
      [event.x, event.y] == [12, 58]
  end

  def self.anchor?(map, event, id, hero)
    owned?(map, event, id) && hero && [hero.x, hero.y, hero.direction] == [11, 58, 6]
  end

  def self.sync(map, global)
    return unless map && map.map_id == V::MAP && global && $game_self_switches
    return unless owned?(map, map.events[EVENT], EVENT)
    return unless V.fed?(global)
    species = available(global)
    {"A"=>:KORAIDON, "B"=>:MIRAIDON}.each do |tag, mon|
      key = [V::MAP, EVENT, tag]
      value = species == mon
      next if ($game_self_switches[key] == true) == value
      $game_self_switches[key] = value
      map.need_refresh = true
    end
  end

  def self.run(global:, map:, event:, id:, player:, accept:, battle:, live:)
    return :busy if @running
    return :wrong_anchor unless live.call && anchor?(map, event, id, player)
    species = available(global)
    return :unavailable unless species
    @running = true
    begin
      return :declined unless accept.call(species)
      return :state_changed unless live.call && anchor?(map, event, id, player) && available(global) == species
      outcome = battle.call(species)
      return :retry unless outcome == 4
      # A catch is already irreversible in the native engine. Preserve all
      # unrelated writes and mark that same world even after a map transition.
      rows = A.current_state(global)
      return :already_recorded if rows.key?(CAPTURE)
      global.instance_variable_set(A::STORE, rows.merge(CAPTURE=>species.to_s.freeze).freeze)
      :caught
    ensure
      @running = false
    end
  end

  def self.native_battle(species)
    return unless OTHER.value?(species) && GameData::Species.exists?(species)
    return if BattleCreationHelperMethods.skip_battle? || !$game_temp.battle_rules.empty?
    return unless $player.party.any?(&:able?)
    return if pbBoxesFull?
    mon = Pokemon.new(species, LEVEL)
    setBattleRule("single")
    setBattleRule("canLose")
    setBattleRule("noPartner")
    setBattleRule("outcomeVar", 0)
    WildBattle.start_core(mon)
  end

  def self.interact(id, event)
    world, map, hero = $PokemonGlobal, $game_map, $game_player
    run(global:world, map:map, event:event, id:id, player:hero,
        live:-> { world.equal?($PokemonGlobal) && map.equal?($game_map) && hero.equal?($game_player) },
        battle:method(:native_battle), accept:->(species) {
          next false unless GameData::Species.exists?(species)
          if pbBoxesFull?
            pbMessage("Libere espaço para a captura antes de voltar à enseada.")
            next false
          end
          pbConfirmMessage("#{GameData::Species.get(species).name} apareceu na enseada. Quer enfrentá-lo?")
        })
  end

  module Binding
    def descend?(id, event)
      map = $game_map
      if map && map.map_id == PaldeaOpeningCove::MAP && PaldeaOpeningCove.fed?($PokemonGlobal)
        return false unless PaldeaOpeningCovePath.owned?(map, event, id, PaldeaOpeningCovePath::DESCENT)
        PaldeaCoveLegendaryPair.sync(map, $PokemonGlobal)
        return true
      end
      super
    end

    def contact(id, event)
      return super unless PaldeaCoveLegendaryPair.owned?($game_map, event, id)
      if PaldeaOpeningCove.fed?($PokemonGlobal)
        result = PaldeaCoveLegendaryPair.interact(id, event)
      else
        result = super
      end
      PaldeaCoveLegendaryPair.sync($game_map, $PokemonGlobal)
      result
    end
  end
end

PaldeaOpeningCovePath.singleton_class.prepend(PaldeaCoveLegendaryPair::Binding)
EventHandlers.add(:on_enter_map, :mapid_cove_pair, proc { |_old|
  PaldeaCoveLegendaryPair.sync($game_map, $PokemonGlobal)
})
