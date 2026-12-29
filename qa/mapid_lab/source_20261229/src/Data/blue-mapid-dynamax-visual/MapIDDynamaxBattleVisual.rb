# Visual-only exact 2x factor for live native Dynamax/Gigantamax battle bodies.
# Existing DBK native size setting remains false; forms, overlays, transitions,
# animations, stats and gameplay are owned by the unchanged native plugins.
module MapIDDynamaxBattleVisual
  SCALE=2.0
  def self.eligible?(sprite,mon,battler,owner,substitute)
    return false unless mon && battler.is_a?(Battle::Battler) && owner &&
      battler.pokemon.equal?(owner) && battler.index==sprite.index && !substitute &&
      !battler.fainted? && battler.dynamax? && owner.dynamax?
    # An authored Paldea Titan has its own visual enlargement. Never stack.
    return false if sprite.respond_to?(:mapid_titan_visual_active?) && sprite.mapid_titan_visual_active?
    true
  end
  # Native callers see their original logical animation zoom. The underlying
  # RPG::Sprite sees the independent physical multiplier exactly once.
  module LogicalScale
    def zoom_x;v=super; @mapid_dmax_scale ? v/@mapid_dmax_scale : v;end
    def zoom_y;v=super; @mapid_dmax_scale ? v/@mapid_dmax_scale : v;end
    def zoom_x=(v);super(@mapid_dmax_scale ? v*@mapid_dmax_scale : v);end
    def zoom_y=(v);super(@mapid_dmax_scale ? v*@mapid_dmax_scale : v);end
    def mapid_dmax_render_scale;@mapid_dmax_scale || 1.0;end
    def mapid_dmax_set_scale!(active)
      factor=active ? MapIDDynamaxBattleVisual::SCALE : nil
      return if factor==@mapid_dmax_scale
      if disposed?
        @mapid_dmax_scale=nil
        return
      end
      zx=zoom_x;zy=zoom_y
      @mapid_dmax_scale=factor
      self.zoom_x=zx;self.zoom_y=zy
    end
  end
  module Body
    include LogicalScale
    def mapid_dmax_visual_active?
      !!(@mapid_dmax_scale && MapIDDynamaxBattleVisual.eligible?(self,@pkmn,@battler,@mapid_dmax_owner,@substitute))
    end
    def mapid_dmax_visual_sync!
      enable=MapIDDynamaxBattleVisual.eligible?(self,@pkmn,@battler,@mapid_dmax_owner,@substitute)
      mapid_dmax_set_scale!(enable)
    end
    def setPokemonBitmap(pkmn,battler,back=false)
      mapid_dmax_set_scale!(false)
      @mapid_dmax_owner=nil
      ret=super
      # Native pbGetDynamaxPokemon may hand us a display clone (Illusion). Size
      # depends on the actual live battle owner, not on the visible species.
      @mapid_dmax_owner=battler.pokemon if battler.is_a?(Battle::Battler)
      mapid_dmax_visual_sync!
      ret
    end
    def pbSetPosition
      ret=super
      mapid_dmax_visual_sync!
      ret
    end
    def update(*args,&blk)
      mapid_dmax_visual_sync! unless disposed?
      ret=super
      mapid_dmax_visual_sync! unless disposed?
      ret
    end
    def dispose(*args,&blk)
      mapid_dmax_set_scale!(false) unless disposed?
      @mapid_dmax_owner=nil
      super
    end
  end
  module Shadow
    include LogicalScale
    def mapid_dmax_shadow_sync!
      b=@mapid_dmax_body
      enable=b && !b.disposed? && b.respond_to?(:mapid_dmax_visual_active?) && b.mapid_dmax_visual_active? && b.shadowVisible
      mapid_dmax_set_scale!(!!enable)
    end
    def setPokemonBitmap(pkmn,battler_sprite)
      mapid_dmax_set_scale!(false)
      @mapid_dmax_body=battler_sprite
      ret=super
      mapid_dmax_shadow_sync!
      ret
    end
    def refresh(battler_sprite)
      @mapid_dmax_body=battler_sprite
      mapid_dmax_shadow_sync!
      ret=super
      mapid_dmax_shadow_sync!
      ret
    end
    def update(*args,&blk)
      mapid_dmax_shadow_sync! unless disposed?
      ret=super
      mapid_dmax_shadow_sync! unless disposed?
      ret
    end
    def dispose(*args,&blk)
      mapid_dmax_set_scale!(false) unless disposed?
      @mapid_dmax_body=nil
      super
    end
  end
  def self.ready?;@installed==true;end
  def self.install!
    return true if ready?
    return false unless defined?(Battle::Scene::BattlerSprite) && defined?(Battle::Scene::BattlerShadowSprite) &&
      defined?(MapIDPaldeaTitanBattleVisual::Body) && defined?(Settings::SHOW_DYNAMAX_SIZE) &&
      Settings::SHOW_DYNAMAX_SIZE==false && Battle::Battler.method_defined?(:dynamax?) && Pokemon.method_defined?(:dynamax?)
    body=Battle::Scene::BattlerSprite;shadow=Battle::Scene::BattlerShadowSprite
    return false unless body.ancestors.include?(MapIDPaldeaTitanBattleVisual::Body) &&
      body.instance_method(:setPokemonBitmap).arity==-3 && shadow.instance_method(:setPokemonBitmap).arity==2 &&
      shadow.instance_method(:refresh).arity==1
    body.prepend(Body) unless body.ancestors.include?(Body)
    shadow.prepend(Shadow) unless shadow.ancestors.include?(Shadow)
    @installed=true
    Paldea02.note("MAPID_DYNAMAX_BATTLE_VISUAL_READY exact 2x native battlers")
    true
  end
end