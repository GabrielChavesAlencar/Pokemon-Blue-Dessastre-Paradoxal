# frozen_string_literal: true
require_relative "alola_route01_primary_mahalo_native"
require_relative "alola_route01_primary_nebby_event"

module AlolaPrimaryNebbyProbe
  HA=BlueAlolaFirstHauPrimary
  EVENT=BlueAlolaPrimaryNebbyEntry
  MARK="ALOLA_PRIMARY_NEBBY_ENTRY_LIVE_OK"
  COLD="ALOLA_PRIMARY_NEBBY_ENTRY_COLD_OK"
  class << self
    attr_accessor :accept,:prompts

    def action(expected,actor)
      EVENT.clear
      $game_player.turn_up
      HA.need($game_player.check_event_trigger_there([0]) && actor.starting,"Lillie Action did not trigger")
      timeout=System.uptime+action_wait
      loop do
        Graphics.update
        Input.update
        $scene.update
        break if EVENT.last_result && !actor.starting && !pbMapInterpreter.running?
        HA.need(System.uptime<timeout,"Lillie interpreter did not finish")
      end
      HA.need(EVENT.last_result==expected && HA.position==AlolaNebbyRescue::PRIMARY_APPROACH &&
        !$game_temp.player_transferring && $game_map.events[2].equal?(actor),
        "Lillie action should be #{expected}, was #{EVENT.last_result.inspect}")
    end

    def action_wait; 12; end
    def entry_event_ids; [1,2]; end

    def prove_acceptance(actor,mon,original,bag)
      self.accept=true
      action(:healed,actor)
      HA.need(prompts==2 && mon.hp==mon.totalhp && EVENT.stage==:healed &&
        $player.party==[mon] && HA.receipt.equal?(original) && Marshal.dump($bag)==bag,
        "Lillie did not heal the original party or changed the campaign prematurely")
    end

    def scene(saves)
      old=$scene
      local=Scene_Map.new
      $scene=local
      local.send(:createSpritesets)
      Graphics.transition(0)
      AlolaIkiSeamSaveBoundary.with(AlolaIkiSeamSaveBoundary::Fence.new(saves)) do
        actor=$game_map.events[2]
        HA.need(actor && $game_map.events.keys.sort==entry_event_ids && $player.party.one? &&
          HA.position==AlolaNebbyRescue::PRIMARY_APPROACH,"Lillie approach or event owners changed")
        original=HA.receipt
        HA.need(original && original["outcome"]=="win","no owned first Hau")
        mon=$player.party.first
        mon.hp=1
        bag=Marshal.dump($bag)
        self.prompts=0
        EVENT.define_singleton_method(:ask) do
          AlolaPrimaryNebbyProbe.prompts+=1
          AlolaPrimaryNebbyProbe.accept
        end
        begin
          $PokemonGlobal.instance_variable_set(HA::RECEIPT,nil)
          action(:unavailable,actor)
          HA.need(prompts==0 && mon.hp==1 && EVENT.stage.nil?,"no-victory event granted access")
        ensure
          $PokemonGlobal.instance_variable_set(HA::RECEIPT,original)
        end
        self.accept=false
        action(:declined,actor)
        HA.need(prompts==1 && mon.hp==1 && EVENT.stage.nil?,"declining healed or advanced")
        prove_acceptance(actor,mon,original,bag)
      end
    ensure
      local.send(:disposeSpritesets) if local
      $scene=old
    end
  end

  module Mahalo
    def trail_ids; [1,2]; end
    def before_bridge_cap(saves)
      AlolaPrimaryNebbyProbe.scene(saves)
      AlolaHomeNative.physical_leg("alola-primary-mahalo-nebby_to_cap.csv",saves)
    end
  end

  module Markers
    def win_marker; AlolaPrimaryNebbyProbe::MARK; end
    def cold_marker; AlolaPrimaryNebbyProbe::COLD; end
  end
end

AlolaPrimaryMahaloProbe.singleton_class.prepend(AlolaPrimaryNebbyProbe::Mahalo)
AlolaPrimaryHauProbe.singleton_class.prepend(AlolaPrimaryNebbyProbe::Markers)
