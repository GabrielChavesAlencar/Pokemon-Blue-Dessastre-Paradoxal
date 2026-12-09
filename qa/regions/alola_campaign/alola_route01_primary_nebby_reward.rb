# frozen_string_literal: true
require_relative "alola_route01_primary_rescue_event"

module BlueAlolaPrimaryNebbyReward
  HA=BlueAlolaFirstHauPrimary
  ENTRY=BlueAlolaPrimaryNebbyEntry
  RESCUE=BlueAlolaPrimaryRescue
  KEY="alola:usum:mahalo:sparkling_stone".freeze
  FIELD=:@blue_alola_primary_nebby_reward
  STONE=AlolaNebbyRescue::STONE

  class << self
    def state
      value=$PokemonGlobal&.instance_variable_get(FIELD)
      return :new if value.nil?
      win=HA.receipt
      return :invalid unless win.is_a?(Hash) && value.is_a?(Hash) &&
        win["outcome"]=="win" && value.size==5 && value["key"]==KEY && %w[received reported].include?(value["stage"]) &&
        %w[owner edition starter].all? { |k| win[k].is_a?(String) && value[k]==win[k] } &&
        $bag && $bag.quantity(STONE)==1
      value["stage"]=="reported" ? :reported : :received
    end

    def inventory
      counts={}
      GameData::Item.each do |item|
        qty=$bag.quantity(item.id)
        counts[item.id]=qty if qty.positive?
      end
      counts
    end

    def deliver(rule,token)
      return :unavailable unless RESCUE.owned_frame? && RESCUE.reward_context?(rule,token) &&
        ENTRY.owned? && HA.position==AlolaNebbyRescue::PRIMARY_APPROACH &&
        rule.stage==:rescued && state==:new
      item=GameData::Item.try_get(STONE)
      return :item_unavailable unless item && item.is_key_item?
      before=inventory
      return :already_in_bag if before.key?(STONE)
      win=HA.receipt
      return :unavailable unless win && win["outcome"]=="win"
      added=$bag.add(STONE,1)
      return :bag_rejected unless added
      after=inventory
      unless rule.stone_delivery(scene:token,site:AlolaNebbyRescue::SITE,actor: :LILLIE,
          before:before,after:after)
        $bag.remove(STONE,1)
        raise "Sparkling Stone transaction changed unexpected inventory"
      end
      receipt={"key"=>KEY,"owner"=>win.fetch("owner"),"edition"=>win.fetch("edition"),
        "starter"=>win.fetch("starter"),"stage"=>"received"}.freeze
      $PokemonGlobal.instance_variable_set(FIELD,receipt)
      :gifted
    end
  end
end
