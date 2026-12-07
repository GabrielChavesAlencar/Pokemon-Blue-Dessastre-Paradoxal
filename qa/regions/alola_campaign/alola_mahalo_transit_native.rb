# frozen_string_literal: true
require_relative "alola_iki_transit_native"

module AlolaIkiTransitProbe
  IKI_NORTH_APPROACH=[6000,14,2].freeze
  IKI_NORTH_GATE=[6000,14,1].freeze
  MAHALO_START=[6028,18,28].freeze
  MAHALO_GATE=[6028,18,29].freeze
  MAHALO_CASE="ALOLA_AL01K_OWNED_MAHALO_ROUNDTRIP_OK"

  def self.roundtrip!(scene,gate,receipt,battle_starter)
    owned=AlolaStarterEvent.receipt
    need(@cold && !@completed && owned && gate.result.equal?(receipt) &&
      receipt["key"]==AlolaFirstHauGate::MATCH && receipt["owner"]==owned["owner"] &&
      receipt["edition"]==owned["edition"] && receipt["starter"]==battle_starter &&
      receipt["starter"]==owned["species"] && receipt["outcome"]=="win",
      "only this scratch journey's native first Hau may reach Mahalo")
    to_route_gate(scene)
    cross(ROUTE_GATE,8,IKI_START,8,scene)
    need($game_map.events.empty?,"unexpected event or automatic warp in Iki")
    23.downto(2) { |y| step(8,[6000,14,y],scene) }
    need(position==IKI_NORTH_APPROACH,"did not walk across Iki to the north threshold")
    cross(IKI_NORTH_GATE,8,MAHALO_START,8,scene)
    need($game_map.events.empty? && !File.exist?("Data/Map6029.rxdata"),
      "unexpected bridge/ruin activation or actor at arrival")
    step(8,[6028,18,27],scene)
    step(2,MAHALO_START,scene)
    cross(MAHALO_GATE,2,IKI_NORTH_APPROACH,2,scene)
    3.upto(24) { |y| step(2,[6000,14,y],scene) }
    cross(IKI_GATE,2,ROUTE_START,2,scene)
    back_to_hau(scene)
    need(position==AlolaFirstHauGate::APPROACH && $game_map.events.empty? &&
      @crossing.nil? && gate.result.equal?(receipt),
      "composed round trip left a portal or changed the first Hau receipt")
    @completed=true
    phase=ENV.fetch("BLUE_ALOLA_HOME6027_PHASE")
    File.binwrite("Data/alola-mahalo-transit-#{phase}.txt",
      [ENV.fetch("BLUE_ALOLA_HOME6027_NONCE"),MAHALO_CASE,battle_starter,receipt["outcome"],4,1].join(","))
  end
end
