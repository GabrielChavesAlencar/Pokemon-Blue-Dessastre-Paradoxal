# Rendering-only repair. Keep the existing hit, audio and move rules intact.
module PaldeaQAMoveVisualCleanup
  KEY=:paldea_qa_move_visual_cleanup
  MOVES=[:MOONBLAST,:THUNDERBOLT,:FIREBLAST,:PLAYROUGH].freeze
  PROPS=[:x,:y,:z,:ox,:oy,:zoom_x,:zoom_y,:angle,:mirror,:visible,:opacity,:blend_type].freeze
  def self.capture(scene,battler)
    return nil unless battler && battler.respond_to?(:index)
    sprite=scene.sprites["pokemon_#{battler.index}"]
    return nil unless sprite && !sprite.disposed?
    rec=sprite.src_rect
    c=sprite.color
    t=sprite.tone
    [sprite,sprite.bitmap,[rec.x,rec.y,rec.width,rec.height],
      [c.red,c.green,c.blue,c.alpha],[t.red,t.green,t.blue,t.gray],
      PROPS.map{|prop|sprite.public_send(prop)}].freeze
  end
  def self.restore(row)
    return false unless row
    sprite,bitmap,rect,color,tone,props=row
    return false if sprite.disposed? || (bitmap && bitmap.disposed?)
    sprite.bitmap=bitmap
    sprite.src_rect.set(*rect)
    sprite.color.set(*color)
    sprite.tone.set(*tone)
    PROPS.zip(props).each{|prop,v|sprite.public_send("#{prop}=",v)}
    true
  end
  def self.restore_all(ctx)
    (ctx[:snapshots] || []).count{|row|restore(row)}
  end
  def self.safe_map?
    BlueKalosAndroidBoot.owned? && $game_map && PaldeaIntegrated.approved?($game_map.map_id)
  end
  def self.flamigo?(battler)
    battler && battler.respond_to?(:pokemon) && battler.pokemon && battler.pokemon.species==:FLAMIGO
  end
  module SceneScope
    def pbBeginCommandPhase
      result=super
      return result unless PaldeaQAMoveVisualCleanup.safe_map? && @battle
      @battle.battlers.compact.each do |battler|
        next unless battler.index.odd? && !battler.fainted? && PaldeaQAMoveVisualCleanup.flamigo?(battler)
        sp=@sprites["pokemon_#{battler.index}"]
        next unless sp && !sp.disposed? && sp.visible && sp.bitmap && !sp.bitmap.disposed?
        top=sp.y-sp.oy*sp.zoom_y
        next unless top<4
        sp.pbSetPosition
        moved=sp.y-sp.oy*sp.zoom_y
        sp.y += (4-moved).ceil if moved<4
        Paldea02.note("PALDEA_QA_FLAMIGO_RESTORED top=#{top.to_i} base_top=#{moved.to_i}")
      end
      result
    end
    def pbAnimation(move,user,targets,hit=0)
      id=move.respond_to?(:to_sym) ? move.to_sym : nil
      touches_flamigo=([user]+Array(targets)).any?{|actor|PaldeaQAMoveVisualCleanup.flamigo?(actor)}
      return super unless (MOVES.include?(id) || touches_flamigo) && !Thread.current[KEY] &&
        PaldeaQAMoveVisualCleanup.safe_map?
      ctx={scene:self,move:id,snapshots:nil}
      begin
        Thread.current[KEY]=ctx
        super
      ensure
        begin
          PaldeaQAMoveVisualCleanup.restore_all(ctx)
        ensure
          Thread.current[KEY]=nil
        end
      end
    end
    def pbAnimationCore(animation,user,target,opp=false)
      ctx=Thread.current[KEY]
      return super unless ctx && ctx[:scene].equal?(self)
      original=ctx[:snapshots]
      ctx[:snapshots]=[user,target].compact.uniq.map{|v|PaldeaQAMoveVisualCleanup.capture(self,v)}.compact
      begin
        super
      ensure
        restored=PaldeaQAMoveVisualCleanup.restore_all(ctx)
        ctx[:snapshots]=original
        Paldea02.note("PALDEA_QA_MOVE_VISUAL_CLEAR #{ctx[:move]} restored=#{restored}")
      end
    end
  end
  module AnimationScope
    def paldea_hide_owned_layers
      return unless !@inEditor && Thread.current[KEY] && Thread.current[KEY][:scene].equal?(@scene)
      # Slots 0 and 1 borrow the real battler sprites. Never dispose or blank them.
      @animsprites.drop(2).each do |sp|
        next unless sp && !sp.disposed?
        sp.visible=false
        sp.opacity=0
        sp.bitmap=nil
      end
      [@bgColor,@bgGraphic,@foColor,@foGraphic].each do |plane|
        next unless plane && !plane.disposed?
        plane.visible=false
        plane.opacity=0
        plane.refresh if plane.respond_to?(:refresh)
      end
      PaldeaQAMoveVisualCleanup.restore_all(Thread.current[KEY])
    end
    def update
      result=super
      paldea_hide_owned_layers if animDone?
      result
    end
    def dispose
      paldea_hide_owned_layers
      super
    end
  end
  def self.bind!
    return false unless BlueKalosAndroidBoot.owned?
    Battle::Scene.prepend(SceneScope) unless Battle::Scene.ancestors.include?(SceneScope)
    PBAnimationPlayerX.prepend(AnimationScope) unless PBAnimationPlayerX.ancestors.include?(AnimationScope)
    Paldea02.note("PALDEA_QA_MOVE_VISUAL_CLEAR_BOUND")
    true
  end
end
PaldeaQAMoveVisualCleanup.bind!
