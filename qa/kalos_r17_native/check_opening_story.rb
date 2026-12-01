# Hosted discardable Game.exe only. Inputs to messages are scripted; party
# creation, action-trigger events and conditional transfers are native.
module KalosR17DryWindowsProof
  MARKER = "KALOS_OPENING_STARTER_LETTER_R02_NATIVE_OK:1_STARTER_2_DENIALS_2_TRANSFERS"
  HOME, PLAZA, R02 = 297, 298, 299

  def self.need(value, why)
    raise "Kalos starter fixture: #{why}" unless value
  end

  def self.run
    scratch = File.realpath(ENV.fetch("KALOS_R17_DRY_OVERLAY"))
    need(File.basename(scratch)=="kalos-opening-story-overlay" && !defined?(BlueKalosOpening), "wrong isolated scope")
    load File.join(scratch,"KalosOpeningStory.rb")
    BlueKalosOpening.singleton_class.attr_accessor :fixture_pick, :fixture_confirm, :fixture_messages
    BlueKalosOpening.fixture_messages = []
    def BlueKalosOpening.pbMessage(message, options=nil, *_rest)
      fixture_messages << [message, options]
      options ? fixture_pick : nil
    end
    def BlueKalosOpening.pbConfirmMessage(message)
      fixture_messages << [message, :confirmation]
      fixture_confirm
    end
    SaveData.initialize_bootup_values
    need(BlueRegionStart.request_initial("DECADES"),"neutral original game start absent")
    Game.start_new
    need(!Input.press?(Input::CTRL),"debug bypass not allowed")
    $game_system.encounter_disabled=true
    $player.party.clear
    $PokemonGlobal.blue_regions={"version"=>1,"initial"=>"KALOS","current"=>"KALOS","kalos_opening"=>{}}
    need(BlueKalosOpening.flags=={},"could not seed fixture-only region state")
    BlueKalosOpening.fixture_pick = 3 # the fourth authored option: cancel.
    BlueKalosOpening.fixture_confirm = false
    action(PLAZA,11,9,4,101)
    need($player.party.empty? && BlueKalosOpening.flags.empty?,"cancel granted content")
    touch(PLAZA,13,1,8,2,nil)
    BlueKalosOpening.fixture_pick = 0
    action(PLAZA,11,9,4,101)
    need($player.party.empty? && BlueKalosOpening.flags.empty?,"declined confirmation granted content")
    BlueKalosOpening.fixture_confirm = true
    action(PLAZA,11,9,4,101)
    flags=BlueKalosOpening.flags
    partner=$player.party.first
    need($player.party.size==1 && partner.species==:CHESPIN && partner.level==5 &&
         flags["starter"]=="CHESPIN" && flags["letter_received"]==true &&
         flags["letter_delivered"]!=true,"native grant or receive flag missing")
    options=BlueKalosOpening.fixture_messages.map(&:last).select { |candidate| candidate.is_a?(Array) }
    need(options.size==3 && options.all? { |entries| entries.length==4 },"wrong choice set")
    action(PLAZA,11,9,4,101)
    need($player.party==[partner],"second NPC use replaced or duplicated party")
    touch(PLAZA,13,1,8,2,nil)
    action(HOME,5,4,8,101)
    need(flags["letter_delivered"]==true && BlueKalosOpening.route2_open?,"native mother action did not deliver letter")
    touch(PLAZA,13,1,8,2,[R02,12,23])
    # Retain authorized previous progress but temporarily remove able party;
    # native return requires neither. No movement bypass or actual save.
    $player.party.clear
    need(!BlueKalosOpening.route2_open?,"forward gate should still need an able partner")
    touch(R02,12,23,2,1,[PLAZA,13,1])
    $player.party << partner
    File.write(File.join(scratch,"native-proof.txt"),MARKER)
  end

  def self.scene_at(map,x,y)
    $map_factory.setup(map) unless $game_map.map_id==map
    $game_player.moveto(x,y)
    $game_map.events.each_value(&:clear_starting)
    scene,old=Scene_Map.new,$scene
    begin
      $scene=scene
      scene.send(:createSpritesets)
      yield scene
    ensure
      scene.send(:disposeSpritesets)
      $scene=old
    end
  end

  def self.frame(scene)
    Graphics.update
    Input.update
    scene.update
  end

  def self.action(map,x,y,dir,id)
    scene_at(map,x,y) do |scene|
      count=BlueKalosOpening.fixture_messages.length
      event=$game_map.events[id]
      $game_player.turn_generic(dir)
      need(event && event.trigger==0 && $game_player.check_event_trigger_there([0]) &&
           event.starting,"native action trigger #{map}/#{id} did not start")
      deadline=System.uptime+8
      loop do
        frame(scene)
        break if BlueKalosOpening.fixture_messages.length>count &&
                 !event.starting && !$game_system.map_interpreter.running?
        need(System.uptime<deadline,"native action #{map}/#{id} failed to finish")
      end
    end
  end

  def self.touch(map,x,y,dir,id,expected)
    scene_at(map,x,y) do |scene|
      event=$game_map.events[id]
      need(event && event.trigger==1,"native R2 touch missing")
      count=BlueKalosOpening.fixture_messages.length
      $game_player.move_generic(dir,true)
      pending=System.uptime+4
      until event.starting || System.uptime>=pending
        break unless $game_player.moving? || $game_player.jumping?
        Graphics.update
        $game_player.update
      end
      need(event.starting,"physical R2 step did not start touch")
      deadline=System.uptime+8
      loop do
        frame(scene)
        if expected
          break if [$game_map.map_id,$game_player.x,$game_player.y]==expected &&
                   !$game_player.moving? && !$game_player.jumping?
        else
          need($game_map.map_id==map,"unauthorized R2 transfer")
          break if BlueKalosOpening.fixture_messages.length==count+1 &&
                   !event.starting && !$game_system.map_interpreter.running?
        end
        need(System.uptime<deadline,"native R2 gate did not settle")
      end
    end
  end
end
