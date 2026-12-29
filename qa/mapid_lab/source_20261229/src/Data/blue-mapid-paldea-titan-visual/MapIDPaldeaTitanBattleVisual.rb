# Candidate only. Exact authored Titan foe, visual layer, no battle rules.
module MapIDPaldeaTitanBattleVisual
  SCALE=2.0
  # Union of every opaque native animation frame, original local artwork dimensions.
  BOUNDS={
    KLAWF:[123,123,28,69,89,108],BOMBIRDIER:[100,100,0,10,100,90],
    ORTHWORM:[100,100,21,21,91,84],GREATTUSK:[98,98,0,16,98,81],
    GREAT_TUSK:[98,98,0,16,98,81],IRONTREADS:[72,72,3,2,72,70],
    IRON_TREADS:[72,72,3,2,72,70],DONDOZO:[96,96,4,13,92,87],
    TATSUGIRI:[34,34,0,1,34,32]
  }.transform_values(&:freeze).freeze
  def self.eligible?(mon,battler,back,substitute)
    return false if back || substitute || !mon || !battler ||
      !defined?(MapIDPaldeaTitan) || !battler.respond_to?(:pokemon) ||
      !battler.respond_to?(:index) || (battler.index & 1)!=1 ||
      !battler.pokemon.equal?(mon)
    # This is the same exact object/map/temp and verified sole opponent in start_core.
    s=MapIDPaldeaTitan.instance_variable_get(:@scope)
    !!(s && s[:prepared] && MapIDPaldeaTitan.owns_authored_foe?(mon))
  end
  def self.axis_shift(low,high,min,max)
    return min-low if high-low>max-min # preserve exact 2x; prefer top/left over clipping
    return min-low if low<min
    return max-high if high>max
    0.0
  end
  module Body
    def mapid_titan_visual_active?
      return false unless @mapid_titan_visual_scale
      MapIDPaldeaTitanBattleVisual.eligible?(@pkmn,@battler,false,@substitute)
    end
    def mapid_titan_fit_offset
      mapid_titan_visual_active? ? (@mapid_titan_shadow_offset||[0,0]) : [0,0]
    end
    # Native animations continue reading/writing logical zoom (including zero,
    # fractional release, hit/breathing and reset-to-one); only C Sprite draw
    # properties see the physical factor. No atlas or per-frame bitmap allocation.
    def zoom_x; v=super; @mapid_titan_visual_scale ? v/@mapid_titan_visual_scale : v; end
    def zoom_y; v=super; @mapid_titan_visual_scale ? v/@mapid_titan_visual_scale : v; end
    def zoom_x=(v); super(@mapid_titan_visual_scale ? v*@mapid_titan_visual_scale : v); end
    def zoom_y=(v); super(@mapid_titan_visual_scale ? v*@mapid_titan_visual_scale : v); end
    def mapid_titan_render_zoom
      f=@mapid_titan_visual_scale||1.0
      [zoom_x*f,zoom_y*f]
    end
    def mapid_titan_visual_clear
      return unless @mapid_titan_visual_scale
      xz=zoom_x;yz=zoom_y
      dx,dy=@mapid_titan_body_offset||[0,0]
      @mapid_titan_visual_scale=nil
      @mapid_titan_body_offset=nil
      @mapid_titan_shadow_offset=nil
      return if disposed?
      self.zoom_x=xz
      self.zoom_y=yz
      self.x-=dx
      self.y-=dy
    end
    def setPokemonBitmap(pkmn,battler,back=false)
      mapid_titan_visual_clear
      ret=super
      if !disposed? && MapIDPaldeaTitanBattleVisual.eligible?(pkmn,battler,back,@substitute)
        zx=zoom_x;zy=zoom_y
        @mapid_titan_visual_scale=MapIDPaldeaTitanBattleVisual::SCALE
        self.zoom_x=zx;self.zoom_y=zy
        mapid_titan_fit!
      end
      ret
    end
    def pbSetPosition
      # Native method restores its own positioning; fit once, not cumulatively.
      @mapid_titan_body_offset=nil
      @mapid_titan_shadow_offset=nil
      ret=super
      mapid_titan_fit! if mapid_titan_visual_active?
      ret
    end
    def mapid_titan_fit!
      b=MapIDPaldeaTitanBattleVisual::BOUNDS[@pkmn.species]
      return unless b && bitmap && @_iconBitmap && @mapid_titan_body_offset.nil?
      # Native frame widths can be scaled by SpeciesMetrics; calculate actual
      # visual bounds using the existing wrapper and origin, preserve floor.
      fw,fh,l,t,r,bot=b
      sx=@_iconBitmap.width.to_f/fw
      sy=@_iconBitmap.height.to_f/fh
      return unless sx>0 && sy>0
      # At nominal native zoom, retain same visible ground/foot alignment by
      # compensating only the extra transparent bottom padding.
      old_y=(bot*sy-oy)
      pad=-old_y*(MapIDPaldeaTitanBattleVisual::SCALE-1)
      factor=MapIDPaldeaTitanBattleVisual::SCALE
      left=x+(l*sx-ox)*factor
      right=x+(r*sx-ox)*factor
      top=y+pad+(t*sy-oy)*factor
      bottom=y+pad+(bot*sy-oy)*factor
      dx=MapIDPaldeaTitanBattleVisual.axis_shift(left,right,4,Graphics.width-4).round
      # Prefer above native 96px menu area, preserving exact size; if too tall
      # occupy the screen from top. HUD may overlay lower pixels, not resized.
      dy=MapIDPaldeaTitanBattleVisual.axis_shift(top,bottom,4,Graphics.height-96).round
      @mapid_titan_body_offset=[dx,(pad+dy).round]
      @mapid_titan_shadow_offset=[dx,dy]
      self.x+=@mapid_titan_body_offset[0]
      self.y+=@mapid_titan_body_offset[1]
    end
    def update(*args,&block)
      mapid_titan_visual_clear if @mapid_titan_visual_scale && !mapid_titan_visual_active?
      super
    end
    def dispose(*args,&block)
      mapid_titan_visual_clear unless disposed?
      super
    end
  end
  module Shadow
    def setPokemonBitmap(pkmn,battler_sprite)
      @mapid_titan_body=battler_sprite
      super
    end
    def pbSetPosition
      ret=super
      if @mapid_titan_body && @mapid_titan_body.respond_to?(:mapid_titan_fit_offset)
        dx,dy=@mapid_titan_body.mapid_titan_fit_offset
        self.x+=dx
        self.y+=dy
      end
      ret
    end
    def refresh(battler_sprite)
      ret=super
      if battler_sprite && battler_sprite.respond_to?(:mapid_titan_visual_active?) &&
          battler_sprite.mapid_titan_visual_active? && battler_sprite.shadowVisible
        # Preserve native shadow flattening and visibility; grow only its draw
        # scale relative to the normal generated native shadow.
        self.zoom_x*=MapIDPaldeaTitanBattleVisual::SCALE
        self.zoom_y*=MapIDPaldeaTitanBattleVisual::SCALE
      end
      ret
    end
  end
  def self.install!
    return false unless defined?(Battle::Scene::BattlerSprite) &&
      defined?(Battle::Scene::BattlerShadowSprite) && defined?(MapIDPaldeaTitan)
    k=Battle::Scene::BattlerSprite
    return false unless k.instance_method(:setPokemonBitmap).arity==(-3) ||
      k.instance_method(:setPokemonBitmap).arity==(-1)
    k.prepend(Body) unless k.ancestors.include?(Body)
    q=Battle::Scene::BattlerShadowSprite
    q.prepend(Shadow) unless q.ancestors.include?(Shadow)
    true
  end
end

