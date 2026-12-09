# frozen_string_literal: true

require_relative "alola_starter_delivery"

# QA starter event entrypoint; the campaign must call begin_journey only from
# Alola's new-game path. Regional travel must never mint that journey.
module AlolaStarterEvent
  JOURNEY = :@blue_alola_native_journey
  SITE = [6010,11,19].freeze
  OFFER = [11,18].freeze
  PRIMARY_SITE = [6010,14,11].freeze
  PRIMARY_OFFER = [14,10].freeze
  PRIMARY_SIZE = [68,65].freeze
  ACTOR = "Alola QA - inicial na Rota 1"
  CANCEL = "Voltar"
  def self.begin_journey(edition, journey_key)
    return false unless $game_map&.map_id==6027 && $PokemonGlobal &&
      $player && $player.party.empty? && AlolaStarterTransaction::EDITIONS.include?(edition) &&
      journey_key.is_a?(String) && journey_key.match?(/\A[0-9a-f]{24}\z/) &&
      !$PokemonGlobal.instance_variable_defined?(JOURNEY)
    $PokemonGlobal.instance_variable_set(JOURNEY,{
      "owner"=>"alola/#{$player.id}/#{journey_key}", "trainer"=>$player.id, "edition"=>edition
    }.freeze)
    true
  end

  def self.receipt
    $PokemonGlobal.instance_variable_get(AlolaStarterDelivery::RECEIPT_IVAR)
  end

  def self.primary_layout?
    $game_map&.map_id == 6010 && [$game_map.width,$game_map.height] == PRIMARY_SIZE
  end

  def self.last_primary_result
    @last_primary_result
  end

  def self.clear_primary_result
    @last_primary_result = nil
  end

  def self.run_primary
    @last_primary_result = primary_layout? ? play : :wrong_location
  end

  def self.play
    site, offer = primary_layout? ? [PRIMARY_SITE, PRIMARY_OFFER] : [SITE, OFFER]
    return :wrong_location unless [$game_map&.map_id,$game_player&.x,$game_player&.y]==site &&
      $game_player.direction==8 && pbMapInterpreter.running?
    actor=pbMapInterpreter.get_self
    return :wrong_event unless actor && actor.equal?($game_map.events[actor.id]) &&
      actor.name==ACTOR && [actor.x,actor.y]==offer && actor.trigger==0 &&
      (!primary_layout? || actor.id==3)
    journey=$PokemonGlobal.instance_variable_get(JOURNEY)
    return :visitor unless journey.is_a?(Hash) && journey["trainer"]==$player.id
    context={owner:journey["owner"],edition:journey["edition"],entry: :new_game,region: :alola,
      map_id:6010,event: :route_01_starter_choice,capacity:6}
    status,_=AlolaStarterTransaction.plan(**context,receipt:receipt,party_size:$player.party.length,choice:nil)
    return status unless status==:cancelled
    return :party_full if $player.party_full?
    names=AlolaStarterTransaction::STARTERS.map { |s| GameData::Species.get(s.to_sym).name }
    index=ask(names+[CANCEL])
    chosen=index.is_a?(Integer) && index.between?(0,2) ? AlolaStarterTransaction::STARTERS[index] : nil
    AlolaStarterDelivery.give(campaign:$PokemonGlobal,party:$player.party,
      context:context,choice:chosen,build:->(id,level){ Pokemon.new(id,level) })
  end

  def self.ask(names)
    pbMessage("Escolha seu primeiro parceiro de Alola.",names,4)
  end
end
