# Private, opt-in QA layer. It has no effect on any untouched MapID or tileset.
module UnovaApprovedAccumulaRasterQA
  MAP = 4005
  TILESET = "UnovaApprovedTown4005"
  CHUNKS = (0...3).flat_map { |iy| (0...3).map { |ix| [ix*512, iy*512] } }.freeze

  def initialize(*args, &block)
    super
    return unless @map.map_id == MAP && @map.tileset_name == TILESET
    unless Game_Map::TILE_WIDTH == 32 && Game_Map::TILE_HEIGHT == 32
      raise "Accumula QA raster requires the native 32px grid"
    end
    @unova_qa_chunks = []
    begin
      CHUNKS.each_with_index do |(x,y),i|
        sprite = Sprite.new(Spriteset_Map.viewport)
        @unova_qa_chunks << [sprite, x, y]
        sprite.bitmap = Bitmap.new(format("Graphics/Pictures/UnovaAccumulaQA/%03d.png",i))
        raise "Accumula QA raster chunk has wrong dimensions" if
          sprite.bitmap.width != [512,1152-x].min || sprite.bitmap.height != [512,1088-y].min
        sprite.z = -20
      end
      unova_qa_move_chunks
    rescue StandardError
      unova_qa_release_chunks
      raise
    end
  end

  def update(*args, &block)
    result = super
    unova_qa_move_chunks
    result
  end

  def dispose(*args, &block)
    unova_qa_release_chunks
    super
  end

  private

  def unova_qa_move_chunks
    return unless @unova_qa_chunks
    ox = (@map.display_x / Game_Map::X_SUBPIXELS).round
    oy = (@map.display_y / Game_Map::Y_SUBPIXELS).round
    @unova_qa_chunks.each do |sprite,x,y|
      sprite.x = x - ox
      sprite.y = y - oy
    end
  end

  def unova_qa_release_chunks
    return unless @unova_qa_chunks
    @unova_qa_chunks.each do |sprite,_,_|
      sprite.bitmap.dispose if sprite.bitmap
      sprite.dispose unless sprite.disposed?
    end
    @unova_qa_chunks = nil
  end
end

Spriteset_Map.prepend(UnovaApprovedAccumulaRasterQA)
