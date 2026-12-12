# frozen_string_literal: true
require_relative "alola_primary_v01_verdant_gallery"

module BlueAlolaV01Route2CenterHau
  G=BlueAlolaV01VerdantGallery
  A=BlueAlolaFirstHauPrimary
  S=BlueAlolaV01School
  L=BlueAlolaPrimaryV01Lab
  INV=BlueAlolaPrimaryHalaHandoff::REWARD
  ID=26
  ACTOR=[33,5].freeze
  STAND=[6011,33,6].freeze
  FIELD=:@blue_alola_v01_route2_center_hau
  KEY="alola:usum:route_02:center_hau"
  CALL="BlueAlolaV01Route2CenterHau.interact"
  NAME="Alola V01: Hau no Centro da Rota 2"
  SPRITE="NPC_USUM_Hau"
  ITEM=:REVIVE
  COUNT=3

  class << self
    attr_reader :outcome
    def say(line); pbMessage(line); end

    def state
      owner=S.seal(KEY)
      return nil unless owner && G.ready?
      receipt=$PokemonGlobal.instance_variable_get(FIELD)
      return owner.merge("gift"=>false).freeze if receipt.nil?
      return receipt if receipt==owner.merge("gift"=>true)
      nil
    end

    def owned?
      return false unless A.position==STAND && [$game_map.width,$game_map.height]==[40,36] &&
        $game_player.direction==8 && !$PokemonGlobal.surfing
      interpreter=pbMapInterpreter
      e=interpreter.running? && interpreter.get_self
      e && e.id==ID && L.actor?(ID,NAME,*ACTOR,SPRITE) &&
        L.exact_commands?(e.list,[355,0],[[CALL],[]])
    end

    def play
      before=state
      return :unavailable unless before && owned?
      return :already_given if before["gift"]
      return :missing_catalog unless GameData::Item.exists?(ITEM)
      bag=INV.inventory
      unless $bag.can_add?(ITEM,COUNT)
        say("Hau: Sua bolsa está cheia. Volte para buscar os Revives.")
        return :bag_full
      end
      added=$bag.add(ITEM,COUNT)
      after=INV.inventory
      unless added && after==bag.merge(ITEM=>bag.fetch(ITEM,0)+COUNT)
        delta=after.fetch(ITEM,0)-bag.fetch(ITEM,0)
        $bag.remove(ITEM,delta) if delta>0
        A.need(INV.inventory==bag,"Hau Route 2 gift rollback failed")
        return :unavailable
      end
      $PokemonGlobal.instance_variable_set(FIELD,before.merge("gift"=>true).freeze)
      say("Hau: Toma, trouxe três Revives para o seu desafio!")
      say("Hau: Se os olhos do Rotom Dex piscarem, toque neles para jogar o Roto Loto.")
      :granted
    end

    def interact
      @outcome=play
    end
  end
end
