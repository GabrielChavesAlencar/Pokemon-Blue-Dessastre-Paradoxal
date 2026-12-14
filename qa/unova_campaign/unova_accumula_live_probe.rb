# Independent evidence from the actual viewport, not just PNG reconstruction.
module UnovaAccumulaLiveProbe
  def self.record(line)
    File.open(File.join(ENV.fetch("BLUE_MAPID_PROFILE"),"accumula-raster.txt"),"ab") { |f| f.puts(line) }
  end

  # Stock initializes the renderer with an early virtual update before
  # the approved layer has made its sprites. Exempt that constructor call only.
  def initialize(*args, &block)
    @unova_probe_initializing=true
    super
  ensure
    @unova_probe_initializing=false
  end

  def update(*args, &block)
    value=super
    return value if @unova_probe_initializing
    return value unless @map.map_id==4005 && @map.tileset_name=="UnovaApprovedTown4005"
    chunks=@unova_qa_chunks
    raise "Accumula raster missing at runtime" unless chunks && chunks.length==9
    ox=(@map.display_x / Game_Map::X_SUBPIXELS).round
    oy=(@map.display_y / Game_Map::Y_SUBPIXELS).round
    raise "Accumula raster failed to follow camera" unless chunks.all? { |s,x,y| !s.disposed? && s.x==x-ox && s.y==y-oy }
    return value if @unova_qa_seen==[ox,oy] || @unova_qa_probe_count.to_i>=3
    # Scene_Map#update is normally called in a full game loop; the deterministic
    # pilot also calls this witness once after each transfer via the hook below.
    return value unless UnovaAccumulaLiveProbe.capture
    @unova_qa_seen=[ox,oy]
    frame=Graphics.snap_to_bitmap
    good=0
    total=0
    begin
      (48...frame.height-40).step(37) do |sy|
        (35...frame.width-35).step(43) do |sx|
          selected=chunks.find { |sprite,_,_| sx>=sprite.x && sy>=sprite.y &&
            sx<sprite.x+sprite.bitmap.width && sy<sprite.y+sprite.bitmap.height }
          next unless selected
          sprite=selected[0]
          expected=sprite.bitmap.get_pixel(sx-sprite.x,sy-sprite.y)
          next if expected.alpha<240 || expected.red+expected.green+expected.blue<72
          actual=frame.get_pixel(sx,sy)
          total+=1
          good+=1 if [:red,:green,:blue].all? { |ch| (expected.send(ch)-actual.send(ch)).abs<=8 }
        end
      end
    ensure
      frame.dispose
    end
    raise "Accumula rendered pixels disagree: #{good}/#{total}" unless total>=12 && good*2>=total
    @unova_qa_probe_count=@unova_qa_probe_count.to_i+1
    UnovaAccumulaLiveProbe.record("screen #{ox} #{oy} #{good} #{total}")
    value
  end

  def dispose(*args,&block)
    sprites=(@unova_qa_chunks||[]).map(&:first)
    result=super
    unless sprites.empty?
      raise "Accumula raster sprites were not disposed" unless sprites.all?(&:disposed?)
      UnovaAccumulaLiveProbe.record("dispose")
    end
    result
  end

  class << self
    attr_accessor :capture
  end
end

module UnovaAccumulaSceneCapture
  def transfer_player(*args,&block)
    result=super
    if $game_map && $game_map.map_id==4005
      begin
        UnovaAccumulaLiveProbe.capture=true
        Graphics.update
        if @spritesets.respond_to?(:values)
          @spritesets.values.each { |ss| ss.update }
        else
          raise "Unexpected Scene_Map spriteset store"
        end
      ensure
        UnovaAccumulaLiveProbe.capture=false
      end
    end
    result
  end
end
