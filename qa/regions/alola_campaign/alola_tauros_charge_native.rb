# A temporary Ride Pager handler and two neutral collision actors. This
# scope does not replace bicycles, add a terrain exit or publish a mount UI.
module AlolaTaurosChargeQA
  MARK="ALOLA_AL01BN_NATIVE_TAUROS_CHARGE_COLLISION_OK"
  PAGER=AlolaHalaRewardSetQA::PAGER
  AT=[6000,14,9].freeze
  PAST=[6000,14,8].freeze
  ROCK=999
  CONTROL=1000

  def self.need(ok,text)
    AlolaReconContactQA.need(ok,"Tauros: #{text}")
  end

  def self.rock_action
    w=@watch
    actor=$game_map.events[ROCK]
    need(w && actor && pbMapInterpreter.running? &&
      pbMapInterpreter.get_self.equal?(actor) && w.position==AT &&
      $game_player.direction==8,"unowned native rock Action")
    w.rock_heard
  end

  def self.with_witness(w)
    need(!@watch && ItemHandlers::UseInField[PAGER].nil?,"Ride Pager handler already occupied")
    @watch=w
    handler=proc { |item| @watch && item==PAGER && @watch.use_pager }
    ItemHandlers::UseInField.add(PAGER,handler)
    begin
      yield
    ensure
      need(ItemHandlers::UseInField[PAGER].equal?(handler),"Ride handler was overwritten")
      ItemHandlers::UseInField.remove(PAGER)
      @watch=nil
    end
  end

  module Witness
    def after_iki_platform
      @tauros=nil
      @tauros_charge=nil
      @tauros_breaks=0
      @tauros_mounts=@tauros_dismounts=0
      @tauros_rejections=0
      AlolaTaurosChargeQA.with_witness(self) do
        AlolaTaurosChargeQA.need(ItemHandlers.triggerUseInField(PAGER)==0 && @tauros.nil?,
          "Ride Pager mounted without the Hala reward")
        super
        verify_charge_corridor
      end
      AlolaTaurosChargeQA.need(position==AT && still? && $game_map.events.empty? &&
        !@tauros && @tauros_charge.nil? && ItemHandlers::UseInField[PAGER].nil? &&
        @tauros_mounts==1 && @tauros_dismounts==1 && @tauros_breaks==1 &&
        @tauros_rejections==2,"mount/charge counters, cleanup or return differ")
      File.binwrite("Data/blue-alola-tauros-charge-pass.txt",
        [ENV.fetch("BLUE_ALOLA_ROUTE03_NONCE"),MARK,@tauros_mounts,@tauros_dismounts,
         @tauros_breaks,1,@tauros_rejections,3,2,*position,0].join(","))
    end

    def use_pager
      return false unless position==AT && still? && owned_ride?(@hala_ride) &&
        !$PokemonGlobal.bicycle && !$PokemonGlobal.surfing
      if @tauros
        @tauros=nil
        @tauros_charge=nil
        @tauros_dismounts+=1
      else
        @tauros=@hala_ride
        @tauros_mounts+=1
      end
      true
    end

    def arm_charge(ride)
      return false unless position==AT && @tauros.equal?(ride) && owned_ride?(ride) &&
        $game_player.direction==8 && @tauros_charge.nil? && @tauros_breaks==0
      @tauros_charge=Object.new.freeze
      true
    end

    def rock_heard
      AlolaTaurosChargeQA.need(@tauros_reply.nil?,"duplicate rock signal")
      if @tauros && owned_ride?(@tauros) && @tauros_charge && @tauros_breaks==0
        @tauros_charge=nil
        @tauros_breaks+=1
        @tauros_reply=:cleared
      else
        @tauros_rejections+=1
        @tauros_reply=:blocked
      end
    end

    def own_rock(id,x,y,active)
      actor=RPG::Event.new(x,y)
      actor.id=id
      actor.name=active ? "Rocha provisoria Tauros" : "Bloqueio controle"
      page=actor.pages.fetch(0)
      page.graphic.character_name="AlolaNeutralReconQA"
      page.trigger=0
      page.through=false
      page.list=[RPG::EventCommand.new(0,0,[])]
      if active
        page.list.unshift(RPG::EventCommand.new(355,0,["AlolaTaurosChargeQA.rock_action"]))
      end
      Game_Event.new(6000,actor,$game_map)
    end

    def press_rock(rock,expected)
      AlolaTaurosChargeQA.need(position==AT && still? && $game_map.events[ROCK].equal?(rock),
        "wrong physical rock approach")
      @tauros_reply=nil
      $game_player.turn_up
      AlolaTaurosChargeQA.need($game_player.check_event_trigger_there([0]) && rock.starting,
        "native rocky tile Action did not start")
      settle(AT)
      AlolaTaurosChargeQA.need(@tauros_reply==expected,"charge or rock reply differs")
    end

    def tauros_collision_step(direction)
      if @native_joined_verdant
        AlolaVerdantDenProbe.door_step(direction,AT,@scene,false)
      else
        AlolaHomeNative.step(direction,AT,false)
      end
    end

    def verify_charge_corridor
      map=$game_map
      before=recon_progress
      AlolaTaurosChargeQA.need(map.events.empty? && position==AT && !$PokemonGlobal.bicycle,
        "expected a neutral plaza collision fixture")
      rock=own_rock(ROCK,14,8,true)
      control=own_rock(CONTROL,15,9,false)
      map.events[ROCK]=rock
      map.events[CONTROL]=control
      tauros_collision_step(8)
      press_rock(rock,:blocked)
      AlolaTaurosChargeQA.need(ItemHandlers.triggerUseInField(PAGER)==1 &&
        @tauros.equal?(@hala_ride) && !$PokemonGlobal.bicycle,"Ride Pager did not mount Tauros scope")
      tauros_collision_step(8)
      press_rock(rock,:blocked)
      $game_player.turn_up
      AlolaTaurosChargeQA.need(!arm_charge(@hala_ride.dup.freeze) && arm_charge(@hala_ride) &&
        !arm_charge(@hala_ride),"foreign or repeated charge input accepted")
      press_rock(rock,:cleared)
      AlolaTaurosChargeQA.need(map.events.delete(ROCK).equal?(rock) &&
        $game_player.passable?(14,9,8) && !@tauros_charge && $game_map.events[CONTROL].equal?(control),
        "native collision did not release only the authorized tile")
      tauros_collision_step(6)
      walk(8,PAST)
      walk(2,AT)
      $game_player.turn_up
      AlolaTaurosChargeQA.need(!$game_player.check_event_trigger_there([0]) &&
        ItemHandlers.triggerUseInField(PAGER)==1 && @tauros.nil? &&
        !$PokemonGlobal.bicycle && recon_progress==before,"rock retrigger, dismount or unrelated progress changed")
    ensure
      if rock && map.events.key?(ROCK)
        AlolaTaurosChargeQA.need(map.events.delete(ROCK).equal?(rock),"rock owner changed")
      end
      if control
        AlolaTaurosChargeQA.need(map.events.delete(CONTROL).equal?(control),"control owner changed")
      end
    end
  end
end
AlolaRoute03MeadowNative::Witness.prepend(AlolaTaurosChargeQA::Witness)
