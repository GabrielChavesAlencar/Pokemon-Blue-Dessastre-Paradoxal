# Opt-in raster binding for detached approved geometry. No other map is affected.
module PaldeaApprovedRasterQA
  def initialize(*args, &blk)
    super
    plan=BLUE_PALDEA_RASTER_PLAN[@map.map_id]
    return unless plan && @map.tileset_name=="PaldeaApprovedGeometry#{@map.map_id}"
    w,h,pages=plan
    unless Game_Map::TILE_WIDTH==32 && Game_Map::TILE_HEIGHT==32 && [@map.width,@map.height]==[w,h]
      raise "Paldea: wrong approved raster grid"
    end
    @paldea_approved_chunks=[]
    begin
      pages.each_with_index do |(x,y,r,b),i|
        sprite=Sprite.new(Spriteset_Map.viewport)
        @paldea_approved_chunks << [sprite,x,y]
        sprite.bitmap=Bitmap.new(format("Graphics/Pictures/PaldeaApproved%d/%03d.png",@map.map_id,i))
        unless [sprite.bitmap.width,sprite.bitmap.height]==[r-x,b-y]
          raise "Paldea: raster page dimensions differ"
        end
        sprite.z=-20
      end
      paldea_reposition_raster
    rescue StandardError
      paldea_release_raster
      raise
    end
  end

  def update(*args,&blk)
    result=super
    paldea_reposition_raster
    result
  end

  def dispose(*args,&blk)
    paldea_release_raster
    super
  end

  private

  def paldea_reposition_raster
    return unless @paldea_approved_chunks
    ox=(@map.display_x/Game_Map::X_SUBPIXELS).round
    oy=(@map.display_y/Game_Map::Y_SUBPIXELS).round
    @paldea_approved_chunks.each do |sprite,x,y|
      sprite.x=x-ox
      sprite.y=y-oy
    end
  end

  def paldea_release_raster
    return unless @paldea_approved_chunks
    @paldea_approved_chunks.each do |sprite,_,_|
      sprite.bitmap.dispose if sprite.bitmap && !sprite.bitmap.disposed?
      sprite.dispose unless sprite.disposed?
    end
    @paldea_approved_chunks=nil
  end
end
