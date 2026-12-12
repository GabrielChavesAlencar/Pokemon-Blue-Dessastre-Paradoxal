# frozen_string_literal: true
require_relative "alola_primary_v01_berry_fields"

module BlueAlolaV01BerryFieldsItems
  C=BlueAlolaV01BerryFields
  X=BlueAlolaV01Route2Beach
  A=BlueAlolaFirstHauPrimary
  S=BlueAlolaV01School
  FIELD=:@blue_alola_v01_berry_fields_sticker
  KEY="alola:usum:berry_fields:exterior_sticker"
  IDENTIFIER="berry_fields_house_south"
  class << self
    def say(line); pbMessage(line); end
    def record
      seal=S.seal(KEY)
      owned=$PokemonGlobal.instance_variable_get(FIELD)
      return nil unless C.story? && seal
      return nil unless owned==seal.merge("sticker"=>IDENTIFIER) && $game_self_switches[[6034,8,"A"]]==true
      owned
    end
    def sticker
      return false unless C.story? && (seal=S.seal(KEY))
      e=X.actor(6034,[36,31],8,[28,9],[28,10],8,"Alola V01: Adesivo dos Campos")
      return false unless e && e.list.map(&:code)==[355,0] &&
        e.list[0].parameters==["BlueAlolaV01BerryFieldsItems.sticker"] &&
        !$PokemonGlobal.instance_variable_get(FIELD) && !$game_self_switches[[6034,8,"A"]]
      $PokemonGlobal.instance_variable_set(FIELD,seal.merge("sticker"=>IDENTIFIER).freeze)
      $game_self_switches[[6034,8,"A"]]=true
      $game_map.need_refresh=true
      say("Você recolheu o adesivo totêmico da casa dos Campos de Frutas.")
      true
    end
  end
end
