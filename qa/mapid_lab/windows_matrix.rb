# W07a only: comparable synthetic routes through the real Windows engine.
module BlueMapIDMatrix
  PLANS = {"baseline" => [997, 998, 999], "extended" => [999, 1000, 10000]}.freeze
  SOURCE = [999, 1000, 10000].freeze
  SLOT = "Blue MapID Lab Synthetic"
  START = Process.clock_gettime(Process::CLOCK_MONOTONIC, :nanosecond)
  def self.now; Process.clock_gettime(Process::CLOCK_MONOTONIC, :nanosecond); end
  def self.need(ok, msg); raise(msg) unless ok; end
  def self.position; [$game_map.map_id,$game_player.x,$game_player.y]; end
  def self.home; [$PokemonGlobal.pokecenterMapId,$PokemonGlobal.pokecenterX,$PokemonGlobal.pokecenterY]; end
  def self.filename(id); format("Map%03d.rxdata",id); end
  def self.atomic(name, value)
    path=File.join(@profile,name)
    temp=path+".partial"
    need(!File.exist?(path) && !File.exist?(temp),"duplicate matrix witness")
    File.binwrite(temp,value)
    File.rename(temp,path)
  end
  # Tiny internal witness format. Avoid requiring optional default gems from
  # the bundled Windows Ruby; values are only fixed keys/labels and counters.
  def self.wire(value)
    case value
    when String
      need(value.match?(/\A[a-z0-9_-]+\z/),"unexpected witness label")
      '"' + value + '"'
    when Integer
      value.to_s
    when TrueClass, FalseClass
      value.to_s
    when Array
      "[" + value.map { |v| wire(v) }.join(",") + "]"
    when Hash
      "{" + value.map { |k,v| wire(k) + ":" + wire(v) }.join(",") + "}"
    else
      raise "unexpected witness value type"
    end
  end

  def self.witness(stage, extra={}, wait: true)
    atomic(stage+".json",wire({"token"=>@token,"mode"=>@mode,"stage"=>stage,"pid"=>Process.pid}.merge(extra)))
    return unless wait
    deadline=now + 20_000_000_000
    ack=File.join(@profile,stage+".ack")
    until File.file?(ack)
      need(now < deadline,"host did not acknowledge #{stage}")
      sleep(0.01)
    end
    need(File.binread(ack)==@token,"unexpected host acknowledgement")
  end

  def self.prepare
    stock=load_data("Data/MapInfos.rxdata")
    tiles=load_data("Data/Tilesets.rxdata").fetch(27)
    need((tiles.passages[384]&15)==0 && tiles.priorities[384]==0 && tiles.terrain_tags[384]==0,"donor floor changed")
    source=load_data("BlueMapIDFixture/MapInfos.rxdata")
    PLANS.each do |name, ids|
      need((stock.keys&ids).empty? && ids.none? { |id| File.exist?(File.join("Data",filename(id))) },
           "benchmark ID overlaps stock: #{name}")
      out=File.realpath(File.join(@profile,name))
      need(File.dirname(out).downcase==@profile.downcase,"matrix output outside scratch")
      metadata={}
      ids.each_with_index do |id,i|
        source_id=SOURCE.fetch(i)
        map=load_data(File.join("BlueMapIDFixture",filename(source_id)))
        need(map.width==16 && map.height==12 && map.events.keys.sort==([3]+(i<2 ? [1] : [])+(i>0 ? [2] : [])).sort,
             "unexpected authored geometry/events")
        map.tileset_id=27
        map.height.times { |y| map.width.times { |x| map.data[x,y,0]=384 } }
        map.events.each_value { |ev| ev.pages[0].graphic.character_name="Object_Cut" }
        [[1, i+1, 3], [2, i-1, 11]].each do |event_id,next_index,next_x|
          next unless map.events.key?(event_id)
          command=map.events.fetch(event_id).pages.fetch(0).list.fetch(0)
          need(command.code==201 && command.parameters.length==6 && command.parameters[0]==0 &&
               command.parameters[2]==next_x && command.parameters[3]==6,"unreviewed transfer command")
          command.parameters[1]=ids.fetch(next_index)
        end
        info=Marshal.load(Marshal.dump(source.fetch(source_id)))
        info.instance_variable_set(:@parent_id,i==0 ? 0 : ids.first)
        metadata[id]=info
        save_data(map,File.join(out,filename(id)))
      end
      save_data(stock.merge(metadata),File.join(out,"MapInfos.rxdata"))
    end
    witness("prepared",{"stock_maps"=>stock.size,"plans"=>PLANS},wait: false)
  end

  def self.timed
    started=now
    value=yield
    duration=now-started
    need(duration>0,"clock returned an unusable duration")
    [duration,value]
  end

  def self.render
    $scene.createSpritesets
    Graphics.transition(0)
    Graphics.update
  end

  def self.step_toward(x)
    until position[1]==x
      before=position
      direction=before[1]<x ? 6 : 4
      dx=direction==6 ? 1 : -1
      need($game_player.passable?(before[1],before[2],direction),"matrix walk blocked")
      $game_player.move_generic(direction,true)
      need(position==[before[0],before[1]+dx,before[2]],"native step missed exact tile")
      deadline=System.uptime+4
      while $game_player.moving?
        Graphics.update
        Input.update
        $game_player.update
        need(System.uptime<deadline,"native walk timeout")
      end
    end
  end

  def self.press(event_id,direction, transfer)
    event=$game_map.events.fetch(event_id)
    need(event.trigger==0 && !event.starting && !pbMapInterpreter.running?,"matrix action event unavailable")
    $game_player.turn_generic(direction)
    need($game_player.check_event_trigger_there([0]) && event.starting,"action input missed")
    interpreter=pbMapInterpreter
    interpreter.setup_starting_event
    need(interpreter.running? && interpreter.instance_variable_get(:@event_id)==event_id,"wrong interpreter event")
    deadline=System.uptime+6
    while interpreter.running? && !$game_temp.player_transferring
      Graphics.update
      interpreter.update
      need(System.uptime<deadline,"native interpreter timeout")
    end
    need(!!$game_temp.player_transferring==transfer,"unexpected action transfer state")
    if transfer
      $scene.transfer_player
      interpreter.update
      Graphics.update
    end
    need(!$game_temp.player_transferring,"native transition did not settle")
  end

  def self.state(expected, set_flag)
    need(position==expected && home==@home && $game_map.width==16 && $game_map.height==12 &&
         $game_map.events.key?(3) && $player.money==731 && $player.party.length==1 &&
         $player.party[0].species==:HAWLUCHA && $player.party[0].level==21 &&
         !!$game_self_switches[[@ids.last,3,"A"]]==set_flag &&
         !@ids.take(2).any? { |id| $game_self_switches[[id,3,"A"]] },
         "native checkpoint oracle failed: #{position}")
    { "position"=>position, "healing"=>home, "last_switch"=>set_flag }
  end

  def self.trial
    @ids=PLANS.fetch(@mode)
    info=load_data("Data/MapInfos.rxdata")
    need(@ids.all? { |id| info.key?(id) } && (@ids == PLANS["baseline"] ? !info.key?(1000) && !info.key?(10000) :
         !info.key?(997) && !info.key?(998)),"unexpected mounted matrix lane")
    saves=File.realpath(File.join(@profile,"saves"))
    need(File.dirname(saves).downcase==@profile.downcase && Dir.empty?(saves),"not a fresh synthetic save root")
    SaveData.send(:remove_const,:SAVE_DIR)
    SaveData.const_set(:SAVE_DIR,saves.freeze)
    slot=SaveData.get_full_path(SLOT)
    need(File.dirname(File.expand_path(slot)).downcase==saves.downcase,"save escaped isolated profile")
    @home=[@ids.first,11,6]
    $data_system.start_map_id,$data_system.start_x,$data_system.start_y=@home
    setup_ns,_=timed do
      Game.start_new
      render
    end
    boot_ns=now-START
    $player.money=731
    $player.party << Pokemon.new(:HAWLUCHA,21)
    pbSetPokemonCenter
    trace=[state(@home,false)]
    witness("boot",{"setup_ns"=>setup_ns,"ruby_main_to_render_ns"=>boot_ns,"checkpoint"=>trace.first})
    durations=[]
    expected=[[@ids[1],3,6],[@ids[2],3,6],[@ids[1],11,6],[@ids[0],11,6]]
    [[11,1,6],[11,1,6],[3,2,4],[3,2,4]].each_with_index do |(x, event_id, direction), i|
      step_toward(x)
      ns,_=timed { press(event_id,direction,true) }
      durations << ns
      trace << state(expected.fetch(i),i>=2)
      next unless i==1
      step_toward(5)
      press(3,8,false)
      trace << state([@ids.last,5,6],true)
      need(Game.save(SLOT,safe:true) && File.file?(slot) && File.size(slot)>100,"native lab checkpoint save failed")
    end
    reload_ns,_=timed do
      snapshot=SaveData.read_from_file(slot)
      need(snapshot.is_a?(Hash),"native checkpoint slot unrecognized")
      SaveData.mark_values_as_unloaded
      Game.load(snapshot)
      render
    end
    trace << state([@ids.last,5,6],true)
    # Repeated direct reads *after* the traversal: not claimed to cold-cache.
    file_load=[]
    3.times do
      @ids.each do |id|
        ns,loaded=timed { load_data(File.join("Data",filename(id))) }
        need(loaded.width==16 && loaded.height==12 && loaded.events.key?(3),"native map deserialization mismatch")
        file_load << ns
      end
    end
    witness("route",{"transfers_ns"=>durations, "warm_map_load_ns"=>file_load,"checkpoint_reload_ns"=>reload_ns,
                     "trace"=>trace,"synthetic_save_bytes"=>File.size(slot)})
  end

  def self.run
    @profile=File.realpath(ENV.fetch("BLUE_MAPID_PROFILE"))
    @mode=ENV.fetch("BLUE_MAPID_MODE")
    @token=ENV.fetch("BLUE_MAPID_NONCE")
    need(@token.match?(/\A[0-9a-f]{32}\z/),"invalid trial provenance")
    if @mode=="prepare"
      prepare
      return
    end
    Game.initialize
    need(Settings::LANGUAGES.size<=1,"language selector unsupported")
    Game.set_up_system
    trial
  end
end

begin
  $DEBUG=false
  MessageTypes.load_default_messages if File.file?("Data/messages_core.dat")
  module BlueMapIDMatrixNoModal
    def error(message); raise RuntimeError,message; end
    def pluginErrorMsg(name,script); raise($! || "Plugin failed: #{name}/#{script}"); end
  end
  PluginManager.singleton_class.prepend(BlueMapIDMatrixNoModal)
  PluginManager.runPlugins
  BlueMapIDMatrix.run
rescue Exception => e
  text=([e.class.to_s,e.message]+Array(e.backtrace).first(10)).join("\n")
  File.binwrite(File.join(ENV.fetch("BLUE_MAPID_PROFILE"),"stage-error.txt"),text)
  warn text
  exit! 1
end
exit
