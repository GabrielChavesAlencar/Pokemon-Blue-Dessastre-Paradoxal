# Engine-free doubles for map ownership, positioning, and release.
class Game_Map
  TILE_WIDTH = TILE_HEIGHT = 32
  X_SUBPIXELS = Y_SUBPIXELS = 4.0
end
class Bitmap
  attr_reader :width,:height,:disposed
  def initialize(path)
    i=File.basename(path).to_i
    @width=[512,1152-i%3*512].min
    @height=[512,1088-i/3*512].min
  end
  def dispose
    @disposed=true
  end
end
class Sprite
  attr_accessor :bitmap,:z,:x,:y
  def self.items; @items ||= []; end
  def initialize(_viewport); Sprite.items << self; end
  def disposed?; @disposed; end
  def dispose; @disposed = true; end
end
class Spriteset_Map
  def self.viewport; :viewport; end
  def initialize(map); @map=map; update; end
  def update; :original_update; end
  def dispose; :original_dispose; end
end
require_relative "mount_unova_accumula_raster_static"
Map=Struct.new(:map_id,:tileset_name,:display_x,:display_y)
def need(condition)
  raise "Accumula QA graphical adapter contract failed" unless condition
end
[Map.new(4005,"other",0,0),Map.new(4002,"UnovaApprovedTown4005",0,0)].each do |m|
  s=Spriteset_Map.new(m)
  need(s.update==:original_update && s.dispose==:original_dispose && Sprite.items.empty?)
end
m=Map.new(4005,"UnovaApprovedTown4005",42,83)
s=Spriteset_Map.new(m)
need(Sprite.items.size==9)
need(Sprite.items[0].x==-11 && Sprite.items[0].y==-21)
need(Sprite.items[8].x==1013 && Sprite.items[8].y==1003)
m.display_x=128; m.display_y=256
need(s.update==:original_update && Sprite.items[8].x==992 && Sprite.items[8].y==960)
need(s.dispose==:original_dispose && s.dispose==:original_dispose)
need(Sprite.items.all? { |sprite| sprite.disposed? && sprite.bitmap.disposed })
puts "UNOVA_ACCUMULA_ADAPTER_LIFECYCLE_DOUBLES_OK"
