# Actual northeast Reflection exit and Shalour arrival, isolated Windows.
module KalosReflectionShalourWindowsProof
  MARKER="KALOS_WINDOWS_REFLECTION_SHALOUR_NATIVE_OK:NE_STAIRS_EAST_GALLERY_SHALOUR_FOUR_TRANSFERS"
  COUNTS={"W"=>142,"T"=>4,"E"=>1,"S"=>1}.freeze
  ARITY={"W"=>4,"T"=>9,"E"=>5,"S"=>5}.freeze
  WINS=%w[glittering_flare_entrance glittering_flare_lower glittering_flare_pair].freeze
  PRIOR=%w[sycamore_won sycamore_partner r07_snorlax_result glittering_fossil].freeze

  def self.check(ok,msg); raise "Kalos Reflection Shalour Windows QA: #{msg}" unless ok; end
  def self.at; [$game_map.map_id,$game_player.x,$game_player.y]; end
  def self.trace(s); File.open(@trace,"a") { |f| f.puts(s) }; end
  def self.mode; @mode; end

  def self.run
    work=File.realpath(ENV.fetch("RUNNER_TEMP"))
    root=File.realpath(ENV.fetch("KALOS_WINDOWS_REFLECTION_SHALOUR_RESULT"))
    game=File.realpath(Dir.pwd)
    check(ENV.fetch("GITHUB_ACTIONS")=="true" && ENV.fetch("RUNNER_ENVIRONMENT")=="github-hosted" &&
      root==File.join(work,"Kalos-Windows-QA-result") && game==File.join(work,"Kalos-Windows-Stock") &&
      !defined?(BlueKalosReflection) && !defined?(BlueRegions),"new standalone Windows QA only")
    @trace=File.join(root,"stages.txt")
    trace("STOCK_WINDOWS_BOOT_GAME_SETUP_COMPLETE")
    id_rows=File.readlines("Data/reflection-shalour-windows-ids.txt",chomp:true).map do |line|
      key,id,*extra=line.split(",")
      check(key.match?(/\A[A-Z0-9_]+\z/) && id.match?(/\A[1-9][0-9]{0,2}\z/) && extra.empty?,"bad fixture alias")
      [key,Integer(id,10)]
    end
    ids=id_rows.to_h
    check(id_rows.length==3 && ids.keys.sort==%w[REFLEXOS_B1 REFLEXOS_SAIDA SHALOUR] &&
      ids.values.uniq.length==3,"not exactly three detached authored maps")
    b1,east,town=ids.values_at("REFLEXOS_B1","REFLEXOS_SAIDA","SHALOUR")
    rows=File.readlines("Data/reflection-shalour-windows-steps.txt",chomp:true).map do |line|
      op,*row=line.split(",")
      check(row.length==ARITY[op],"malformed native itinerary")
      [op,row.map { |s| Integer(s,10) }]
    end
    check(rows.reject { |op,_| op=="W" }==[
      ["T",[b1,28,4,3,8,east,3,15,8]],["E",[east,16,7,1401,8]],
      ["T",[east,23,6,2,6,town,1,18,6]],["S",[town,21,12,1401,8]],
      ["T",[town,1,18,2,4,east,23,6,4]],["T",[east,3,15,1,2,b1,28,4,2]]] &&
      COUNTS.all? { |op,n| rows.count { |k,_| k==op }==n },"wrong actual northeast/Shalour itinerary")
    %w[RegionsData.rb Regions.rb KalosOpeningStory.rb KalosPostViola.rb KalosCamphrier.rb
       KalosRouteSeven.rb KalosConnecting.rb KalosAmbrette.rb KalosGlittering.rb
       KalosCyllage.rb KalosCyllageField.rb KalosGeosenge.rb KalosReflection.rb].each { |file| load File.join(game,"Data",file) }
    source=BlueKalosReflection
    source.singleton_class.attr_accessor :qa_messages
    source.qa_messages=[]
    def source.pbMessage(text,*); qa_messages<<text; nil; end
    Game.start_new
    check(!Input.press?(Input::CTRL),"cannot bypass native passability")
    $game_system.encounter_disabled=true
    check($PokemonGlobal.blue_regions.nil?,"region already initialized")
    state=$PokemonGlobal.blue_regions=BlueRegions.new_state("KALOS")
    flags=BlueKalosOpening.flags
    check(flags.empty? && !source.ready? && !source.cave_open?,"invalid fresh native prestate")
    check(BlueRegions.award(state,"KALOS","BUG") && BlueKalosPostViola.r04_open?,"prior Viola checkpoint rejected")
    flags.merge!("sycamore_won"=>true,"sycamore_partner"=>"BULBASAUR","r07_snorlax_result"=>"defeated")
    check(BlueKalosCamphrier.r05_open? && BlueKalosRouteSeven.bridge_open?,"prior R05/R07 checkpoint rejected")
    WINS.each { |key| flags[key]=true }
    flags["glittering_fossil"]="JAWFOSSIL"
    check(BlueKalosCyllage.coast_open? && !BlueKalosCyllageField.route_open?,"wrong prior coast state")
    check(BlueRegions.award(state,"KALOS","CLIFF") && BlueKalosCyllageField.route_open?,"prior Grant checkpoint rejected")
    flare=BlueKalosGeosenge::FLARE_KEYS
    flare.each { |key| flags[key]=true }
    flags["geosenge_korrina_won"]=true
    flags[source::R11_DUO_WON]=true # Real native receipt from 46699144832.
    check(BlueKalosGeosenge.r11_open? && source.flags.equal?(flags) && !source.ready? &&
      %w[reflection_tierno_flash reflection_gyro_ball].none? { |key| flags.key?(key) },
      "prior cave state has unobserved optional rewards/readiness")
    trace("ONLY_PREVIOUSLY_PROVEN_NECESSARY_B1_CHECKPOINT_SEEDED")
    badge_bits=$player.badges.dup
    achievements=Marshal.dump(state["achievements"])
    prior_flags=Marshal.dump(flags)
    initial_bag=Marshal.dump($bag)
    marker=source::READY_FILE
    check(!File.exist?(marker) && !File.symlink?(marker),"detached readiness preseeded")
    File.open(marker,"wx") { |f| f.write(source::READY_VALUE) }
    check(source.ready? && source.cave_open?,"previously proven Reflection prerequisites did not restore")
    $map_factory.setup(b1)
    $game_player.moveto(17,9)
    scene,old=Scene_Map.new,$scene
    transfers=signs=0
    arrivals=%w[NE_STAIRS_TO_EAST_GALLERY_SOUTH SHALOUR_WEST_1_18_NATIVE_ARRIVAL
                SHALOUR_WEST_TO_EAST_GALLERY ECHO_B1_NORTHEAST_28_4_NATIVE_RETURN]
    begin
      $scene=scene
      scene.send(:createSpritesets)
      rows.each do |op,row|
        check(at==row[0,3] && $player.badges==badge_bits && source.cave_open? &&
          $PokemonGlobal.partner.nil? && $game_temp.battle_rules.empty? &&
          Marshal.dump(flags)==prior_flags,"unrelated route state, flags or player changed")
        @mode=op
        case op
        when "W"
          walk(scene,*row)
        when "T"
          transfer(scene,row)
          trace(arrivals.fetch(transfers))
          transfers+=1
        when "E","S"
          e=event(row,0)
          id,text=if op=="E"
            ["KALOS_REFLECT_SHALOUR_SIGN",_INTL("Saída para Shalour a leste. Para voltar à Rota 11, siga ao sul e atravesse a galeria principal.")]
          else
            ["KALOS_SHALOUR_SIGN",_INTL("Shalour. O Centro Pokémon fica ao norte; a Caverna dos Reflexos, a oeste.")]
          end
          before=source.qa_messages.length
          check(e.name==id,"wrong original authored sign")
          native_action(scene,row)
          check(source.qa_messages[before..]==[text],"wrong native authored sign response")
          signs+=1
          trace(op=="E" ? "EAST_GALLERY_NATIVE_SIGN" : "SHALOUR_NATIVE_TOWN_SIGN")
        end
      end
    ensure
      @mode=nil
      File.delete(marker) if File.file?(marker) && !File.symlink?(marker)
      scene.send(:disposeSpritesets)
      $scene=old
    end
    check(transfers==4 && signs==2 && at==[b1,17,9] && !source.ready? && !source.cave_open? &&
      Marshal.dump(state["achievements"])==achievements && Marshal.dump(flags)==prior_flags &&
      Marshal.dump($bag)==initial_bag,"wrong native return, cleanup, or unrelated progression")
    File.write(File.join(root,"native-proof.txt"),MARKER)
  end

  DIR={2=>[0,1],4=>[-1,0],6=>[1,0],8=>[0,-1]}.freeze
  def self.frame(scene); Graphics.update; Input.update; scene.update; end
  def self.walk(scene,map,x,y,d)
    dx,dy=DIR.fetch(d)
    check($game_player.passable?(x,y,d),"authored step blocked at #{map}/#{x},#{y}")
    $game_player.move_generic(d,true)
    due=System.uptime+3
    while $game_player.moving? || $game_player.jumping?
      frame(scene)
      check(System.uptime<due,"footstep stalled")
    end
    check(at==[map,x+dx,y+dy],"ordinary footstep landed elsewhere")
  end
  def self.event(row,trigger)
    map,x,y,id,d=row
    e=$game_map.events[id]
    dx,dy=DIR.fetch(d)
    check(e && [e.x,e.y,e.trigger]==[x+dx,y+dy,trigger],"missing authored #{map}/#{id}")
    e
  end
  def self.native_action(scene,row,seconds=8)
    e=event(row,0)
    $game_player.turn_generic(row[4])
    check($game_player.check_event_trigger_there([0]) && e.starting,"native NPC action did not start")
    due=System.uptime+seconds
    loop do
      frame(scene)
      break if !e.starting && !$game_system.map_interpreter.running?
      check(System.uptime<due,"NPC action did not return")
    end
    check(at==row[0,3],"NPC action moved player")
  end
  def self.transfer(scene,row)
    _map,x,y,_id,d,dest,tx,ty,facing=row
    e=event(row,1)
    $game_map.events.each_value(&:clear_starting)
    $game_player.move_generic(d,true)
    due=System.uptime+4
    until e.starting || System.uptime>=due
      break unless $game_player.moving? || $game_player.jumping?
      Graphics.update
      $game_player.update
    end
    check(e.starting,"did not step on native author portal at #{x},#{y}")
    due=System.uptime+8
    loop do
      frame(scene)
      break if at==[dest,tx,ty] && $game_player.direction==facing &&
        !$game_player.moving? && !$game_player.jumping?
      check(System.uptime<due,"native author transition did not settle")
    end
  end
end
