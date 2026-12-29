# Candidate explicit actor system for Galar base: no automatic map/event injection.
# Integrator supplies native renderer/spawn/despawn, reachable position and battle API.
# Actor is generated once per local visit; source pool and species remain stable.
module MapIDGalarVisibleActors
  METHODS=[:visible_land,:visible_ground,:visible_flying,:visible_water].freeze
  Actor=Struct.new(:key,:map,:x,:y,:area,:method,:table_id,:edition,:species,:native_handle,:source_level,:visit)
  class Controller
    attr_reader :actors
    def initialize(resolver:,spawn:,despawn:,battle:,guard:,scaler:,rng:Random.new)
      @resolve,@spawn,@despawn,@battle,@guard,@scaler,@rng=resolver,spawn,despawn,battle,guard,scaler,rng
      @actors={};@visit=nil
    end
    def visit!(id)
      return if @visit==id
      @actors.each_value{|a|@despawn.call(a.native_handle)}
      @actors.clear
      @visit=id
    end
    def rows(ctx,method,edition)
      id=@resolve.call(ctx,method,edition)
      return nil unless id
      r=MapIDGalarCompleteEncounters.lookup(table_id:id,source_area_id:ctx.fetch(:area),map_id:ctx.fetch(:map),width:ctx.fetch(:width),height:ctx.fetch(:height),x:ctx.fetch(:x),y:ctx.fetch(:y),region:ctx.fetch(:region),edition:edition,method:method,condition:ctx.fetch(:weather),gate_ok:ctx.fetch(:gate_ok),actor_tag:ctx[:actor_tag],gate_receipts:ctx.fetch(:gate_receipts,{}))
      r && [id,r]
    end
    def spawn!(ctx,method,slot)
      return nil unless @visit && METHODS.include?(method) && @guard.call(:spawn,ctx,method,nil)
      return nil unless ctx[:region].to_s=='GALAR' && ctx[:gate_ok]==true
      key=[@visit,ctx[:map],ctx[:area],method,ctx[:actor_tag],slot]
      return @actors[key] if @actors[key]
      # A tile cannot hold two simultaneous visible actors.
      return nil if @actors.values.any?{|a|[a.map,a.x,a.y]==[ctx[:map],ctx[:x],ctx[:y]]}
      eligible=[:sword,:shield].filter_map{|edition| v=rows(ctx,method,edition);v && [edition,*v]}
      return nil if eligible.empty?
      edition,table_id,pool=eligible[@rng.rand(eligible.size)]
      roll=@rng.rand(100);selected=nil
      pool.each do |w,s,min,max|
        if roll<w;selected=[s,min,max];break;end
        roll-=w
      end
      return nil unless selected
      species,min,max=selected
      source_level=min+@rng.rand(max-min+1)
      actor=Actor.new(key,ctx[:map],ctx[:x],ctx[:y],ctx[:area],method,table_id,edition,species,nil,source_level,@visit)
      actor.native_handle=@spawn.call(actor,ctx)
      return nil unless actor.native_handle
      @actors[key]=actor
    end
    def interact!(key,player_ctx)
      actor=@actors[key]
      return false unless actor && actor.visit==@visit && player_ctx[:map]==actor.map
      return false unless @guard.call(:interact,player_ctx,actor.method,actor)
      level=@scaler.call
      return false unless level.is_a?(Integer) && level.between?(1,100)
      # A battle callback must preserve exact species/forms and use native capture rules.
      # Return true ONLY if encounter was launched successfully.
      return false unless @battle.call(actor.species,level,actor,player_ctx)==true
      @despawn.call(actor.native_handle);@actors.delete(key)
      true
    end
    def remove!(key)
      a=@actors.delete(key)
      @despawn.call(a.native_handle) if a
      !!a
    end
  end
end


