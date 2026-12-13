# frozen_string_literal: true
require_relative "alola_primary_v01_aether_rescue_faba"
module BlueAlolaV01AetherRescueLabs
  F=BlueAlolaV01AetherRescueFaba
  X=F::X
  L=F::L
  A=F::A
  INV=F::INV
  GIFT=:MAXREVIVE
  FIELD=:@blue_alola_v01_aether_labs_intro
  ENTER=:blue_alola_v01_aether_labs_enter
  PORTS={
    to_hall:[1,[4,7],[4,8],8,"Subsolo para recepção Aether",[0,6089,19,6,2,0]],
    to_a:[2,[15,7],[15,8],8,"Corredor para laboratório A",[0,6090,11,37,8,0]],
    to_b:[3,[33,7],[33,8],8,"Corredor para laboratório B",[0,6090,36,38,8,0]],
    from_a:[4,[11,38],[11,37],2,"Laboratório A para corredor",[0,6090,15,8,2,0]],
    from_b:[5,[36,39],[36,38],2,"Laboratório B para corredor",[0,6090,33,8,2,0]],
  }.freeze
  class << self
    attr_reader :outcome
    def say(text); pbMessage(text.dup); end
    def state
      return nil unless F.labs_unlocked?
      n=$PokemonGlobal.instance_variable_get(FIELD)
      n=0 if n.nil?
      n if [0,1,2].include?(n)
    end
    def refresh_hall
      return unless F.hall? && F.labs_unlocked? && File.file?("Data/Map6090.rxdata")
      $game_self_switches[[6089,2,"C"]]=true
      $game_map.need_refresh=true
    end
    def down?
      return false unless F.labs_unlocked? && File.file?("Data/Map6090.rxdata") && !$PokemonGlobal.surfing
      e=X.actor(6089,[38,54],2,[19,5],[19,6],8,"Alola V01: Recepção Aether para conservação")
      e && e.character_name.empty? && e.opacity==0 && L.exact_commands?(e.list,[111,201,412,0],
        [[12,"BlueAlolaV01AetherRescueLabs.down?"],[0,6090,4,8,2,0],[],[]])
    end
    def allowed?(key)
      return false unless state && !$PokemonGlobal.surfing
      unless key==:to_hall
        return false unless defined?(BlueAlolaV01AetherLabSearch) && BlueAlolaV01AetherLabSearch.door_access?(key)
      end
      i,xy,at,face,label,transfer=PORTS.fetch(key)
      e=X.actor(6090,[48,41],i,xy,at,face,"Alola V01: "+label)
      e && e.character_name.empty? && e.opacity==0 && L.exact_commands?(e.list,[111,201,412,0],
        [[12,"BlueAlolaV01AetherRescueLabs.allowed?(:#{key})"],transfer,[],[]])
    end
    def owns_hau?
      e=X.actor(6090,[48,41],6,[6,7],[6,8],8,"Alola V01: Hau na chegada aos laboratórios")
      e && e.character_name=="NPC_USUM_Hau" &&
        L.exact_commands?(e.list,[355,0],[["BlueAlolaV01AetherRescueLabs.hau"],[]])
    end
    def hau
      n=state
      @outcome=:blocked
      return unless n && owns_hau?
      return @outcome=:already_awarded if n==2
      if n==0
        say("Gladion: Eu procuro no Laboratório A. Você e Hau vão ao Laboratório B.")
        say("Hau: Vamos ver o que fizeram com Nebby. Tenho algo para ajudar.")
        $PokemonGlobal.instance_variable_set(FIELD,1)
      end
      return @outcome=:missing_catalog unless GameData::Item.exists?(GIFT)
      before=INV.inventory
      unless $bag.can_add?(GIFT,1) && pbReceiveItem(GIFT,1)
        A.need(INV.inventory==before,"Hau's deferred Max Revive changed the bag")
        return @outcome=:bag_full
      end
      A.need(INV.inventory==before.merge(GIFT=>before.fetch(GIFT,0)+1),"Hau's Max Revive duplicated")
      $PokemonGlobal.instance_variable_set(FIELD,2)
      @outcome=:awarded
    end
    def install!
      EventHandlers.add(:on_enter_map,ENTER,proc { refresh_hall })
      refresh_hall
      true
    end
  end
end
