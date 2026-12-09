# frozen_string_literal: true
require_relative "alola_route01_primary_rescue_native"
require_relative "alola_route01_primary_nebby_reward"

module AlolaPrimaryNebbyRewardProbe
  HA=BlueAlolaFirstHauPrimary
  REWARD=BlueAlolaPrimaryNebbyReward
  ENTRY=BlueAlolaPrimaryNebbyEntry
  MARK="ALOLA_PRIMARY_STONE_LIVE_OK"
  COLD="ALOLA_PRIMARY_STONE_COLD_OK"

  def self.ensure_catalog
    if !GameData::Item.try_get(REWARD::STONE)
      pocket=GameData::Item.get(:TOWNMAP).pocket
      GameData::Item.register(id:REWARD::STONE,real_name:"Sparkling Stone QA",
        real_description:"Item-chave apenas do teste descartável de Alola.",pocket:pocket,
        price:0,consumable:false,flags:["KeyItem"])
    end
    HA.need(GameData::Item.get(REWARD::STONE).is_key_item?,"Sparkling Stone is not a key item")
  end

  module Verify
    def scene(saves)
      AlolaPrimaryNebbyRewardProbe.ensure_catalog
      phase=ENV.fetch("BLUE_ALOLA_HOME6027_PHASE")
      if phase.start_with?("haucold_")
        cold_reward_action(saves)
      else
        HA.need(REWARD.state==:new && $bag.quantity(REWARD::STONE)==0,"unexpected starting stone")
        @reward_inventory_before=REWARD.inventory
        super
        HA.need(REWARD.state==:received && REWARD.inventory==@reward_inventory_before.merge(REWARD::STONE=>1),
          "stone delivery or repeated Lillie action changed other items")
      end
    ensure
      @reward_inventory_before=nil
    end

    def inventory_after_win?(_bag)
      REWARD.state==:received && REWARD.inventory==@reward_inventory_before.merge(REWARD::STONE=>1)
    end

    def after_win_response; :reward_complete; end

    def cold_reward_state; :received; end

    def cold_reward_action(saves)
      old=$scene
      local=Scene_Map.new
      $scene=local
      local.send(:createSpritesets)
      Graphics.transition(0)
      AlolaIkiSeamSaveBoundary.with(AlolaIkiSeamSaveBoundary::Fence.new(saves)) do
        HA.need(REWARD.state==cold_reward_state && $bag.quantity(REWARD::STONE)==1,
          "cold load did not preserve the unique reward and owner")
        contents=Marshal.dump($bag)
        receipt=$PokemonGlobal.instance_variable_get(REWARD::FIELD)
        ENTRY.define_singleton_method(:ask) { raise "claimed reward prompted another battle" }
        action(:reward_complete,$game_map.events[2])
        HA.need(receipt.equal?($PokemonGlobal.instance_variable_get(REWARD::FIELD)) &&
          Marshal.dump($bag)==contents,"reopening replayed the reward")
      end
    ensure
      local.send(:disposeSpritesets) if local
      $scene=old
    end
  end

  module Markers
    def win_marker; AlolaPrimaryNebbyRewardProbe::MARK; end
    def cold_marker; AlolaPrimaryNebbyRewardProbe::COLD; end
    def cold(*args)
      AlolaPrimaryNebbyRewardProbe.ensure_catalog
      super
    end
  end
end

AlolaPrimaryNebbyProbe.singleton_class.prepend(AlolaPrimaryNebbyRewardProbe::Verify)
AlolaPrimaryHauProbe.singleton_class.prepend(AlolaPrimaryNebbyRewardProbe::Markers)
