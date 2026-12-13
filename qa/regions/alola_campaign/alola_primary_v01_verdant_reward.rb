# frozen_string_literal: true
require_relative "alola_primary_v01_verdant_totem"

module BlueAlolaV01VerdantReward
  T=BlueAlolaV01VerdantTotem
  C=BlueAlolaV01VerdantChamber
  A=BlueAlolaFirstHauPrimary
  X=BlueAlolaV01Route2Beach
  L=BlueAlolaPrimaryV01Lab
  S=BlueAlolaV01School
  INV=BlueAlolaPrimaryHalaHandoff::REWARD
  ID=3
  FACE=[12,8].freeze
  AT=[C::MAP,12,9].freeze
  NAME="Alola V01: Ilima na camara do Totem"
  SPRITE="AlolaV01KukuiKanto"
  CALL="BlueAlolaV01VerdantReward.interact"
  FIELD=:@blue_alola_v01_verdant_reward
  KEY="alola:usum:verdant:reward"
  CRYSTAL=:NORMALIUMZ
  BALL=:GREATBALL
  COUNT=10

  class << self
    attr_reader :outcome
    def say(line); pbMessage(line.dup); end

    def exact_page?(e)
      p=e && e.pages.one? && e.pages.first
      p && [e.name,e.x,e.y]==[NAME,*FACE] && p.trigger==0 && !p.through &&
        p.graphic.opacity==255 && p.graphic.character_name==SPRITE &&
        L.exact_commands?(p.list,[355,0],[[CALL],[]])
    end

    def owned?
      return false unless A.position==AT && C.chamber? && !$PokemonGlobal.surfing
      e=X.actor(C::MAP,[22,19],ID,FACE,AT.drop(1),8,NAME)
      e && e.character_name==SPRITE && L.exact_commands?(e.list,[355,0],[[CALL],[]])
    end

    def state
      trial=T.state
      owner=S.seal(KEY)
      return nil unless owner && trial && trial["won"]
      receipt=$PokemonGlobal.instance_variable_get(FIELD)
      return owner.merge("claimed"=>false).freeze if receipt.nil?
      receipt if receipt==owner.merge("claimed"=>true,"normalium"=>"NORMALIUMZ","great_balls"=>COUNT,"pose_explained"=>"BREAKNECKBLITZ")
    end

    def play
      before=state
      return :unavailable unless before && owned?
      return :already_granted if before["claimed"]
      return :missing_catalog unless GameData::Item.exists?(CRYSTAL) && GameData::Item.exists?(BALL)
      crystal=GameData::Item.get(CRYSTAL)
      return :missing_catalog unless crystal.is_key_item? && crystal.has_flag?("ZCrystal")
      bag=INV.inventory
      # An imported character already holding the regional crystal must not get a duplicate.
      parcels=bag.fetch(CRYSTAL,0)>0 ? {BALL=>COUNT} : {CRYSTAL=>1,BALL=>COUNT}
      unless parcels.all? { |item,n| $bag.can_add?(item,n) }
        say("Ilima: Sua bolsa não comporta a recompensa. Abra espaço e fale comigo de novo.")
        return :bag_full
      end
      target=bag.merge(parcels) { |_item,current,delta| current+delta }
      added=parcels.all? { |item,n| $bag.add(item,n) }
      unless added && INV.inventory==target
        after=INV.inventory
        parcels.each do |item,_|
          delta=after.fetch(item,0)-bag.fetch(item,0)
          $bag.remove(item,delta) if delta>0
        end
        A.need(INV.inventory==bag,"Verdant reward rollback failed")
        say("Ilima: Abra espaço na bolsa e fale comigo de novo.")
        return :bag_full
      end
      $player.heal_party
      $PokemonGlobal.instance_variable_set(FIELD,before.merge("claimed"=>true,
        "normalium"=>"NORMALIUMZ","great_balls"=>COUNT,"pose_explained"=>"BREAKNECKBLITZ").freeze)
      say("Ilima: Você concluiu a prova! O Normalium Z transforma um golpe ofensivo do tipo Normal em Breakneck Blitz.")
      say("Ilima: Para o Breakneck Blitz, a pose é do tipo Normal. Tome também 10 Great Balls; já cuidei da sua equipe.")
      :granted
    end

    def interact
      @outcome=play
    end
  end
end
