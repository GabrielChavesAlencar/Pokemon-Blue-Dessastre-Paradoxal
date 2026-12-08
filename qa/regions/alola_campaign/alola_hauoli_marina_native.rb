# frozen_string_literal: true

require_relative "alola_seam_iki_diagnose"

module AlolaHomeNative
  CASE="ALOLA_AL01AE_NATIVE_HAUOLI_MARINA_OK"
  BASE="ALOLA_AL01AE_STOCK_BASELINE_OK"
  START=[6001,43,25].freeze

  def self.need(condition, text)
    raise text unless condition
  end

  def self.position
    [$game_map.map_id, $game_player.x, $game_player.y]
  end

  def self.quiet?
    !$game_player.moving? && !$game_player.jumping? && !$game_temp.player_transferring &&
      !pbMapInterpreter.running? && !$game_map.events.values.any?(&:starting)
  end

  def self.step(direction, dest, allowed=true)
    old=position
    need(quiet? && !$game_player.through,"unstable movement before #{old.inspect}")
    need($game_player.passable?(old[1],old[2],direction)==allowed,
         "engine collision mismatch from #{old.inspect}/#{direction}")
    $game_player.move_generic(direction,true)
    deadline=System.uptime+12
    quiet_ticks=0
    loop do
      Graphics.update
      Input.update
      $scene.update
      need(System.uptime<deadline,"expected #{dest.inspect}; actual #{position.inspect}")
      quiet_ticks=position==dest && quiet? ? quiet_ticks+1 : 0
      break if quiet_ticks>=3
    end
  end

  def self.run
    nonce=ENV.fetch("BLUE_ALOLA_HOME6027_NONCE")
    profile=File.realpath(ENV.fetch("BLUE_ALOLA_HOME6027_PROFILE"))
    saves=File.realpath(File.join(profile,"saves"))
    need(nonce.match?(/\A[0-9a-f]{24}\z/) && File.dirname(saves).downcase==profile.downcase &&
         Dir.empty?(saves),"not an empty disposable profile")
    SaveData.send(:remove_const,:SAVE_DIR)
    SaveData.const_set(:SAVE_DIR,saves.freeze)
    SaveData.initialize_bootup_values
    Game.start_new
    need($game_map.map_id==278 && !GameData::Species.try_get(:BULBASAUR).nil?,"Kanto baseline missing")
    phase=ENV.fetch("BLUE_ALOLA_HOME6027_PHASE")
    if phase=="baseline"
      need(!File.exist?("Data/Map6001.rxdata"),"Alola in baseline")
      File.binwrite("Data/alola-home6027-baseline.txt",[nonce,BASE,278].join(","))
      return
    end
    need(phase=="hauoli_marina" && [6000,6010,6027,6028,6030].none? { |id| File.exist?("Data/Map#{id}.rxdata") },
      "unrelated map unexpectedly available")
    map=load_data("Data/Map6001.rxdata")
    need(map.events.empty? && [map.width,map.height]==[178,58],"wrong composed exterior bytes")
    $map_factory.setup(START[0])
    $game_player.moveto(*START[1..])
    old=$scene
    $scene=Scene_Map.new
    $game_system.encounter_disabled=true
    begin
      $scene.send(:createSpritesets)
      Graphics.transition(0)
      AlolaIkiSeamSaveBoundary.install!
      walked=0
      blocked=0
      seam=[]
      ramp=[]
      dirs={2=>[0,1],4=>[-1,0],6=>[1,0],8=>[0,-1]}
      AlolaIkiSeamSaveBoundary.with(AlolaIkiSeamSaveBoundary::Fence.new(saves)) do
        File.readlines("Data/alola-hauoli-marina.txt").each do |line|
          cells=line.strip.split(",").map { |s| Integer(s,10) }
          allow,d,x,y=cells
          need(cells.length==4 && [0,1].include?(allow) && dirs.has_key?(d),"invalid itinerary")
          oldpos=position
          dx,dy=dirs.fetch(d)
          need(allow==1 ? [oldpos[1]+dx,oldpos[2]+dy]==[x,y] : oldpos==[6001,x,y],"nonlocal itinerary")
          step(d,[6001,x,y],allow==1)
          if allow==1
            walked+=1
            seam << [x,y] if (y==25 && (34..42).include?(x)) || [x,y]==[34,26]
            ramp << [x,y] if (41..42).include?(y) && (30..32).include?(x)
          else
            blocked+=1
          end
        end
        need(position==START && quiet? && $game_map.events.empty? && Dir.empty?(saves),"return or save fence failed")
        route=(34..42).to_a.reverse.map { |x| [x,25] } + [[34,26]]
        need(seam==route+route.reverse && blocked==3,"connection or negative probe coverage differs")
        need(ramp==[[31,41],[31,42],[31,42],[31,41]],"native ramp coverage differs")
      end
      File.binwrite("Data/alola-home6027-hauoli_marina.txt",[nonce,CASE,6001,walked,blocked,0].join(","))
      puts CASE
    ensure
      $scene.send(:disposeSpritesets) if $scene.respond_to?(:disposeSpritesets,true)
      $scene=old
    end
  end
end
