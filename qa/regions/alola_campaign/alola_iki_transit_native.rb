# frozen_string_literal: true
require_relative "alola_first_hau_native"

module AlolaIkiTransitProbe
  MARKER="ALOLA_AL01J_OWNED_IKI_ROUNDTRIP_OK"
  ROUTE_START=[6010,7,2].freeze
  ROUTE_GATE=[6010,7,1].freeze
  IKI_START=[6000,14,24].freeze
  IKI_GATE=[6000,14,25].freeze

  def self.need(ok,description)
    raise description unless ok
  end

  def self.position
    [$game_map.map_id,$game_player.x,$game_player.y]
  end

  def self.stable?
    !$game_temp.player_transferring && !$game_player.moving? && !$game_player.jumping? &&
      !pbMapInterpreter.running? && !$game_map.events.values.any?(&:starting)
  end

  def self.step(direction, dest, scene)
    old=position
    need(stable? && !$game_player.through &&
      $game_player.passable?(old[1],old[2],direction),"invalid owned native step from #{old.inspect}")
    $game_player.move_generic(direction,true)
    quiet=0
    limit=System.uptime+12
    loop do
      Graphics.update
      Input.update
      scene.update
      need(System.uptime<limit,"cast #{old.inspect}/#{direction} did not reach #{dest.inspect}; at #{position.inspect}")
      quiet=position==dest && stable? ? quiet+1 : 0
      break if quiet==3
    end
  end

  def self.to_route_gate(scene)
    need(position==AlolaFirstHauGate::APPROACH,"incorrect departure from Hau")
    [4,3,2].each { |y| step(8,[6010,7,y],scene) }
  end

  def self.back_to_hau(scene)
    need(position==ROUTE_START,"return did not reach route approach")
    [3,4,5].each { |y| step(2,[6010,7,y],scene) }
  end

  def self.cold!(scene)
    need(!@cold && !$game_map.events.key?(1),"route was already opened without a battle")
    to_route_gate(scene)
    # The synthetic fixture has no authored tile collision. Walk onto the
    # approach and verify that there is no event and no transfer to Iki.
    step(8,ROUTE_GATE,scene)
    need(position[0]==6010 && !$game_map.events.key?(1),"unearned arrival in Iki")
    step(2,ROUTE_START,scene)
    back_to_hau(scene)
    @cold=true
  end

  def self.touch
    owner,event,point=@crossing
    need(owner && event && @touches==0 && owner.equal?($game_map) &&
         owner.events[1].equal?(event) && pbMapInterpreter.running? &&
         pbMapInterpreter.get_self.equal?(event) && position==point && event.trigger==1,
         "wrong crossing provenance or duplicate touch")
    @touches+=1
  end

  def self.cross(point,direction,dest,facing,scene)
    from=$game_map
    need(from.map_id==point[0] && !from.events.key?(1),"crossing event already owned")
    event=RPG::Event.new(*point[1..])
    event.id=1
    event.name="Alola QA - ligação de Iki"
    page=event.pages.fetch(0)
    page.through=true
    page.trigger=1
    page.list=[RPG::EventCommand.new(355,0,["AlolaIkiTransitProbe.touch"]),
      RPG::EventCommand.new(201,0,[0,*dest,facing,0]),RPG::EventCommand.new(0,0,[])]
    live=Game_Event.new(from.map_id,event,from)
    from.events[1]=live
    @touches=0
    @crossing=[from,live,point]
    step(direction,dest,scene)
    need(@touches==1 && $game_player.direction==facing && !$game_map.events.key?(1),
         "unexpected facing, missing native touch or bounced arrival")
  ensure
    if live
      need(from.events[1].equal?(live),"crossing event changed owner before cleanup")
      from.events.delete(1)
    end
    @crossing=nil
  end

  def self.roundtrip!(scene,gate,receipt,battle_starter)
    owned=AlolaStarterEvent.receipt
    need(@cold && !@completed && owned && gate.result.equal?(receipt) &&
         receipt["key"]==AlolaFirstHauGate::MATCH && receipt["owner"]==owned["owner"] &&
         receipt["edition"]==owned["edition"] && receipt["starter"]==owned["species"] &&
         receipt["starter"]==battle_starter && receipt["outcome"]==ENV.fetch("BLUE_ALOLA_HAU_TARGET"),
         "only the same session's concluded first Hau can open Iki")
    to_route_gate(scene)
    cross(ROUTE_GATE,8,IKI_START,8,scene)
    need(!File.exist?("Data/Map6028.rxdata") && $game_map.events.empty?,
         "Mahalo or unrelated event was opened")
    cross(IKI_GATE,2,ROUTE_START,2,scene)
    back_to_hau(scene)
    need(position==AlolaFirstHauGate::APPROACH && !$game_map.events.key?(1) &&
         @crossing.nil? && gate.result.equal?(receipt),"round trip changed the owned receipt or event list")
    @completed=true
    phase=ENV.fetch("BLUE_ALOLA_HOME6027_PHASE")
    File.binwrite("Data/alola-iki-transit-#{phase}.txt",
      [ENV.fetch("BLUE_ALOLA_HOME6027_NONCE"),MARKER,battle_starter,receipt["outcome"],2,1].join(","))
  end

  module AfterOwnedHauAction
    def action(event, scene)
      super
      AlolaIkiTransitProbe.cold!(scene) if @response==:declined
    end

    def exercise(nonce,profile,saves,starter,outcome)
      result=super
      # The engine may recreate Rota 1 after an intermap transfer. Retire the
      # exact battle actor under the original exercise's guard before crossing.
      # Do not replace that actor on the map that Game.exe loads on return.
      AlolaIkiTransitProbe.need(AlolaIkiTransitProbe.position==AlolaFirstHauGate::APPROACH &&
        $game_map.events.empty? && Dir.empty?(saves),"battle actor did not retire before crossing")
      old_scene=$scene
      scene=Scene_Map.new
      $scene=scene
      begin
        scene.send(:createSpritesets)
        Graphics.transition(0)
        AlolaIkiSeamSaveBoundary.with(AlolaIkiSeamSaveBoundary::Fence.new(saves)) do
          AlolaIkiTransitProbe.roundtrip!(scene,@gate,@receipt,@starter)
        end
        AlolaIkiTransitProbe.need($game_map.events.empty? && Dir.empty?(saves),
          "an event or save escaped the composed round trip")
      ensure
        scene.send(:disposeSpritesets) if scene.respond_to?(:disposeSpritesets,true)
        $scene=old_scene
      end
      result
    end
  end
end

AlolaHauBattleProbe.singleton_class.prepend(AlolaIkiTransitProbe::AfterOwnedHauAction)
