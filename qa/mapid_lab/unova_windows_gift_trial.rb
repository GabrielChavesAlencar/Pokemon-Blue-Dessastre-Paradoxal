module BlueUnova992Gift
  Q=BlueMapIDComposedQA
  module Choices
    def pbMessage(_line,options,_default)
      BlueUnova992Gift.choice(options)
    end
  end

  def self.choice(options)
    Q.require!(options==[:SNIVY,:TEPIG,:OSHAWOTT].map { |x| GameData::Species.get(x).name }+[_INTL("Voltar")],
               "native physical gift did not offer the correct options")
    @called+=1
    @answer
  end

  def self.act(gift)
    $game_player.turn_up
    Q.require!($game_player.check_event_trigger_there([0]) && gift.starting,
               "Action did not activate the gift at (8,5)")
    called=0
    trace=TracePoint.new(:call) do |point|
      if point.self.equal?(BlueUnovaMapIDPhysicalGift) && point.method_id==:play
        Q.require!(pbMapInterpreter.instance_variable_get(:@event_id)==gift.id,
                   "starter was not invoked by the actual bedroom interpreter")
        called+=1
      end
    end
    limit=System.uptime+20
    trace.enable do
      until called==1 && !pbMapInterpreterRunning? && !gift.starting
        BlueUnova992Agent.pump_field
        Q.require!(System.uptime<limit,"physical gift Action did not finish")
      end
    end
  end

  def self.run(saves)
    scene=Scene_Map.new
    $scene=scene
    scene.createSpritesets
    Graphics.transition(0)
    BlueUnova992Agent.settle_field
    gift=$game_map.events.fetch(2)
    @called=0
    BlueUnovaMapIDPhysicalGift.singleton_class.prepend(Choices)
    @answer=3
    act(gift)
    Q.require!($player.party.empty? && BlueMapIDLabRegionalStart.prologue_pending?("UNOVA"),
               "cancel changed the party or advanced the prologue")
    @answer=1
    act(gift)
    mon=$player.party.first
    Q.require!(mon && mon.species==:TEPIG && mon.level==5 && $player.party.length==1,
               "native gift did not grant the chosen Tepig only")
    id=mon.personalID
    act(gift)
    Q.require!(@called==2 && $player.party.map(&:personalID)==[id] &&
      BlueMapIDLabRegionalStart.prologue_in_progress?("UNOVA") &&
      !BlueMapIDLabRegionalStart.prologue_pending?("UNOVA") && Dir.empty?(saves),
      "repeat leaked a starter, new menu, or save")
    puts "UNOVA_WINDOWS_PHYSICAL_GIFT_OK map=4000 cancel=1 grant=TEPIG level=5 repeat=blocked writes=0"
  ensure
    scene.dispose if scene
  end
end
