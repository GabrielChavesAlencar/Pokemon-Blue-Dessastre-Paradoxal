# Private hosted runtime only. No title/region-travel alteration or saved game.
module KalosR17DryWindowsProof
  MARKER = "KALOS_OPENING_11_NATIVE_OK:STARTER_LETTER_CENTER_GYM_CONNECTED"
  ARITY = {"W"=>4,"T"=>9,"D"=>5,"A"=>5,"H"=>5,"C"=>3}.freeze
  DIRS = {2=>[0,1],4=>[-1,0],6=>[1,0],8=>[0,-1]}.freeze
  SEQUENCE = %w[QUARTO TERREO VANIVILLE R01 AQUACORDE R01 VANIVILLE TERREO VANIVILLE R01 AQUACORDE R02 FLORESTA R03 SANTALUNE CENTRO SANTALUNE GINASIO SANTALUNE].freeze
  COUNTS = {"W"=>282,"T"=>18,"D"=>1,"A"=>3,"H"=>1,"C"=>1}.freeze

  def self.need(ok, why)
    raise "Kalos opening 11-map fixture: #{why}" unless ok
  end

  def self.point
    [$game_map.map_id,$game_player.x,$game_player.y]
  end

  def self.trace(label)
    File.open(@trace,"a") { |f| f.puts(label) }
  end

  def self.frame(scene)
    Graphics.update
    Input.update
    scene.update
  end

  def self.run
    scratch=File.realpath(ENV.fetch("KALOS_R17_DRY_OVERLAY"))
    need(File.basename(scratch)=="kalos-full-opening-overlay" && !defined?(BlueKalosOpening),"wrong isolated scope")
    @trace=File.join(scratch,"stage-proof.txt")
    # v21.1 bundled mkxp may not provide system JSON; reuse the shipped
    # small strict parser, which is already stored in the real Blue title.
    bundle=BlueSinnohQA.parse_json(File.binread(File.join(scratch,"manifest.qa.json")))
    ids=bundle.fetch("names")
    need(ids.keys.sort==SEQUENCE.uniq.sort && ids.values.uniq.size==11 &&
         ids.values.all? { |v| v.is_a?(Integer) && v.between?(1,441) } &&
         bundle["sequence"]==SEQUENCE && bundle["counts"]==COUNTS &&
         bundle["start"]==[ids.fetch("QUARTO"),2,1],"unexpected detached manifest")
    itinerary=File.readlines(File.join(scratch,"itinerary.csv"),chomp:true).map do |row|
      op,*fields=row.split(",")
      need(ARITY[op]==fields.length,"unexpected itinerary row")
      [op,fields.map { |v| Integer(v,10) }]
    end
    need(ARITY.keys.all? { |op| itinerary.count { |ty,_| ty==op }==COUNTS[op] } &&
         itinerary.select { |op,_| op=="T" }.map { |_,row| row[5] }==SEQUENCE.drop(1).map { |m| ids.fetch(m) },
         "wrong itinerary or map coverage")
    trace("BOOT")
    load File.join(scratch,"KalosOpeningStory.rb")
    BlueKalosOpening.singleton_class.attr_accessor :fixture_messages
    BlueKalosOpening.fixture_messages=[]
    def BlueKalosOpening.pbMessage(message, options=nil, *_rest)
      fixture_messages << message
      options ? 0 : nil
    end
    def BlueKalosOpening.pbConfirmMessage(message)
      fixture_messages << message
      true
    end
    SaveData.initialize_bootup_values
    need(BlueRegionStart.request_initial("DECADES"),"neutral base cannot start")
    Game.start_new
    need(!Input.press?(Input::CTRL),"debug bypass disallowed")
    $game_system.encounter_disabled=true
    $player.party.clear
    real_state=BlueRegions.new_state("KALOS")
    $PokemonGlobal.blue_regions=real_state
    # This one initial QA placement is not an implemented title selector.
    home=bundle["start"]
    $map_factory.setup(home[0])
    $game_player.moveto(*home[1,2])
    scene,old=Scene_Map.new,$scene
    seen=[point[0]]
    partner=nil
    nurse=nil
    begin
      $scene=scene
      scene.send(:createSpritesets)
      itinerary.each do |op,row|
        need(point==row[0,3],"discontinuous location before #{op}")
        case op
        when "W" then walk(scene,*row)
        when "T"
          transfer(scene,row)
          seen << point[0]
          trace("ENTER "+SEQUENCE.fetch(seen.length-1))
        when "D"
          need(!BlueKalosOpening.route2_open? && partner,"bad letter-gate fixture")
          transfer(scene,row,deny:true)
          trace("R02_DENIED_BEFORE_LETTER")
        when "A"
          action(scene,row)
          flags=BlueKalosOpening.flags
          if point[0]==ids["AQUACORDE"]
            partner=$player.party.first
            need($player.party==[partner] && partner && partner.species==:CHESPIN &&
                 partner.level==5 && flags["starter"]=="CHESPIN" && flags["letter_received"]==true &&
                 flags["letter_delivered"]!=true,"native starter or Aquacorde letter missing")
            trace("STARTER_AND_LETTER_RECEIVED")
          elsif partner
            need($player.party==[partner] && flags["letter_delivered"]==true &&
                 BlueKalosOpening.route2_open?,"mother did not open route")
            trace("LETTER_DELIVERED")
          else
            need($player.party.empty? && flags.empty?,"intro mother prematurely granted progress")
          end
        when "H"
          need($player.party==[partner] && partner && partner.totalhp>1 &&
               point[0]==ids["CENTRO"],"no actual partner or Center")
          partner.hp=1
          action(scene,row)
          nurse=[$game_map.map_id,$game_player.x,$game_player.y,$game_player.direction]
          need(partner.hp==partner.totalhp && BlueRegionalRespawn.checkpoint==nurse,
               "nurse did not heal and set native checkpoint")
          trace("CENTER_NATIVE_HEAL_AND_CHECKPOINT")
        when "C"
          need(point[0]==ids["SANTALUNE"] && nurse && BlueRegionalRespawn.checkpoint==nurse &&
               $player.party==[partner] && BlueKalosOpening.regional_state.equal?(real_state) &&
               !$PokemonGlobal.blue_regions.key?("regional_pokecenter_owner"),
               "return lost native checkpoint or claimed unsupported regional respawn")
        end
      end
    ensure
      scene.send(:disposeSpritesets)
      $scene=old
    end
    need(seen==SEQUENCE.map { |name| ids.fetch(name) },"did not traverse all planned authored maps")
    File.write(File.join(scratch,"native-proof.txt"),MARKER)
  end

  def self.walk(scene,map,x,y,dir)
    dx,dy=DIRS.fetch(dir)
    need($game_player.passable?(x,y,dir),"blocked authored step at #{map}/#{x},#{y}")
    $game_player.move_generic(dir,true)
    deadline=System.uptime+3
    while $game_player.moving? || $game_player.jumping?
      frame(scene)
      need(System.uptime<deadline,"step did not settle")
    end
    need(point==[map,x+dx,y+dy],"step landed at wrong location")
  end

  def self.event_facing(scene,map,x,y,id,dir,trigger)
    event=$game_map.events[id]
    dx,dy=DIRS.fetch(dir)
    need(event && event.trigger==trigger && [event.x,event.y]==[x+dx,y+dy],
         "missing native event #{map}/#{id}")
    event
  end

  def self.action(scene,row)
    map,x,y,id,dir=row
    event=event_facing(scene,*row,0)
    count=BlueKalosOpening.fixture_messages.size
    $game_player.turn_generic(dir)
    need($game_player.check_event_trigger_there([0]) && event.starting,"action did not start")
    deadline=System.uptime+8
    loop do
      frame(scene)
      break if BlueKalosOpening.fixture_messages.size>count && !event.starting &&
               !$game_system.map_interpreter.running?
      need(System.uptime<deadline,"action did not finish: #{map}/#{id}")
    end
    need(point==row[0,3],"action moved player")
  end

  def self.transfer(scene,row,deny:false)
    map,x,y,id,dir,dest,tx,ty,facing=row
    event=event_facing(scene,map,x,y,id,dir,1)
    count=BlueKalosOpening.fixture_messages.size
    $game_map.events.each_value(&:clear_starting)
    $game_player.move_generic(dir,true)
    deadline=System.uptime+4
    until event.starting || System.uptime>=deadline
      break unless $game_player.moving? || $game_player.jumping?
      Graphics.update
      $game_player.update
    end
    need(event.starting,"native step did not start touching #{map}/#{id}")
    deadline=System.uptime+8
    loop do
      frame(scene)
      if deny
        need(point[0]==map,"R02 opened before letter delivered")
        break if BlueKalosOpening.fixture_messages.size==count+1 && !event.starting &&
                 !$game_system.map_interpreter.running? && !$game_player.moving?
      else
        break if point==[dest,tx,ty] && $game_player.direction==facing &&
                 !$game_player.moving? && !$game_player.jumping?
      end
      need(System.uptime<deadline,"native passage did not settle around #{map}/#{id}")
    end
    if deny && point!=[map,x,y]
      dx,dy=DIRS.fetch(dir)
      need(point==[map,x+dx,y+dy],"denial did not remain on adjacent touch")
      walk(scene,map,x+dx,y+dy,{2=>8,4=>6,6=>4,8=>2}.fetch(dir))
    end
    need(!deny || point==[map,x,y],"could not walk away from closed gate")
  end
end
