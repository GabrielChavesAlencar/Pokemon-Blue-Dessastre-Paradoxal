# Windows test only. Native movement, map events, transfers and save/load are not stubbed.
module PaldeaApprovedIntroNative
  MARKER="PALDEA_APPROVED_NATIVE_FIRST_PARTNER_OK".freeze
  DELTA={2=>[0,1],4=>[-1,0],6=>[1,0],8=>[0,-1]}.freeze
  FACTS={"none"=>[false,false,false],"mom"=>[true,false,false],
         "gear"=>[true,true,false],"intro"=>[true,true,true],
         "declined"=>[true,true,true],"partner"=>[true,true,true]}.freeze
  CHOICES={"Quer escolher Quaxly?"=>1,"Quer escolher Fuecoco?"=>0}.freeze

  module AutoClose
    private
    def pbMessage(line,*args,&block)
      answer=PaldeaApprovedIntroNative.dialogue_answer(line,args,block)
      return answer unless answer.nil?
      super
    end
  end

  def self.dialogue_answer(line,args,block)
    return nil unless @messages
    if CHOICES.key?(line)
      need(args==[["Sim","Não"],2] && !block && @choice_prompt==line,
           "Unexpected native starter choice: #{line.inspect}")
      @choice_prompt=nil
      @messages<<line
      return CHOICES.fetch(line)
    end
    allowed=PaldeaOpeningIntro::LINES.values+["Fale com sua mãe primeiro."]
    need(args.empty? && !block && allowed.include?(line),"Unexpected dialogue from native interpreter: #{line.inspect}")
    @messages<<line
    0
  end

  def self.need(check,msg)
    raise msg unless check
  end

  def self.pos
    [$game_map.map_id,$game_player.x,$game_player.y]
  end

  def self.flags(state)
    rows=PaldeaOpeningStarter.current_state($PokemonGlobal)
    now=%w[mom_met gear_ready intro].map { |k| rows[k]==true }
    need(now==FACTS.fetch(state),"Intro facts are #{now.inspect}, expected #{state} at #{pos.inspect}")
    chosen=(state=="partner")
    fact=PaldeaOpeningStarter::Fact.fact_species(rows)
    expected=chosen ? [[:FUECOCO,5]] : []
    need(fact==(chosen ? "FUECOCO" : nil) && $player.party.map { |p| [p.species,p.level] }==expected,
         "Unexpected native starter award at #{pos.inspect}: #{fact.inspect}")
    if $game_map.map_id==8000
      actors=$game_map.events.values.select { |e| PaldeaOpeningStarter::ACTORS.include?(e.name) }
      need(actors.map(&:name).sort==PaldeaOpeningStarter::ACTORS.sort &&
           actors.all? { |e| !!$game_self_switches[[8000,e.id,"A"]]==chosen },
           "Starter actors did not retain the expected visibility state")
      need(actors.all? { |e| e.character_name.to_s.empty? },
           "Claimed starter still exposes its action sprite") if chosen
    end
  end

  def self.frame
    Graphics.update
    Input.update
    $scene.update
  end

  def self.wait_engine
    limit=System.uptime+7
    idle=0
    loop do
      frame
      event_queued=$game_map.events.values.any? { |event| event.starting }
      stopped=!($game_player.moving? || $game_player.jumping? || $game_temp.player_transferring ||
                pbMapInterpreter.running? || event_queued)
      idle=stopped ? idle+1 : 0
      return if idle>=2
      need(System.uptime<limit,"Native queue timed out near #{pos.inspect}")
    end
  end

  def self.motion(d)
    need(!$DEBUG && !$game_player.through && !pbMapInterpreter.running? &&
         $game_player.passable?($game_player.x,$game_player.y,d),"Native path obstructed at #{pos.inspect}, #{d}")
    $game_player.move_generic(d,true)
    wait_engine
  end

  def self.reopen(saves,expected)
    before=PaldeaOpeningStarter.current_state($PokemonGlobal).dup
    need(SaveData::FILE_PATH==File.join(saves,"QA.rxdata") && Dir.empty?(saves),"Unexpected save destination")
    SaveData.save_to_file(SaveData::FILE_PATH)
    need(File.file?(SaveData::FILE_PATH) && File.size(SaveData::FILE_PATH)>64,"No native file written")
    old_global=$PokemonGlobal
    count=@messages.length
    data=SaveData.read_from_file(SaveData::FILE_PATH)
    $scene.send(:dispose)
    SaveData.mark_values_as_unloaded
    Game.load(data)
    $scene.send(:createSpritesets)
    Graphics.transition(0)
    wait_engine
    need(!$PokemonGlobal.equal?(old_global) && pos==expected && @messages.length==count &&
         PaldeaOpeningStarter.current_state($PokemonGlobal)==before,
         "Intro didn't survive a true save/reload")
    flags("partner")
  end

  def self.run
    profile=File.realpath(ENV.fetch("PALDEA_NATIVE_PROFILE"))
    nonce=ENV.fetch("PALDEA_NATIVE_NONCE")
    saves=File.realpath(File.join(profile,"saves"))
    need(File.basename(profile)=="paldea-native-profile" && nonce.match?(/\A[0-9a-f]{24}\z/) &&
         File.dirname(saves).downcase==profile.downcase && Dir.empty?(saves),"Not a throwaway Windows profile")
    {FILE_PATH:File.join(saves,"QA.rxdata"),SAVE_DIR:saves}.each do |name,value|
      SaveData.send(:remove_const,name) if SaveData.const_defined?(name,false)
      SaveData.const_set(name,value.freeze)
    end
    System.define_singleton_method(:data_directory) { saves }
    load "Data/paldea-native-raster.rb"
    Spriteset_Map.prepend(PaldeaApprovedRasterQA)
    load "Data/paldea-native-paldea-opening-starter.rb"
    Object.prepend(AutoClose)
    @messages=[]
    rows=File.binread(File.join(profile,"intro.tsv")).lines.map { |s| s.chomp.split("\t") }
    need(rows.count { |r| r.first=="action" }==7 && rows.count { |r| r.first=="touch" }==3 &&
         rows.count { |r| r.first=="save" }==1,"Incomplete verified itinerary")
    SaveData.initialize_bootup_values
    # Adjust only the entry coordinates of this isolated New Game. No story flags, inventory or party fabricated.
    $data_system.start_map_id,$data_system.start_x,$data_system.start_y=8027,13,13
    Game.start_new
    $DEBUG=false
    need(pos==[8027,13,13] && $player.party.empty?,"New Game did not begin upstairs with an empty party")
    flags("none")
    $scene.send(:createSpritesets)
    Graphics.transition(0)
    wait_engine
    walked=triggers=loaded=0
    rows.each do |op,*cols|
      File.binwrite(File.join(profile,"stage.txt"),"#{op} #{pos.inspect} #{cols.inspect}")
      case op
      when "walk"
        d,*expected=cols.map { |s| Integer(s,10) }
        motion(d)
        need(pos==expected,"Missed native route waypoint #{expected.inspect}, got #{pos.inspect}")
        walked+=1
      when "action","touch"
        d,mid,x,y,owner,eid,ex,ey=cols.first(8).map { |s| Integer(s,10) }
        label,state=cols.last(2)
        e=$game_map.events[eid]
        dx,dy=DELTA.fetch(d)
        need($game_map.map_id==owner && [$game_player.x+dx,$game_player.y+dy]==[ex,ey] &&
             e && [e.x,e.y]==[ex,ey] && e.name==label && e.trigger==(op=="action" ? 0 : 1),
             "Fixture did not target the deployed event #{label}")
        @choice_prompt={"declined"=>"Quer escolher Quaxly?","partner"=>"Quer escolher Fuecoco?"}[state] if owner==8000
        if op=="action"
          $game_player.turn_generic(d)
          need($game_player.check_event_trigger_there([0]),"Native interact didn't queue #{label}")
          wait_engine
        else
          motion(d)
        end
        need(pos==[mid,x,y],"Transfer for #{label} reached #{pos.inspect}, expected #{[mid,x,y].inspect}")
        need(@choice_prompt.nil?,"Native partner offer did not present its choice")
        flags(state)
        triggers+=1
      when "save"
        flags("partner")
        reopen(saves,cols.map { |s| Integer(s,10) })
        loaded+=1
      else
        raise "Unknown fixture step"
      end
    end
    flags("partner")
    need(@messages==["Fale com sua mãe primeiro.",*[:mom,:gear,:clavell].map { |k| PaldeaOpeningIntro::LINES.fetch(k) },
                     *CHOICES.keys] && walked>30 && triggers==10 && loaded==1 && Dir.children(saves)==["QA.rxdata"],
         "Incomplete native sequence: #{@messages.inspect} #{walked}/#{triggers}/#{loaded}")
    line=[nonce,MARKER,walked,triggers,loaded,@messages.length].join("\t")
    File.binwrite("Data/paldea-native-intro-witness.tsv",line+"\n")
    puts "#{MARKER} #{walked} #{triggers} #{loaded}"
  end
end
