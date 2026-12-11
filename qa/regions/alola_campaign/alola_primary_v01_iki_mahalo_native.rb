# frozen_string_literal: true
require_relative "alola_primary_v01_iki_transit"

module AlolaPrimaryV01IkiProbe
  CASE = "ALOLA_PRIMARY_V01_IKI_MAHALO_TRANSIT_NATIVE_OK"
  module Trace
    def allowed?
      result=super
      AlolaPrimaryV01IkiProbe.trace << [$game_map.map_id,result]
      result
    end
  end
  def self.trace; @trace ||= []; end
  def self.need(value,msg); AlolaHomeNative.need(value,msg); end
  def self.run(nonce,profile)
    Game.start_new
    need($game_map.map_id==278 && !File.exist?("Data/Map6029.rxdata"),"bad scratch baseline")
    $map_factory.setup(6027)
    need(AlolaStarterEvent.begin_journey("ULTRA_SUN",nonce),"journey fixture unavailable")
    $map_factory.setup(6010)
    $game_player.moveto(8,4)
    $game_system.encounter_disabled=true
    BlueAlolaPrimaryV01IkiTransit.singleton_class.prepend(Trace)
    AlolaIkiSeamSaveBoundary.install!
    fence=File.join(profile,"transit-fence")
    Dir.mkdir(fence)
    old=$scene
    scene=Scene_Map.new
    $scene=scene
    scene.send(:createSpritesets)
    Graphics.transition(0)
    journal=BlueAlolaFirstHauPrimary::RECEIPT
    journey=$PokemonGlobal.instance_variable_get(AlolaStarterEvent::JOURNEY)
    fixture={ "key"=>AlolaFirstHauGate::MATCH,"owner"=>journey.fetch("owner"),
      "edition"=>journey.fetch("edition"),"starter"=>"ROWLET","outcome"=>"win" }.freeze
    AlolaIkiSeamSaveBoundary.with(AlolaIkiSeamSaveBoundary::Fence.new(fence)) do
      AlolaHomeNative.step(8,[6010,8,3])
      need(trace==[[6010,false]],"missing initial gate denial")
      AlolaHomeNative.step(2,[6010,8,4])
      context={owner:journey["owner"],edition:journey["edition"],entry: :new_game,region: :alola,
        map_id:6010,event: :route_01_starter_choice,capacity:6}
      need(AlolaStarterDelivery.give(campaign:$PokemonGlobal,party:$player.party,context:context,choice:"ROWLET",
        build:->(id,level){ Pokemon.new(id,level) })==:granted,"starter receipt fixture unavailable")
      $PokemonGlobal.instance_variable_set(journal,fixture.merge("owner"=>"not-"+fixture.fetch("owner")))
      AlolaHomeNative.step(8,[6010,8,3])
      need(trace==[[6010,false],[6010,false]],"foreign Hau receipt opened the gate")
      AlolaHomeNative.step(2,[6010,8,4])
      # The previous QA phase tested the battle; this phase fires no story battle.
      # Only the known exact-shaped victory receipt is supplied by this fixture.
      $PokemonGlobal.instance_variable_set(journal,fixture)
      rows=File.readlines("Data/alola-primary-v01-iki-mahalo-walk.csv",chomp:true)
      need(rows.length.between?(30,290),"unexpected itinerary length")
      rows.each_with_index do |line,index|
        $player.autosave_steps=0 if index==0
        direction,map,x,y,face=line.split(",").map { |s| Integer(s) }
        need([2,4,6,8].include?(direction) && [6010,6000,6028].include?(map),"invalid walk leg")
        AlolaHomeNative.step(direction,[map,x,y])
        need(face==0 || $game_player.direction==face,"native transfer facing changed")
      end
      need(trace==[[6010,false],[6010,false],[6010,true],[6000,true],[6028,true],
          [6028,true],[6028,true],[6000,true]] &&
           AlolaHomeNative.position==[6010,8,4] && BlueAlolaFirstHauPrimary.receipt.equal?(fixture) &&
           Dir.empty?(fence),"trip changed a receipt, save or crossed an unexpected threshold")
    end
    File.binwrite("Data/alola-home6027-transit.txt",[nonce,CASE,6,2].join(","))
    puts CASE
  ensure
    scene.send(:disposeSpritesets) if scene
    $scene=old if old
  end
end
