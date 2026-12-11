# frozen_string_literal: true
require_relative "alola_route01_primary_spearow_event"

module BlueAlolaPrimaryRescue
  HA=BlueAlolaFirstHauPrimary
  BATTLE=BlueAlolaPrimarySpearow
  ENTRY=BlueAlolaPrimaryNebbyEntry
  CAST={3=>["ponte",9,14],4=>["protecao",9,15],5=>["Nebby",13,14],6=>["Tapu Koko",15,14]}.freeze
  V01_CAST={5=>["ponte",41,20,""],6=>["protecao",41,21,""],
    7=>["Nebby",42,21,"AlolaV01Nebby"],8=>["Tapu Koko",42,19,"AlolaV01TapuKoko"]}.freeze
  V01_MOVES=[[-1,3,"shield"],[7,1,"fall"],[8,1,"arrive"],[-1,2,"finish"]].freeze
  PRIMARY_MOVES=[[-1,3,"shield"],[5,1,"fall"],[6,2,"arrive"],[-1,2,"finish"]].freeze
  PREFIX="Alola QA: resgate - "
  NS="BlueAlolaPrimaryRescue"

  class << self
    attr_reader :signals, :finished

    def reset_probe_witness
      @signals=[]
      @finished=nil
    end

    def valid_commands?(list)
      pattern=[355,111,*([225,355,106]*3),*([209,210,355]*4),412,0]
      return false unless list && list.map(&:code)==pattern
      return false unless list[0].parameters==[ENTRY::CALL] &&
        list[1].parameters==[12,"#{NS}.begin_from_event"] && list[-1].parameters==[]
      (2..4).all? do |power|
        at=2+(power-2)*3
        list[at].parameters==[power,5,12] && list[at+1].parameters==["#{NS}.pulse(#{power})"] &&
          list[at+2].parameters==[12]
      end && (ENTRY.layout==:v01 ? V01_MOVES : PRIMARY_MOVES).each_with_index.all? do |(target,motion,call),i|
        at=11+i*3
        dest,route=list[at].parameters
        dest==target && route && !route.repeat && !route.skippable &&
          route.list.map(&:code)==[motion,0] && route.list.all? { |step| step.parameters==[] } &&
          list[at+1].parameters==[] && list[at+2].parameters==["#{NS}.#{call}"]
      end
    end

    def begin_from_event
      return false unless ENTRY.owned? && HA.position==ENTRY.place
      return false if @rule && @map.equal?($game_map)
      cast={}
      layout=ENTRY.layout
      rows=layout==:v01 ? V01_CAST : CAST
      rows.each do |id,(name,x,y,sprite)|
        event=$game_map.events[id]
        return false unless event && event.id==id && [event.x,event.y]==[x,y] &&
          event.name==PREFIX+name && event.character_name==(sprite || ENTRY::CHARACTER) &&
          event.trigger==0 && event.through && event.list&.map(&:code)==[0]
        cast[id]=event
      end
      work=BATTLE.take_rescue
      return false unless work
      @map=$game_map
      @actor=pbMapInterpreter.get_self
      @rule,@token=work
      @cast=cast
      @layout=layout
      @bag=Marshal.dump($bag)
      @hau=HA.receipt
      @signals=[]
      @finished=nil
      true
    end

    def owned_frame?
      @rule && @map.equal?($game_map) && pbMapInterpreter.running? &&
        pbMapInterpreter.get_self.equal?(@actor) && @map.events[@actor.id].equal?(@actor) &&
        @cast.all? { |id,actor| @map.events[id].equal?(actor) } &&
        @hau.equal?(HA.receipt) && !$game_temp.player_transferring
    end

    def witnessed(role,signal,proof)
      HA.need(owned_frame? && proof &&
        @rule.observe(scene:@token,site:AlolaNebbyRescue::SITE,actor:role,signal:signal),
        "Nebby rescue #{signal} missing owned movement or out of order")
      @signals << signal
    end

    def pulse(power)
      signal={2=>:shake_1,3=>:shake_2,4=>:shake_3}.fetch(power)
      witnessed(:BRIDGE,signal,HA.position==ENTRY.place &&
        $game_screen.instance_variable_get(:@shake_power)==power &&
        $game_screen.instance_variable_get(:@shake_duration).positive?)
    end

    def shield
      witnessed(:PLAYER,:shield,HA.position==shield_position)
    end

    def shield_position
      @layout==:v01 ? [6028,42,23] : [6028,12,14]
    end

    def fall
      event=@cast[@layout==:v01 ? 7 : 5]
      expected=@layout==:v01 ? [42,22] : [13,15]
      witnessed(:NEBBY,:collapse,HA.position==shield_position && [event.x,event.y]==expected)
    end

    def arrive
      event=@cast[@layout==:v01 ? 8 : 6]
      expected=@layout==:v01 ? [42,20] : [14,14]
      witnessed(:TAPU_KOKO,:rescue,HA.position==shield_position && [event.x,event.y]==expected)
    end

    def reward_context?(rule,token)
      rule.equal?(@rule) && token.equal?(@token) && @signals==AlolaNebbyRescue::SEQUENCE.map(&:first)
    end

    def finish
      HA.need(owned_frame? && @rule.stage==:rescued &&
        HA.position==ENTRY.place &&
        @signals==AlolaNebbyRescue::SEQUENCE.map(&:first) && Marshal.dump($bag)==@bag,
        "native rescue did not return correctly or changed the inventory")
      # The return walk faces west. Face the owned actor again before offering its item.
      $game_player.turn_up if @layout==:v01
      if defined?(BlueAlolaPrimaryNebbyReward)
        outcome=BlueAlolaPrimaryNebbyReward.deliver(@rule,@token)
        HA.need(outcome==:gifted,"Sparkling Stone not delivered: #{outcome}")
      end
      @finished=@signals.dup.freeze
      @rule=@token=@map=@actor=@cast=@bag=@hau=@layout=nil
      true
    end
  end
end
