# frozen_string_literal: true
require_relative "alola_route01_primary_spearow_native"
require_relative "alola_route01_primary_rescue_event"

module AlolaPrimaryRescueProbe
  HA=BlueAlolaFirstHauPrimary
  SEQUENCE=BlueAlolaPrimaryRescue
  MARK="ALOLA_PRIMARY_RESCUE_LIVE_OK"
  COLD="ALOLA_PRIMARY_RESCUE_COLD_OK"

  module Trial
    def action(expected,actor)
      SEQUENCE.reset_probe_witness if SEQUENCE.signals.nil? || ![:battle_complete,:reward_complete].include?(expected)
      super
      if [:spearow_won,:battle_complete].include?(expected) || (expected==:reward_complete && SEQUENCE.finished)
        HA.need(SEQUENCE.finished==AlolaNebbyRescue::SEQUENCE.map(&:first) &&
          [$game_map.events[5].x,$game_map.events[5].y]==[13,15] &&
          [$game_map.events[6].x,$game_map.events[6].y]==[14,14] &&
          HA.position==AlolaNebbyRescue::PRIMARY_APPROACH && $game_map.events.keys.sort==[1,2,3,4,5,6],
          "authored rescue signal or native actor drifted")
      else
        HA.need(SEQUENCE.finished.nil? && SEQUENCE.signals.empty? &&
          [$game_map.events[5].x,$game_map.events[5].y]==[13,14] &&
          [$game_map.events[6].x,$game_map.events[6].y]==[15,14],
          "scene advanced without winning Spearow")
      end
    end

    def entry_event_ids; [1,2,3,4,5,6]; end
  end

  module Mahalo
    def trail_ids; [1,2,3,4,5,6]; end
  end

  module Markers
    def win_marker; AlolaPrimaryRescueProbe::MARK; end
    def cold_marker; AlolaPrimaryRescueProbe::COLD; end
  end
end

AlolaPrimaryNebbyProbe.singleton_class.prepend(AlolaPrimaryRescueProbe::Trial)
AlolaPrimaryMahaloProbe.singleton_class.prepend(AlolaPrimaryRescueProbe::Mahalo)
AlolaPrimaryHauProbe.singleton_class.prepend(AlolaPrimaryRescueProbe::Markers)
