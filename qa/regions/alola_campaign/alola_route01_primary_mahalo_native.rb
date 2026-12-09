# frozen_string_literal: true
require_relative "alola_route01_primary_iki_native"

module AlolaPrimaryMahaloProbe
  HA=BlueAlolaFirstHauPrimary
  MARK="ALOLA_PRIMARY_MAHALO_GATE_LIVE_OK"
  COLD="ALOLA_PRIMARY_MAHALO_GATE_COLD_OK"

  def self.trail_ids; [1]; end

  def self.before_bridge_cap(_saves); end

  def self.bridge_cap(saves)
    old=$scene
    scene=Scene_Map.new
    $scene=scene
    scene.send(:createSpritesets)
    Graphics.transition(0)
    AlolaIkiSeamSaveBoundary.with(AlolaIkiSeamSaveBoundary::Fence.new(saves)) do
      HA.need(HA.position==[6028,13,1] && $game_map.events.keys.sort==trail_ids &&
        !$game_player.through && !$game_player.passable?(13,1,8),"unsealed Mahalo bridge approach")
      $game_player.move_generic(8,true)
      deadline=System.uptime+12
      quiet=0
      loop do
        state=[HA.position,$game_temp.player_transferring,$game_player.moving?,
          $game_player.jumping?,pbMapInterpreter.running?]
        HA.need(state[0]==[6028,13,1] && !state[1],
          "bridge cap actually moved or transferred the player: #{state.inspect}")
        quiet=state[2..].none? ? quiet+1 : 0
        break if quiet>=3
        HA.need(System.uptime<deadline,"bridge collision never settled: #{state.inspect}")
        Graphics.update
        Input.update
        scene.update
      end
    end
  ensure
    scene.send(:disposeSpritesets) if scene
    $scene=old
  end

  module IkiExtension
    def town_ids; [1,2]; end
    def locked_maps; [6029,6012]; end
    def trace_on_return; [[6010,true],[6000,true],[6028,true],[6000,true]]; end

    def before_mahalo_walk(_saves); end
    def after_mahalo_walk(_saves); end

    def check_mahalo(saves)
      # The combined QA itinerary can cross the stock 300-step threshold.
      # Keep its two walks in a fresh counter window; restore the caller's
      # counter and preserve the write-denial fence and stock save handler.
      player=$player
      steps=player.autosave_steps
      HA.need(steps.is_a?(Integer) && steps.between?(0,299),"invalid native autosave counter")
      player.autosave_steps=0
      before_mahalo_walk(saves)
      AlolaHomeNative.physical_leg("alola-primary-mahalo-out.csv",saves)
      HA.need(trace==[[6010,true],[6000,true]] && $game_map.events.keys.sort==AlolaPrimaryMahaloProbe.trail_ids,
        "north Iki seam did not use the authenticated victory gate")
      AlolaPrimaryMahaloProbe.before_bridge_cap(saves)
      AlolaPrimaryMahaloProbe.bridge_cap(saves)
      AlolaHomeNative.physical_leg("alola-primary-mahalo-back.csv",saves)
      after_mahalo_walk(saves)
      HA.need(HA.position==[6000,14,24] && $game_map.events.keys.sort==town_ids &&
        trace==[[6010,true],[6000,true],[6028,true]] && Dir.empty?(saves),
        "Mahalo round trip lost a port or bounced")
      HA.need($player.equal?(player) && player.autosave_steps.between?(1,299),"Mahalo changed the scratch player or step count")
    ensure
      player.autosave_steps=steps if player && steps.is_a?(Integer)
    end
  end

  module Markers
    def win_marker; AlolaPrimaryMahaloProbe::MARK; end
    def cold_marker; AlolaPrimaryMahaloProbe::COLD; end
  end
end

AlolaPrimaryIkiProbe.singleton_class.prepend(AlolaPrimaryMahaloProbe::IkiExtension)
AlolaPrimaryHauProbe.singleton_class.prepend(AlolaPrimaryMahaloProbe::Markers)
