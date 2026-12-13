# frozen_string_literal: true
require_relative "alola_primary_v01_aether_counterattack"
module BlueAlolaV01AetherGarden
  C=BlueAlolaV01AetherCounterattack
  X=C::X
  L=C::L
  A=C::A
  INV=C::S::INV
  FIELD=:@blue_alola_v01_aether_garden_briefing
  PORTS={
    into_garden:[6089,[38,54],13,[23,2],[23,3],8,"Alola V01: Recepção norte para jardins Aether",[0,6091,26,24,8,0]],
    into_hall:[6091,[52,43],1,[26,24],[26,23],2,"Alola V01: Jardins Aether para recepção norte",[0,6089,23,3,2,0]],
  }.freeze
  ITEMS={
    west:[3,[15,16],[15,15],2,"Full Heal do jardim oeste"],
    east:[4,[35,16],[35,15],2,"Full Heal do jardim leste"],
  }.freeze
  class << self
    attr_reader :outcome
    def say(line); pbMessage(line.dup); end
    def ready?; C.secured? && File.file?("Data/Map6091.rxdata"); end
    def briefed?; ready? && $PokemonGlobal.instance_variable_get(FIELD)==true; end
    def cross?(key)
      return false unless ready? && !$PokemonGlobal.surfing
      *args,dest=PORTS.fetch(key)
      e=X.actor(*args)
      e && e.opacity==0 && e.character_name.empty? &&
        L.exact_commands?(e.list,[111,201,412,0],[[12,"BlueAlolaV01AetherGarden.cross?(:#{key})"],dest,[],[]])
    end
    def hau
      @outcome=:blocked
      return unless ready?
      e=X.actor(6091,[52,43],2,[27,22],[27,23],8,"Alola V01: Hau nos jardins da Fundação")
      return unless e && e.character_name=="NPC_USUM_Hau" &&
        L.exact_commands?(e.list,[355,0],[["BlueAlolaV01AetherGarden.hau"],[]])
      return @outcome=:already_briefed if briefed?
      say("Hau: Lillie e Nebby estão perto da mansão. A Equipe Skull tomou o jardim.")
      $PokemonGlobal.instance_variable_set(FIELD,true)
      @outcome=:briefed
    end
    def pickup(key)
      @outcome=:blocked
      return unless briefed?
      i,xy,at,face,label=ITEMS.fetch(key)
      e=X.actor(6091,[52,43],i,xy,at,face,"Alola V01: "+label)
      return unless e && e.character_name=="Object ball" &&
        L.exact_commands?(e.list,[355,0],[["BlueAlolaV01AetherGarden.pickup(:#{key})"],[]])
      item=:FULLHEAL
      return @outcome=:missing_catalog unless GameData::Item.exists?(item)
      return @outcome=:already_taken if $game_self_switches[[6091,i,"A"]]
      before=INV.inventory
      unless $bag.can_add?(item,1) && pbItemBall(item,1)
        A.need(INV.inventory==before,"garden bag full changed other items")
        return @outcome=:bag_full
      end
      A.need(INV.inventory==before.merge(item=>before.fetch(item,0)+1),"garden Full Heal was duplicated")
      $game_self_switches[[6091,i,"A"]]=true
      $game_map.need_refresh=true
      @outcome=:obtained
    end
  end
end
