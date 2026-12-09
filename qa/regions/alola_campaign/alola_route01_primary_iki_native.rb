# frozen_string_literal: true
require_relative "alola_route01_primary_hau_native"
require_relative "alola_route01_primary_iki_event"

module AlolaPrimaryIkiProbe
  MARK="ALOLA_PRIMARY_IKI_GATE_LIVE_OK"
  COLD="ALOLA_PRIMARY_IKI_GATE_COLD_OK"
  HA=BlueAlolaFirstHauPrimary

  module Trace
    def allowed?
      map=$game_map.map_id
      passed=super
      AlolaPrimaryIkiProbe.trace << [map,passed]
      passed
    end
  end

  def self.trace; @trace ||= []; end
  def self.walk(leg,saves)
    AlolaHomeNative.physical_leg("alola-primary-iki-#{leg}.csv",saves)
  end

  def self.check(state,saves)
    original=HA.receipt
    HA.need(HA.position==HA::SITE && Dir.empty?(saves),"invalid Iki trial origin")
    trace.clear
    walk("to",saves)
    HA.need(HA.position==[6010,8,4] && trace.empty? &&
      $game_map.events.keys.sort==[1,2,3,4],"wrong Route 1A edge or an early transfer")
    if state==:closed
      HA.need(original.nil?,"unexpected pre-win receipt")
      walk("denied",saves)
      HA.need(trace==[[6010,false]],"pre-win Iki crossing not denied")
    else
      HA.need(original && original["outcome"]=="win","missing the owned Hau victory")
      walk("open",saves)
      HA.need(HA.position==[6000,14,24] && $game_player.direction==8 &&
        $game_map.events.keys==[1] && trace==[[6010,true]],"native crossing into Iki failed or bounced")
      HA.need([6028,6012].none? { |mid| File.exist?("Data/Map#{mid}.rxdata") },
        "Mahalo or Route 3 was opened")
      walk("return",saves)
      HA.need(trace==[[6010,true],[6000,true]],"native return did not use the owned gate")
    end
    HA.need(HA.position==HA::SITE && HA.receipt.equal?(original) && Dir.empty?(saves) &&
      $game_map.events.keys.sort==[1,2,3,4],"Iki traversal changed the receipt, map events or save")
  end

  module Contract
    def route_event_ids; [1,2,3,4]; end
    def win_marker; AlolaPrimaryIkiProbe::MARK; end
    def cold_marker; AlolaPrimaryIkiProbe::COLD; end
    def check_iki(state,saves)
      AlolaPrimaryIkiProbe.check(state,saves)
    end
  end
end

BlueAlolaPrimaryIkiTransit.singleton_class.prepend(AlolaPrimaryIkiProbe::Trace)
AlolaPrimaryHauProbe.singleton_class.prepend(AlolaPrimaryIkiProbe::Contract)
