# frozen_string_literal: true
require_relative "alola_primary_v01_poni_wilds_trainers"
module BlueAlolaV01PoniPickups
  P=BlueAlolaV01PoniWilds
  X=P::X
  L=P::L
  A=P::A
  INV=P::P::INV
  FIELD=:@blue_alola_v01_poni_wilds_totem_sticker
  STICKER="poni_wilds_east_ruined_wall"
  PICKUPS={
    candy:[6074,10,[10,8],[10,9],"Rare Candy junto às pedras","",:RARECANDY],
    potion:[6074,11,[45,26],[45,27],"Max Potion na grama nordeste","Object ball",:MAXPOTION],
    dusk:[6074,12,[22,32],[22,33],"Dusk Stone acima da rampa","Object ball",:DUSKSTONE],
    sticker:[6074,13,[48,39],[48,40],"Adesivo no muro de Poni Wilds","",nil],
    repel:[6073,2,[38,5],[38,6],"Max Repel de Poni Beach","Object ball",:MAXREPEL],
  }.freeze
  class << self
    attr_reader :outcome
    def say(text); pbMessage(text.dup); end
    def owns?(tag)
      m,i,xy,st,label,sprite,_=PICKUPS.fetch(tag)
      e=X.actor(m,[52,43],i,xy,st,8,"Alola V01: "+label)
      e && e.character_name==sprite &&
        L.exact_commands?(e.list,[355,0],[["BlueAlolaV01PoniPickups.take(:#{tag})"],[]])
    end
    def sticker?
      P.ready? && $game_self_switches[[6074,13,"A"]] && $PokemonGlobal.instance_variable_get(FIELD)==STICKER
    end
    def take(key)
      @outcome=:blocked
      return unless P.ready? && owns?(key)
      mid,id,_,_,_,_,item=PICKUPS.fetch(key)
      flag=[mid,id,"A"]
      return @outcome=:already_taken if $game_self_switches[flag]
      unless item
        return if $PokemonGlobal.instance_variable_get(FIELD)
        $PokemonGlobal.instance_variable_set(FIELD,STICKER)
        $game_self_switches[flag]=true
        $game_map.need_refresh=true
        say("Você descolou o adesivo totêmico do muro em ruínas.")
        return @outcome=:sticker
      end
      return @outcome=:missing_catalog unless GameData::Item.exists?(item)
      old=INV.inventory
      unless $bag.can_add?(item,1) && pbItemBall(item,1)
        A.need(INV.inventory==old,"Poni item lost with full bag")
        return @outcome=:bag_full
      end
      A.need(INV.inventory==old.merge(item=>old.fetch(item,0)+1),"Poni item wrong count")
      $game_self_switches[flag]=true
      $game_map.need_refresh=true
      @outcome=:obtained
    end
  end
end
