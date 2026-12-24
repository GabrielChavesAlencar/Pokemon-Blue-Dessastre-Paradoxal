# Suppress campaign scaling only during construction of the two authored Kofu
# episode duels. No title/save or boot hooks. Load after Blue's usual mixins.
module PaldeaKofuExactDuel
  class WrongRoster < StandardError; end
  OWNERS = {8006 => [:PALDEA_QA_KOFU, "Kofu", 6],
            8007 => [:PALDEA_QA_HUGO, "Hugo", 1]}.freeze
  SEGIN_GROUPS = {8018=>[:PALDEA_STARFALL_QA],8058=>[:PALDEA_STARFALL_QA,:MAPID_STAR_GIACOMO],8021=>[:PALDEA_STARFALL_QA],8059=>[:PALDEA_STARFALL_QA,:MAPID_STAR_MELA],8038=>[:PALDEA_STARFALL_QA],8060=>[:PALDEA_STARFALL_QA,:MAPID_STAR_ATTICUS],8026=>[:PALDEA_STARFALL_QA],8061=>[:PALDEA_STARFALL_QA,:MAPID_STAR_ORTEGA],8025=>[:PALDEA_STARFALL_QA],8062=>[:PALDEA_STARFALL_QA,:MAPID_STAR_ERI]}.transform_values(&:freeze).freeze
  STAR_NAMES = {8018=>["Equipe Star"],8058=>["Equipe Star","Giacomo"],8021=>["Equipe Star"],8059=>["Equipe Star","Mela"],8038=>["Youssef"],8060=>["Equipe Star","Atticus"],8026=>["Harrington"],8061=>["Equipe Star","Ortega"],8025=>["Carmen"],8062=>["Equipe Star","Eri"]}.transform_values(&:freeze).freeze
  SCOPE = :mapid_paldea_kofu_exact_scope
  BUILDING = :mapid_paldea_kofu_exact_building

  def self.row(pokemon)
    [pokemon.species, pokemon.level, pokemon.form, pokemon.ability_id,
     pokemon.moves.map(&:id), pokemon.tera_type]
  end

  def self.scope
    data = Thread.current[SCOPE]
    data if data && $game_map.equal?(data[:map]) && $game_temp.equal?(data[:temp])
  end

  def self.construction?
    data = scope
    data && Thread.current[BUILDING].equal?(data)
  end

  def self.run(map_id, trainer)
    spec = OWNERS[map_id]
    return nil unless (spec || SEGIN_GROUPS.key?(map_id)) && $game_map&.map_id == map_id && $game_temp &&
                      !$game_temp.player_transferring && !Thread.current[SCOPE]
    if spec
      type, name, _event_id = spec
      return nil unless trainer.trainer_type == type && trainer.name == name
    else
      return nil unless SEGIN_GROUPS.fetch(map_id).include?(trainer.trainer_type)
      return nil unless STAR_NAMES.fetch(map_id,[]).include?(trainer.name)
      if trainer.trainer_type == :PALDEA_STARFALL_QA && map_id >= 8058
        return nil unless trainer.name == "Equipe Star"
      end
    end
    data = {map: $game_map, temp: $game_temp, opponent: trainer,
            party: trainer.party.map { |pokemon| row(pokemon) },
            suppress_money: $game_temp.battle_rules["moneyGain"] == false}.freeze
    Thread.current[SCOPE] = data
    begin
      yield
    rescue WrongRoster
      pbMessage("A equipe desta batalha da prova de Kofu não pôde ser carregada.")
      nil
    ensure
      Thread.current[SCOPE] = nil
    end
  end

  module Campaign
    def active?
      return false if PaldeaKofuExactDuel.construction?
      super
    end
  end
  module Story
    def enabled?
      return false if PaldeaKofuExactDuel.construction?
      super
    end
  end
  module Creation
    def initialize(*args, **keywords, &block)
      data = PaldeaKofuExactDuel.scope
      return super unless data
      foes = Array(args[4])
      raise WrongRoster unless foes.length == 1 && foes.first.equal?(data[:opponent])
      prior = Thread.current[BUILDING]
      Thread.current[BUILDING] = data
      begin
        super
      ensure
        Thread.current[BUILDING] = prior
      end
      raise WrongRoster unless pbParty(1).map { |pokemon| PaldeaKofuExactDuel.row(pokemon) } == data[:party]
    end
  end
  module Preparation
    def prepare_battle(battle)
      data = PaldeaKofuExactDuel.scope
      result = super
      opponents = Array(battle.opponent) if data && battle.trainerBattle?
      battle.moneyGain = false if data && data[:suppress_money] && opponents&.length == 1 &&
                                  opponents.first.equal?(data[:opponent])
      result
    end
  end

  def self.install!
    return false unless defined?(BlueCampaign) && BlueCampaign.respond_to?(:active?) &&
                        defined?(BlueStory) && BlueStory.respond_to?(:enabled?) &&
                        defined?(Battle) && defined?(BattleCreationHelperMethods)
    [[BlueCampaign.singleton_class,Campaign],[BlueStory.singleton_class,Story],
     [Battle,Creation],[BattleCreationHelperMethods.singleton_class,Preparation]].each do |target, seam|
      target.prepend(seam) unless target.ancestors.include?(seam)
    end
    true
  end
end
