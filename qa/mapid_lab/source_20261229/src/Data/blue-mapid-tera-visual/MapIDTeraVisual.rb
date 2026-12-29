# encoding: UTF-8
# Additive, presentation-only Tera visuals. Original atlas, no native bitmap mutation.
module MapIDTeraVisual
  ASSET = "Graphics/Plugins/Terastallization/BlueTeraCrowns.png".freeze
  SHA256 = "88237435114926449e025439676dc4bfad7394019ea5a7c0768820c295d439eb".freeze
  WIDTH = 2048
  HEIGHT = 983
  CROWNS = {
    STEEL: [144,35,63,213], FAIRY: [319,46,275,205], DRAGON: [613,55,252,192],
    BUG: [893,14,255,226], DARK: [1237,32,165,207], ELECTRIC: [1477,7,213,239],
    ROCK: [1692,24,351,218], PSYCHIC: [70,375,206,219], GRASS: [378,399,166,197],
    FLYING: [602,381,274,219], FIGHTING: [925,367,170,230], FIRE: [1221,337,163,258],
    GHOST: [1518,377,134,220], WATER: [1699,328,335,267], NORMAL: [612,746,254,205],
    GROUND: [908,732,225,219], ICE: [1221,727,164,224], POISON: [1459,753,255,203]
  }.each_value(&:freeze).freeze
  COLORS = {
    NORMAL: [221,210,187], FIRE: [255,75,39], WATER: [39,159,251],
    ELECTRIC: [255,218,55], GRASS: [86,218,75], ICE: [166,240,255],
    FIGHTING: [229,69,67], POISON: [185,99,222], GROUND: [223,165,82],
    FLYING: [122,205,244], PSYCHIC: [232,61,164], BUG: [188,226,45],
    ROCK: [220,159,66], GHOST: [154,102,239], DRAGON: [118,113,245],
    DARK: [108,74,125], STEEL: [188,215,227], FAIRY: [255,92,189],
    STELLAR: [191,231,255]
  }.each_value(&:freeze).freeze
  TINT_OPACITY = 54
  MAX_CACHED_FRAMES = 6

  def self.note(msg)
    Paldea02.note(msg) if defined?(Paldea02) && Paldea02.respond_to?(:note)
  rescue StandardError,ScriptError
    nil
  end
  def self.error(err)
    @errors ||= {}
    key = [err.class.to_s,err.message.to_s]
    return if @errors.key?(key) || @errors.length >= 8
    @errors[key] = true
    note("MAPID_TERA_VISUAL_REFUSED #{key.join(': ')}")
  end
  def self.ready?; @ready == true; end
  def self.atlas_users; @atlas_users.to_i; end
  def self.valid_asset?
    return false unless File.file?(ASSET) && File.size(ASSET)==642444
    bytes = File.binread(ASSET)
    return false unless bytes.byteslice(0,8)=="\x89PNG\r\n\x1a\n".b && bytes.byteslice(16,8).unpack("NN")==[WIDTH,HEIGHT]
    return false unless bytes.getbyte(24)==8 && bytes.getbyte(25)==6
    digest = defined?(MapIDNativeDigestFast) && MapIDNativeDigestFast.try(bytes)
    digest ||= BlueMapIDKalosStartSeal.crypto.sha256(bytes)
    return false unless digest.to_s.downcase==SHA256
    CROWNS.length==18 && CROWNS.keys.sort==(COLORS.keys-[:STELLAR]).sort &&
      CROWNS.values.all?{|x,y,w,h| x>=0 && y>=0 && w>0 && h>0 && x+w<=WIDTH && y+h<=HEIGHT}
  rescue StandardError,ScriptError=>e
    error(e)
    false
  end
  def self.acquire_atlas
    if !@atlas || @atlas.disposed?
      @atlas = Bitmap.new(ASSET)
      unless @atlas.width==WIDTH && @atlas.height==HEIGHT
        @atlas.dispose
        @atlas=nil
        raise "Unexpected Tera crown atlas dimensions"
      end
    end
    @atlas_users=atlas_users+1
    @atlas
  end
  def self.release_atlas
    @atlas_users=[atlas_users-1,0].max
    if @atlas_users==0 && @atlas
      @atlas.dispose unless @atlas.disposed?
      @atlas=nil
    end
  end

  # Deterministic, gentle staggering only when two actually visible crowns
  # overlap in the same native viewport. Lower z keeps its closest anchor;
  # the higher z moves no more than 4.7% of screen width (24px at 512px).
  # Order is stable across animation frames, so crowns cannot chase each other.
  def self.register_crown(a)
    @crown_owners ||= {}
    @crown_owners[a.object_id]=a
  end
  def self.unregister_crown(a)
    @crown_owners.delete(a.object_id) if @crown_owners
  end
  def self.crown_owner_count
    @crown_owners ? @crown_owners.size : 0
  end
  def self.crowned_x(a,ideal,y,half_w,height,left,right)
    return ideal unless @crown_owners && right>=left
    max_delta=[Graphics.width*0.046875,24.0].min
    lo=[ideal-max_delta,left].max
    hi=[ideal+max_delta,right].min
    return ideal unless lo<=hi
    priority=[a.body.z,a.body.instance_variable_get(:@index).to_i,a.object_id]
    others=@crown_owners.values.map do |other|
      next if other.equal?(a) || other.body.disposed? || !other.body.viewport.equal?(a.body.viewport)
      c=other.crown
      next unless c && !c.disposed? && c.visible
      rank=[other.body.z,other.body.instance_variable_get(:@index).to_i,other.object_id]
      next unless (rank<=>priority)<0
      oh=c.src_rect.height*c.zoom_y.to_f
      next if y-height>=c.y || c.y-oh>=y
      [c.x.to_f,c.src_rect.width*c.zoom_x.to_f/2.0]
    end.compact
    return ideal if others.empty?
    # Minimize total horizontal overlap, then displacement from the measured
    # head. If equal, pick stable left/right by native index to avoid jitter.
    candidates=[ideal,lo,hi]
    others.each do |ox,ow|
      candidates<< (ox-ow-half_w-1).clamp(lo,hi)
      candidates<< (ox+ow+half_w+1).clamp(lo,hi)
    end
    candidates.min_by do |candidate|
      overlap=others.sum{|ox,ow|[[candidate+half_w,ox+ow].min-[candidate-half_w,ox-ow].max,0].max}
      [overlap,(candidate-ideal).abs,candidate]
    end
  end

  def self.battler_type(battler)
    return nil unless ready? && battler.is_a?(Battle::Battler) && battler.tera? && !battler.fainted?
    [:shadowPokemon?,:dynamax?,:mega?,:primal?,:ultra?].each do |m|
      return nil if battler.respond_to?(m) && battler.public_send(m)
    end
    type=battler.tera_type
    COLORS.key?(type) ? type : nil
  end
  def self.crown_type(battler,type)
    return nil if !CROWNS.key?(type)
    # The native bespoke Ogerpon/Terapagos transformation art is authoritative.
    return nil if battler.respond_to?(:tera_form?) && battler.tera_form?
    type
  end

  # Attachments never own/dispose the source Pokemon bitmap, and never change its
  # color, pattern, source rect, zoom, status, position, or Pokemon object.
  class Attachment
    attr_reader :body, :tint, :crown, :crown_type, :last_geometry, :bounds
    def initialize(body)
      @body=body
      @viewport=body.viewport
      @frame_cache={}
      @atlas_held=false
    end
    def usable_sprite?(s)
      s && !s.disposed?
    end
    def hide
      @tint.visible=false if usable_sprite?(@tint)
      @crown.visible=false if usable_sprite?(@crown)
    end
    def release_crown
      MapIDTeraVisual.unregister_crown(self)
      if usable_sprite?(@crown)
        @crown.bitmap=nil
        @crown.dispose
      end
      @crown=nil
      @crown_type=nil
      if @atlas_held
        @atlas_held=false
        MapIDTeraVisual.release_atlas
      end
    end
    def release_tint
      if usable_sprite?(@tint)
        @tint.bitmap=nil
        @tint.dispose
      end
      @tint=nil
      @tint_type=nil
    end
    def dispose
      release_tint
      release_crown
      @frame_cache.clear
      @bounds_base=nil
      @readback_failed=false
      @last_geometry=nil
      @bounds=nil
    end
    def same_viewport?
      @body.viewport.equal?(@viewport)
    end
    def new_sprite
      s=Sprite.new(@viewport)
      s.visible=false
      s
    end

    # RGSS sprites can reuse the same temporary bitmap for every animation
    # frame. Include the native frame_idx, source rect and bitmap identity.
    # At most 12 x 12 sample pixels on a cache miss, no per-frame PNG load.
    # The narrower upper silhouette provides a species-adaptive head anchor.
    def alpha_bounds
      b=@body.bitmap
      r=@body.src_rect
      sx,sy=r.x.to_i,r.y.to_i
      w=[r.width.to_i,b.width-sx].min
      h=[r.height.to_i,b.height-sy].min
      return nil if sx<0 || sy<0 || w<=0 || h<=0
      wrapper=@body.iconBitmap if @body.respond_to?(:iconBitmap)
      frame=wrapper.frame_idx if wrapper && wrapper.respond_to?(:frame_idx)
      base=[b.object_id,wrapper&.object_id,sx,sy,w,h]
      if @bounds_base!=base
        @bounds_base=base
        @frame_cache.clear
      end
      key=frame || 0
      cached=@frame_cache[key]
      return cached if cached
      # At most six representative frames, <=12x12 samples each. A long
      # animation reuses the nearest sampled anchor; never evict and rescan.
      return @frame_cache.values.first if @readback_failed && !@frame_cache.empty?
      if @frame_cache.length>=MAX_CACHED_FRAMES
        nearest=@frame_cache.keys.min_by{|f|(f-key).abs}
        return @frame_cache[nearest]
      end
      xstep=[(w/12.0).ceil,1].max
      ystep=[(h/12.0).ceil,1].max
      offset_x=xstep/2
      offset_y=ystep/2
      minx=w; maxx=-1; miny=h; maxy=-1
      samples=[]
      # Middle-of-block samples cover scaled and unscaled sprite formats.
      offset_y.step(h-1,ystep) do |y|
        offset_x.step(w-1,xstep) do |x|
          next unless b.get_pixel(sx+x,sy+y).alpha>=24
          minx=[minx,x].min; maxx=[maxx,x].max
          miny=[miny,y].min; maxy=[maxy,y].max
          samples<<[x,y]
        end
      end
      if samples.empty?
        # Safe conservative fallback for an extremely thin or uninspectable
        # native frame, in sprite-local coordinates.
        result=[0,0,w,h,w/2.0,0.0]
      else
        # Estimate the upper silhouette; use its median axis rather than the
        # left or right tail (important for long-bodied and flying Pokemon).
        body_h=[maxy-miny+ystep,1].max
        cols=samples.select{|x,y|y<=miny+[body_h*0.25,ystep].max}.map(&:first).sort
        head_x=cols.empty? ? (minx+maxx)/2.0 : (cols[(cols.size-1)/2]+cols[cols.size/2])/2.0
        l=[minx-offset_x,0].max
        t=[miny-offset_y,0].max
        rr=[maxx+xstep-offset_x,w].min
        bb=[maxy+ystep-offset_y,h].min
        result=[l,t,[rr-l,1].max,[bb-t,1].max,head_x,t.to_f]
      end
      @frame_cache[key]=result.freeze
    rescue StandardError,ScriptError
      # Some Android backends may not expose alpha readback. Render the
      # standard crown at the native frame top, rather than fail the battle.
      r=@body.src_rect
      fallback=[0,0,[r.width,1].max,[r.height,1].max,r.width/2.0,0.0].freeze
      @readback_failed=true
      @frame_cache[key || 0]=fallback
      fallback
    end
    def parent_visible?
      @body.visible && @body.opacity>0 && @body.zoom_x.to_f>0.08 &&
        @body.zoom_y.to_f>0.08 && @body.bitmap && !@body.bitmap.disposed? &&
        @body.src_rect.width>0 && @body.src_rect.height>0
    end
    def make_tint(type)
      @tint=new_sprite unless usable_sprite?(@tint)
      s=@tint
      b=@body
      s.bitmap=b.bitmap unless s.bitmap.equal?(b.bitmap)
      r=b.src_rect
      s.src_rect.set(r.x,r.y,r.width,r.height)
      s.x=b.x; s.y=b.y; s.z=b.z+1
      s.ox=b.ox; s.oy=b.oy
      s.zoom_x=b.zoom_x; s.zoom_y=b.zoom_y
      s.angle=b.angle
      s.mirror=b.mirror
      # The original alpha and RGB stay intact; a low-opacity colored copy
      # is composited only over the silhouette. Existing crystal pattern is
      # rendered beneath it. Native temporary flash takes priority.
      rgb=COLORS.fetch(type)
      s.color=Color.new(*rgb,255) unless @tint_type==type
      @tint_type=type
      s.tone=b.tone
      s.blend_type=0
      s.opacity=(b.opacity*(type==:STELLAR ? 32 : TINT_OPACITY)/255.0).round
      s.visible=b.color.alpha.to_i==0 && b.blend_type.to_i==0 && s.opacity>0
      s.update
    end
    def make_crown(type, inherit_color=true)
      if !usable_sprite?(@crown)
        release_crown if @atlas_held
        atlas=MapIDTeraVisual.acquire_atlas
        @atlas_held=true
        @crown=new_sprite
        @crown.bitmap=atlas
      end
      s=@crown
      x,y,w,h=CROWNS.fetch(type)
      if @crown_type!=type
        s.src_rect.set(x,y,w,h)
        s.ox=w/2
        s.oy=h-1
        @crown_type=type
      end
      @bounds=alpha_bounds
      unless @bounds
        s.visible=false; return
      end
      _,_,bw,bh,hx,hy=@bounds
      b=@body
      zx=b.zoom_x.to_f; zy=b.zoom_y.to_f
      # Scale to the photographed silhouette, not the padded canvas. Limit
      # tall sword-like and wide balloon-like crowns independently. Near
      # zero zoom (recall animation) scales down naturally, then disappears.
      maxw=[[bw*0.62,16.0].max,62.0].min*zx
      maxh=[[bh*0.42,14.0].max,40.0].min*zy
      scale=[maxw/w,maxh/h,0.55].min
      if scale<=0
        s.visible=false; return
      end
      # Transform local head position using the native sprite origin and
      # angle. Horizontal mirroring affects local anchor but not the art.
      hx=b.src_rect.width-1-hx if b.mirror
      lx=(hx-b.ox)*zx
      ly=(hy-b.oy)*zy+[[bh*0.04,0.0].max,3.0].min*zy
      angle=b.angle.to_f*Math::PI/180.0
      px=b.x+lx*Math.cos(angle)+ly*Math.sin(angle)
      py=b.y-lx*Math.sin(angle)+ly*Math.cos(angle)
      # Keep the crown within its shared viewport even on very tall front
      # sprites and enlarged backs. Do not drag any actual Pokemon sprite.
      if @viewport && !@viewport.disposed?
        vx=@viewport.ox.to_f; vy=@viewport.oy.to_f
        vw=@viewport.rect.width.to_f; vh=@viewport.rect.height.to_f
      else
        vx=0.0; vy=0.0; vw=Graphics.width.to_f; vh=Graphics.height.to_f
      end
      hw=w*scale/2.0
      hh=h*scale
      if vw>hw*2
        px=px.clamp(vx+hw,vx+vw-hw)
      end
      # Respect the native information bar at top. In the custom raid
      # layout its header is 62px at 384px height. Let tall Pokemon's crowns
      # sit slightly into the head rather than disappear underneath UI.
      safe_top=(Graphics.height*( @raid_mode ? 62.0 : 26.0)/384.0)
      if vh>hh+safe_top
        py=py.clamp(vy+safe_top+hh,vy+vh)
      elsif vh>hh
        py=py.clamp(vy+hh,vy+vh)
      end
      ideal_x=px
      px=MapIDTeraVisual.crowned_x(self,px,py,hw,hh,vx+hw,vx+vw-hw)
      s.x=px.round; s.y=py.round; s.z=b.z+2
      s.zoom_x=scale; s.zoom_y=scale
      s.angle=b.angle
      s.mirror=false
      s.color=inherit_color ? b.color : Color.new(0,0,0,0)
      s.tone=b.tone
      s.opacity=b.opacity
      s.blend_type=0
      s.visible=true
      s.update
      @last_geometry=[s.x,s.y,s.zoom_x,s.zoom_y,s.z,type,ideal_x].freeze
      MapIDTeraVisual.register_crown(self)
    end
    def sync(battler, opts={})
      @raid_mode=!!opts[:raid]
      type=MapIDTeraVisual.battler_type(battler)
      if !type || @body.disposed? || @body.respond_to?(:substitute) && @body.substitute
        dispose
        return false
      end
      unless parent_visible? && same_viewport?
        hide
        return true
      end
      if @body.respond_to?(:vanishMode) && @body.vanishMode.to_i>0
        hide
        return true
      end
      # Native mosaic transitions allocate/dispose temporary body bitmaps
      # on every frame. Don't sample them or retain a non-owning reference;
      # resume the crown after the native animation resolves.
      if @body.instance_variable_get(:@mosaic).to_i>0
        release_tint if @tint
        hide
        return true
      end
      if opts[:raid]
        release_tint if @tint
      else
        make_tint(type)
      end
      crown_type=MapIDTeraVisual.crown_type(battler,type)
      crown_type ? make_crown(crown_type, opts.fetch(:inherit_color,true)) : release_crown
      true
    rescue StandardError,ScriptError=>e
      dispose
      MapIDTeraVisual.error(e)
      false
    end
    def flash(*args)
      [@tint,@crown].each{|s|s.flash(*args) if usable_sprite?(s)}
    rescue StandardError,ScriptError=>e
      MapIDTeraVisual.error(e)
    end
  end

  module BattlerVisual
    def mapid_tera_visual
      @mapid_tera_visual
    end
    def mapid_tera_visual_clear
      @mapid_tera_visual&.dispose
      @mapid_tera_visual=nil
    end
    def mapid_tera_visual_sync
      if !MapIDTeraVisual.battler_type(@battler) || @substitute || disposed?
        mapid_tera_visual_clear if @mapid_tera_visual
        return
      end
      if @mapid_tera_visual && !@mapid_tera_visual.same_viewport?
        mapid_tera_visual_clear
      end
      @mapid_tera_visual ||= MapIDTeraVisual::Attachment.new(self)
      @mapid_tera_visual.sync(@battler)
    rescue StandardError,ScriptError=>e
      mapid_tera_visual_clear
      MapIDTeraVisual.error(e)
    end
    def setPokemonBitmap(*args,&block)
      mapid_tera_visual_clear
      ret=super
      mapid_tera_visual_sync
      ret
    end
    def update(*args,&block)
      ret=super
      mapid_tera_visual_sync
      ret
    end
    def visible=(v)
      ret=super
      @mapid_tera_visual.hide if !v && @mapid_tera_visual
      ret
    end
    def opacity=(v)
      ret=super
      @mapid_tera_visual.hide if v.to_i<=0 && @mapid_tera_visual
      ret
    end
    def flash(*args,&block)
      ret=super
      @mapid_tera_visual.flash(*args) if @mapid_tera_visual
      ret
    end
    def dispose(*args,&block)
      mapid_tera_visual_clear
      super
    end
  end

  # The installed Tera Raid HUD has its own native PokemonSprite and cyan
  # presentation. Scope strictly to its actor slots; never patch global
  # PokemonSprite or scheduler/combat. Shield and hit flash stay native.
  module RaidVisual
    def mapid_tera_raid_visuals
      @mapid_tera_raid_visuals ||= {}
    end
    def sprite_state(*args,&block)
      ret=super
      mapid_tera_raid_sync
      ret
    end
    def mapid_tera_raid_sync
      visuals=mapid_tera_raid_visuals
      (0..4).each do |i|
        body=@sprites["actor_#{i}"]
        battler=@combat.battler(i)
        type=MapIDTeraVisual.battler_type(battler)
        if !type || !body || body.disposed?
          visuals.delete(i)&.dispose
          next
        end
        # This exact RGBA is the existing HUD's ordinary Tera tint. Never
        # override the hit flash or purple shield presentation.
        color=body.color
        ordinary=[color.red,color.green,color.blue,color.alpha].map(&:to_i)==[116,215,255,42]
        if ordinary
          body.color=Color.new(*COLORS.fetch(type),TINT_OPACITY)
        end
        attachment=visuals[i]
        if attachment && (!attachment.body.equal?(body) || !attachment.same_viewport?)
          attachment.dispose; visuals.delete(i); attachment=nil
        end
        attachment ||= (visuals[i]=Attachment.new(body))
        attachment.sync(battler,raid:true,inherit_color:!ordinary)
      end
      true
    rescue StandardError,ScriptError=>e
      MapIDTeraVisual.error(e)
      false
    end
    def close(*args,&block)
      if @mapid_tera_raid_visuals
        @mapid_tera_raid_visuals.each_value(&:dispose)
        @mapid_tera_raid_visuals.clear
      end
      super
    end
  end

  def self.raid_ready?; @raid_ready==true; end
  def self.install_raid!
    return true if raid_ready?
    return false unless ready? && defined?(MapIDTeraRaidHUD::Scene)
    r=MapIDTeraRaidHUD::Scene
    r.prepend(RaidVisual) unless r.ancestors.include?(RaidVisual)
    @raid_ready=true
    note("MAPID_TERA_VISUAL_RAID_READY crowns=18")
    true
  rescue StandardError,ScriptError=>e
    error(e)
    false
  end
  # Retail raid runtime is loaded lazily after the native Orb/story gate.
  # Reuse that exact activation boundary, never load/grant raids ourselves.
  module RaidActivator
    def activate_if_ready!(*args,**kwargs,&block)
      result=super
      MapIDTeraVisual.install_raid! if result && !MapIDTeraVisual.raid_ready?
      result
    end
  end
  def self.install!
    return true if ready?
    return false unless defined?(Battle::Scene::BattlerSprite) && defined?(Battle::Battler) &&
      defined?(MapIDPaldeaRaidRuntime) && valid_asset?
    k=Battle::Scene::BattlerSprite
    k.prepend(BattlerVisual) unless k.ancestors.include?(BattlerVisual)
    a=MapIDPaldeaRaidRuntime.singleton_class
    a.prepend(RaidActivator) unless a.ancestors.include?(RaidActivator)
    @ready=true
    install_raid! if defined?(MapIDTeraRaidHUD::Scene)
    note("MAPID_TERA_VISUAL_READY crowns=18 stellar=native_only raid=#{raid_ready? ? 'bound' : 'armed'}")
    true
  rescue StandardError,ScriptError=>e
    error(e)
    false
  end
  module Boot
    def note(message)
      ret=super
      if message.is_a?(String) && message.start_with?("PALDEA_FASTBOOT_FINISH")
        warn("MAPID_TERA_VISUAL_NOT_READY") unless MapIDTeraVisual.install!
      end
      ret
    end
  end
  def self.install_boot!
    if defined?(Paldea02)
      Paldea02.singleton_class.prepend(Boot) unless Paldea02.singleton_class.ancestors.include?(Boot)
    end
  end
end

