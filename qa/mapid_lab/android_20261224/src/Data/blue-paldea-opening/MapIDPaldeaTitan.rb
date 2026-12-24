# Only the five scheduled Titan events own this opponent exemption.
module MapIDPaldeaTitan
  OWNERS = {
    8014=>[:KLAWF],8018=>[:BOMBIRDIER],8023=>[:ORTHWORM],
    8034=>[:GREAT_TUSK,:GREATTUSK,:IRON_TREADS,:IRONTREADS],8036=>[:DONDOZO,:TATSUGIRI]
  }.transform_values(&:freeze).freeze
  class InvalidOpponent < StandardError; end

  def self.profile(mon)
    [mon.species,mon.form,mon.level,mon.ability_id,mon.moves.map(&:id),mon.hp,mon.totalhp]
  end

  def self.owns_authored_foe?(mon)
    !!(@scope && @scope[:opponent].equal?(mon) && $game_map.equal?(@scope[:map]) &&
       $game_temp.equal?(@scope[:temp]))
  end

  def self.start(mon)
    map,temp=$game_map,$game_temp
    return nil if @scope || !map || !temp || !OWNERS.fetch(map.map_id,[]).include?(mon.species) ||
                  BattleCreationHelperMethods.skip_battle?
    @scope={map:map,temp:temp,opponent:mon,profile:profile(mon),prepared:false}
    begin
      decision=WildBattle.start_core(mon)
      decision if @scope[:prepared]
    rescue InvalidOpponent
      pbMessage("O desafio do Titã ficará disponível quando o adversário puder ser carregado.")
      nil
    ensure
      @scope=nil
    end
  end

  module VerifyOpponent
    def prepare_battle(battle)
      result=super
      MapIDPaldeaTitan.verify(battle)
      result
    end
  end

  def self.verify(battle)
    return unless @scope
    foes=battle.pbParty(1)
    mon=foes.first
    unless foes.length==1 && owns_authored_foe?(mon) && profile(mon)==@scope[:profile]
      raise InvalidOpponent, "Paldea Titan battle changed its authored opponent"
    end
    @scope[:prepared]=true
  end
end
BattleCreationHelperMethods.singleton_class.prepend(MapIDPaldeaTitan::VerifyOpponent)
