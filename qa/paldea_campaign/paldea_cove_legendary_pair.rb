# frozen_string_literal: true
# Source QA; no activation until the genuine Geeta receipt and approved actor
# page are linked. Never changes an edition, mount, or traversal receipt.
module PaldeaCoveLegendaryPair
  V = PaldeaOpeningCove
  A = V::A
  F = V::F
  EVENT_XY = [12,58].freeze
  STANCE_XY = [11,58].freeze
  CAPTURE = "paldea.story.legendary.opposite_cove_capture.v1".freeze
  OTHER = {"scarlet"=>:MIRAIDON,"violet"=>:KORAIDON}.freeze
  LEVEL = 72

  def self.available(global)
    rows = A.current_state(global)
    edition = rows[V::VERSION]
    return nil unless V.fed?(global)
    return nil unless defined?(PaldeaLeagueVictory) &&
                      PaldeaLeagueVictory.respond_to?(:league_clear?) &&
                      PaldeaLeagueVictory.league_clear?(global)
    return nil if rows.key?(CAPTURE)
    OTHER[edition]
  end

  def self.run(global:,map:,event:,id:,player:,accept:,battle:)
    return :wrong_anchor unless map && map.map_id==V::MAP && F.owner?(map,event,id,V::NAME) &&
      [event.x,event.y]==EVENT_XY && player && [player.x,player.y]==STANCE_XY
    return :busy if @running
    species = available(global)
    return :unavailable unless species
    @running=true
    begin
      return :declined unless accept.call(species)
      return :state_changed unless available(global)==species
      outcome=battle.call(species)
      return :retry unless outcome==4
      # Merge into the latest story state; don't overwrite writes made by the
      # engine while the encounter was in progress. Outcome 4 is native catch.
      current=A.current_state(global)
      global.instance_variable_set(A::STORE,current.merge(CAPTURE=>species.to_s.freeze).freeze)
      :caught
    ensure
      @running=false
    end
  end

  def self.native_battle(species)
    return nil if BattleCreationHelperMethods.skip_battle?
    return nil unless OTHER.value?(species) && GameData::Species.exists?(species)
    return nil unless $player.party.any?(&:able?)
    pokemon=Pokemon.new(species,LEVEL)
    setBattleRule("single")
    setBattleRule("canLose")
    setBattleRule("noPartner")
    setBattleRule("outcomeVar",0)
    WildBattle.start_core(pokemon)
  end

  def self.on_interact(id,event)
    run(global:$PokemonGlobal,map:$game_map,event:event,id:id,player:$game_player,
      battle:method(:native_battle),accept:->(species) {
        pbMessage("#{GameData::Species.get(species).name} apareceu na mesma enseada. Quer enfrentá-lo?",["Sim","Não"],2)==0
      })
  end
end
