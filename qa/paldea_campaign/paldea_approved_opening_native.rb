# Headless native evidence on Windows Actions, never included in a playable build.
module PaldeaApprovedOpeningNative
  MARKER="PALDEA_APPROVED_OPENING_NATIVE_GEOMETRY_OK".freeze

  def self.need(flag,message)
    raise message unless flag
  end

  def self.pos
    [$game_map.map_id,$game_player.x,$game_player.y]
  end

  def self.tick
    Graphics.update
    Input.update
    $game_player.update
    $scene.updateMaps
    $scene.updateSpritesets
  end

  def self.raster_count(mid)
    set=ObjectSpace.each_object(Spriteset_Map).select do |s|
      map=s.instance_variable_get(:@map)
      map.equal?($game_map) && s.instance_variable_get(:@paldea_approved_chunks)
    end
    need(set.length==1,"No unique live approved raster at #{pos.inspect}")
    chunks=set.first.instance_variable_get(:@paldea_approved_chunks)
    plan=BLUE_PALDEA_RASTER_PLAN.fetch(mid)
    alive=chunks.all? { |sprite,_,_| sprite && !sprite.disposed? && sprite.bitmap && !sprite.bitmap.disposed? && sprite.visible }
    need(chunks.length==plan[2].length && !chunks.empty? && alive,"Approved raster pages are missing or disposed")
    chunks.length
  end

  def self.scenario(row,profile)
    label,mid,w,h,x,y,steps=row
    File.binwrite(File.join(profile,"stage.txt"),"Loading #{label} (#{mid},#{x},#{y})")
    $map_factory.setup(mid)
    $game_player.moveto(x,y)
    need(pos==[mid,x,y] && [$game_map.width,$game_map.height]==[w,h] &&
         !$DEBUG && !$game_player.through && !$game_temp.player_transferring,"Wrong engine entry #{label}")
    old=$scene
    $scene=Scene_Map.new
    begin
      $scene.send(:createSpritesets)
      Graphics.transition(0)
      chunks=raster_count(mid)
      moved=denied=0
      steps.each do |direction,tx,ty,allowed|
        need(!$game_temp.player_transferring && !pbMapInterpreter.running?,
             "Unexpected interpreter before #{label} at #{pos.inspect}")
        File.binwrite(File.join(profile,"stage.txt"),"#{label} #{pos.inspect} -> #{[tx,ty].inspect} allowed=#{allowed}")
        need($game_player.passable?($game_player.x,$game_player.y,direction)==allowed,
             "Native collision disagrees #{mid} #{pos.inspect} #{direction} expected=#{allowed}")
        $game_player.move_generic(direction,true)
        deadline=System.uptime+4
        while $game_player.moving? || $game_player.jumping?
          tick
          need(System.uptime<deadline,"Native walking timed out at #{pos.inspect}")
        end
        tick
        need(pos==[mid,tx,ty] && !$game_temp.player_transferring && !pbMapInterpreter.running?,
             "Moved to #{pos.inspect} instead of #{[mid,tx,ty].inspect}")
        allowed ? (moved+=1) : (denied+=1)
      end
      need(moved>0 && denied==1 && raster_count(mid)==chunks,"Incomplete #{label}")
      {name:label,mapid:mid,moves:moved,denied:denied,chunks:chunks}
    ensure
      $scene.send(:disposeSpritesets) if $scene.respond_to?(:disposeSpritesets,true)
      $scene=old
    end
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
    rows=File.binread(File.join(profile,"cases.tsv")).lines.map do |line|
      name,mid,w,h,x,y,itinerary=line.chomp.split("\t",7)
      need(name && name.match?(/\A[a-z0-9-]+\z/) && itinerary,"Malformed fixture case")
      steps=itinerary.split(";").map do |step|
        d,a,b,c=step.split(",").map { |value| Integer(value,10) }
        need([2,4,6,8].include?(d) && [0,1].include?(c),"Malformed fixture motion")
        [d,a,b,c==1]
      end
      [name,*[mid,w,h,x,y].map { |value| Integer(value,10) },steps]
    end
    need(rows.length==19 && rows.map(&:first).uniq.length==19,"Incomplete fixture")
    SaveData.initialize_bootup_values
    Game.start_new
    $DEBUG=false
    $game_system.encounter_disabled=true
    cases=rows.map { |row| scenario(row,profile) }
    need(Dir.empty?(saves),"Native geometry fixture unexpectedly wrote a save")
    rows=cases.map { |c| c.values_at(:name,:mapid,:moves,:denied,:chunks).join("\t") }
    File.binwrite("Data/paldea-native-witness.tsv",([[nonce,MARKER].join("\t")]+rows).join("\n")+"\n")
    puts MARKER
  end
end
