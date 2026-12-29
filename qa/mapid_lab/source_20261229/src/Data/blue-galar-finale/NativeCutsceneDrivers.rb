# encoding: UTF-8
# Candidate special scenes. Transfer and visual driver callbacks must be actual
# native commands with exact compiled contacts, not a caller's guessed true.
module MapIDGalarFinale
  class NativeCutsceneDrivers
    RELICS=%i[RUSTEDSWORD RUSTEDSHIELD].freeze
    def initialize(geometry:,visuals:,door_witness:)
      @geo=geometry;@visuals=visuals;@door=door_witness
    end
    def visual(id,key,host)
      driver=@visuals[id]
      return nil unless driver.respond_to?(:call)
      # The compiler supplies actor IDs/positions and actual page/path changes.
      proof=driver.call(key,host)
      return nil unless proof.is_a?(Hash) && proof[:native]==true && proof[:map_id]==$game_map.map_id &&
        proof[:actor_ids].is_a?(Array) && !proof[:actor_ids].empty? &&
        proof[:actor_ids].all?{|i| e=$game_map.events[i];e && e.respond_to?(:character_name)&&!e.character_name.to_s.empty?}
      proof
    end
    def relics(key,host)
      return nil unless visual("retrieve_both_relics",key,host)
      return nil unless RELICS.all?{|id|GameData::Item.exists?(id)} && $bag.respond_to?(:quantity)
      delta={}
      RELICS.each do |id|
        before=$bag.quantity(id)
        if before==0
          return nil unless pbReceiveItem(id) && $bag.quantity(id)==1
          delta[id.to_s]=1
        else
          delta[id.to_s]=0
        end
      end
      return nil unless RELICS.all?{|id|$bag.quantity(id)>0}
      {relics:RELICS.map(&:to_s),relic_grants:delta}
    end
    def return_relics(key,host)
      return nil unless visual("return_artifacts",key,host)
      # ONLY remove quest-granted copies with provenance. Keep pre-existing
      # player items. The brothers' theft is still a witnessed story scene.
      saved=host.saved_state
      receipt=saved && saved[:receipts] && saved[:receipts][:relics]
      grants=receipt && receipt[:relic_grants]
      return nil unless grants.is_a?(Hash)
      RELICS.each do |id|
        next unless grants[id.to_s]==1
        before=$bag.quantity(id)
        next if before==0
        return nil unless $bag.remove(id,1) && $bag.quantity(id)==before-1
      end
      {artifacts: :returned_and_stolen}
    end
    def real_rest(key,host)
      return nil unless visual("recovery_three_days",key,host)
      return nil unless $player && $player.party && !$player.party.empty?
      pbFadeOutIn do
        $player.party.each(&:heal)
      end
      return nil unless $player.party.all?{|p|p.hp==p.totalhp}
      {recovery: :completed}
    end
    def unlock(id,key,host)
      return nil unless visual(id,key,host) && @door.respond_to?(:call)
      p=@door.call(id,key,host)
      return nil unless p.is_a?(Hash) && p[:map_id]==$game_map.map_id &&
        p[:prior_page]!=p[:after_page] && p[:open]==true && $game_map.events[p[:event_id]]
      id=="key_and_piers" ? {monorail_key: :recovered} : {elevator_unlock: :completed}
    end
    def callbacks
      result={
        "retrieve_both_relics"=>lambda{|key,role,host|relics(key,host)},
        "return_artifacts"=>lambda{|key,role,host|return_relics(key,host)},
        "recovery_three_days"=>lambda{|key,role,host|real_rest(key,host)},
        "key_and_piers"=>lambda{|key,role,host|unlock("key_and_piers",key,host)},
        "yamper_unlock"=>lambda{|key,role,host|unlock("yamper_unlock",key,host)}
      }
      {"darkest_day_broadcast"=>[:broadcast,:darkest_day],
       "assistant_wishing_stars"=>[:assistant_reveal,:completed],
       "hero_rescues_hop"=>[:rescue,:completed],
       "hop_catches_opposite"=>[:npc_hero_capture,:completed],
       "battle_tower_reopen"=>[:tower_phase,:battle_tower]}.each do |id,pair|
        result[id]=lambda{|key,role,host|visual(id,key,host) ? {pair[0]=>pair[1]} : nil}
      end
      result
    end
  end
end
