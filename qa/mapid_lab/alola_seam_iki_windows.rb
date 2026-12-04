# AP06g Windows scratch runtime. No saved event or external call.
require_relative "alola_seam_iki_gate"
module AlolaIkiSeamNative
  class Witness
    attr_reader :roundtrip, :cold_controls, :untouched_caps
    def initialize(scene, saves)
      @scene,@saves,@factory=scene,saves,$map_factory
      @roundtrip=@cold_controls=@untouched_caps=0
      @installed=[]
      @proof=AlolaIkiSeamGate::Proof.new
    end
    def need(ok,msg)
      raise "AP06g: #{msg}" unless ok
    end
    def position
      [$game_map.map_id,$game_player.x,$game_player.y]
    end
    def stable?
      $scene.equal?(@scene) && $map_factory.equal?(@factory) &&
        !$game_player.through && !$game_temp.player_transferring && !pbMapInterpreter.running?
    end
    def step(direction,expect,allowed=true)
      before=position
      need(stable?,"map/scene drift before step #{before.inspect}")
      need($game_player.passable?(before[1],before[2],direction)==allowed,"passage drift #{before.inspect}/#{direction}")
      $game_player.move_generic(direction,true)
      settled(expect)
    end
    def settled(expect)
      until_at=System.uptime+10
      quiet=0
      loop do
        Graphics.update
        Input.update
        @scene.update
        need(System.uptime<until_at,"engine did not settle to #{expect.inspect} from #{position.inspect}")
        match=position==expect && !$game_player.moving? && !$game_player.jumping? &&
          stable? && !$game_map.events.values.any?(&:starting)
        quiet=match ? quiet+1 : 0
        break if quiet>=3
      end
    end
    def straight_y(y)
      mid,x,cur=position
      (y-cur).abs.times do
        delta=y>cur ? 1 : -1
        cur+=delta
        step(delta>0 ? 2 : 8,[mid,x,cur])
      end
    end
    def route_cap!
      need(position==[6010,7,5] && @proof.stage==:sealed && !($game_map.events.key?(1)),
           "cold control has open event or wrong approach")
      straight_y(1)
      step(8,[6010,7,1],false)
      straight_y(5)
      @cold_controls+=1
    end
    def remote_cap!(map_id,origin,stop,direction)
      before=position
      need(stable? && before.first==map_id,
           "unrelated cap queried in the wrong native map/scene")
      need($game_map.events.values.none? { |e| [e.x,e.y]==origin || [e.x,e.y]==stop },
           "unrelated cap unexpectedly gained an event")
      need(!$game_player.passable?(*origin,direction) && position==before && stable?,
           "unrelated cap gained passage or changed the live player")
      @untouched_caps+=1
    end
    def outer_route_cap!
      need(position==[6010,7,2],"unrelated route cap cannot start from unexpected spawn")
      remote_cap!(6010,[32,24],[33,24],6)
    end
    def native_started(witness,battle)
      @proof.bind!(witness,battle)
    end
    def native_returned(witness,attempt)
      @proof.authorize!(witness,attempt)
    end
    def active_touch
      need(@touch.nil? && @expected && @instanced,"unowned/duplicate native touch")
      current=pbMapInterpreter.get_self
      map,ev=@instanced
      need($game_map.equal?(map) && map.events[1].equal?(ev) && ev.equal?(current) &&
           pbMapInterpreter.running? && position==@expected && ev.trigger==1,
           "not the current native event, map or entered tile")
      @touch=position
    end
    def take_native_leg(direction)
      from=position
      leg=@proof.departure!(from,direction)
      source=$game_map
      need(!source.events.key?(1) && stable? && @expected.nil?,"direction already has an owned event")
      need(!$game_player.passable?(leg[1][1],leg[1][2],direction),"landing-side physical cap no longer solid")
      @expected=leg[1]
      @touch=nil
      event=RPG::Event.new(*leg[1][1..])
      event.id=1
      event.name="AP06g disposable south-north seam"
      page=event.pages.fetch(0)
      page.through=true
      page.trigger=1
      page.list=[RPG::EventCommand.new(355,0,["AlolaIkiSeamNative.touch"]),
                 RPG::EventCommand.new(201,0,[0,*leg[3],direction,0]),
                 RPG::EventCommand.new(0,0,[])]
      live=Game_Event.new(from[0],event,source)
      @instanced=[source,live]
      @installed << @instanced
      source.events[1]=live
      AlolaIkiSeamNative.with_active(self) { step(direction,leg[3]) }
      @proof.arrival!(@touch,position,$game_player.direction)
      need(!File.exist?("Data/Map6028.rxdata"),"unowned Mahalo became mounted")
      need(Dir.empty?(@saves),"unexpected scratch files after native arrival #{position.inspect}: #{Dir.children(@saves).sort.inspect}")
    ensure
      @instanced=@expected=nil
    end
    def roundtrip!(goal)
      need(@proof.decision==goal && @proof.stage==:can_leave && position==[6010,7,5] &&
           @cold_controls==2,"native result or two cold controls absent")
      straight_y(2)
      outer_route_cap!
      take_native_leg(8)
      need(position==[6000,14,24] && $game_player.direction==8 &&
           !$game_map.events.key?(1),"one-tile inward landing bounced/overlapped")
      # AP02b already walked this independent cap. Check its native collision
      # again here without a detour that advances the stock autosave cadence.
      remote_cap!(6000,[14,1],[14,0],8)
      take_native_leg(2)
      need(position==[6010,7,2] && $game_player.direction==2 && @proof.stage==:complete &&
           @untouched_caps==2,"Iki and Rota 1 did not complete verified roundtrip")
      @roundtrip=1
    end
    def retouched_caps!
      need(position==[6010,7,2] && @installed.empty? && !$game_map.events.key?(1),
           "retained route event after cleanup")
      straight_y(1)
      step(8,[6010,7,1],false)
      straight_y(2)
      outer_route_cap!
    end
    def dispose!
      @proof.invalidate!
      @installed.reverse_each do |map,event|
        need(map.events[1].equal?(event),"event ownership drift; do not overwrite map state")
        map.events.delete(1)
      end
      @installed.clear
      need(!AlolaIkiSeamNative.active,"active native touch escaped scratch")
      need(Dir.empty?(@saves),"scratch files survived cleanup: #{Dir.children(@saves).sort.inspect}")
    end
  end
  def self.active
    @active
  end
  def self.with_active(probe)
    raise "AP06g stale scoped touch" if @active
    @active=probe
    begin
      yield
    ensure
      @active=nil
    end
  end
  def self.touch
    raise "AP06g no active scratch touch" unless @active
    @active.active_touch
  end
end
