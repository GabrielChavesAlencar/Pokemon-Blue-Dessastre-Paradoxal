# Scene-local renderer for the separately authenticated Galar Route 1 actors.
# Essentials v21.1: Game_Character d7f33659, Sprite_Character d28a9e6f,
# Spriteset_Map 8d8cccf5. No Game_Map event, save or encounter is modified here.
module BlueGalarRoute1SpriteHost
  MAP=7011
  def self.bind(scene_for:,sheet_for:)
    return nil unless scene_for.is_a?(Proc) && sheet_for.is_a?(Proc)
    Host.new(scene_for,sheet_for)
  end

  class Host
    def initialize(scene_for,sheet_for)
      @scene_for,@sheet_for=scene_for,sheet_for
    end

    def publish(ticket,scope)
      return nil if @row || !scope.is_a?(Array) || !ticket.is_a?(Hash)
      map=scope[-2]
      who=scope[-1]
      return nil unless map && map.equal?($game_map) && map.map_id==MAP && who.equal?($game_player)
      set=@scene_for.call(map)
      return nil unless set.is_a?(Spriteset_Map) && set.map.equal?(map)
      sprites=set.instance_variable_get(:@character_sprites)
      return nil unless sprites.is_a?(Array)
      xy=ticket[:at]
      return nil unless xy.is_a?(Array)&&xy.size==2&&xy.all?{|n| n.is_a?(Integer)}&&
        xy[0]>=0&&xy[0]<map.width&&xy[1]>=0&&xy[1]<map.height
      before=map.events.dup
      sheet=@sheet_for.call(ticket)
      return nil unless sheet.is_a?(String)&&sheet.match?(/\A(?:[A-Za-z0-9_-]{1,128}|Followers\/(?:SKWOVET|ROOKIDEE|WOOLOO|NICKIT))\z/)&&
        pbResolveBitmap("Graphics/Characters/#{sheet}")
      char=Game_Character.new(map)
      char.moveto(*xy)
      char.character_name=sheet
      char.direction=2
      char.through=true
      sprite=Sprite_Character.new(Spriteset_Map.viewport,char)
      unless sprite.bitmap && !sprite.bitmap.disposed? &&
              !sprite.disposed? && sprite.src_rect.width>0 && sprite.src_rect.height>0 &&
              sprite.character.equal?(char) && map.events==before
        sprite.dispose unless sprite.disposed?
        return nil
      end
      row={scope:scope,set:set,sprites:sprites,sprite:sprite,char:char,map:map,scene:$scene,
           authored_events:before.freeze,at:xy.dup.freeze}.freeze
      sprites.push(sprite)
      @row=row
    end

    def visible?(row)
      return false unless @row && @row.equal?(row) && row[:scene].equal?($scene) &&
        row[:map].equal?($game_map) && @scene_for.call(row[:map]).equal?(row[:set]) &&
        row[:map].events==row[:authored_events]
      sprite=row[:sprite]
      return false if sprite.disposed? || !sprite.visible || !sprite.bitmap || sprite.bitmap.disposed? ||
        row[:sprites].count{|s|s.equal?(sprite)}!=1 ||
        [row[:char].x,row[:char].y]!=row[:at]
      extent=sprite.src_rect
      left=sprite.x-sprite.ox*sprite.zoom_x
      top=sprite.y-sprite.oy*sprite.zoom_y
      left<Graphics.width&&left+extent.width*sprite.zoom_x>0&&
        top<Graphics.height&&top+extent.height*sprite.zoom_y>0
    end

    def erase(row,scope)
      return false unless @row && @row.equal?(row) && scope==row[:scope]
      sprite=row[:sprite]
      row[:sprites].delete_if{|s| s.equal?(sprite)}
      sprite.dispose unless sprite.disposed?
      @row=nil
      true
    end
  end
  private_constant :Host
end
