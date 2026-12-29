# Inactive Berry Shake encounter service. No map writing and no hardcoded
# encounter chance for shake itself; source pool probabilities remain exact.
module MapIDGalarBerryShake
  class Controller
    def initialize(tree_records:,state:,today:,guard:,resolver:,battle:,scaler:,rng:Random.new)
      @records,@state,@today,@guard,@resolver,@battle,@scaler,@rng=tree_records,state,today,guard,resolver,battle,scaler,rng
      @busy=false
    end
    # Called ONLY after native dedicated shake sequence decides a Pokémon falls.
    # Declining to shake or normal berry harvest never calls this.
    # state is a save-backed hash owned by integrator; repeat daily is deliberate.
    def encounter!(tree_id,ctx,shake_encounter:)
      return false unless shake_encounter==true && !@busy
      t=@records[tree_id]
      return false unless t && t[:approved]==true && @guard.call(t,ctx)
      return false unless ctx[:map]==t[:map] && [ctx[:x],ctx[:y]]==t[:stance] && ctx[:area]==t[:area] && ctx[:region].to_s=='GALAR'
      key=t[:daily_key] || tree_id
      day=@today.call
      return false if @state[key]==day
      eligible=[:sword,:shield].filter_map do |edition|
        id=@resolver.call(ctx,:berry_tree,edition)
        next unless id
        rows=MapIDGalarCompleteEncounters.lookup(table_id:id,source_area_id:ctx.fetch(:area),map_id:ctx.fetch(:map),width:ctx.fetch(:width),height:ctx.fetch(:height),x:ctx.fetch(:x),y:ctx.fetch(:y),region:ctx.fetch(:region),edition:edition,method: :berry_tree,condition: :any,gate_ok:ctx.fetch(:gate_ok),actor_tag:ctx[:actor_tag],gate_receipts:ctx.fetch(:gate_receipts,{}))
        rows && [id,rows]
      end
      return false if eligible.empty?
      rows=eligible[@rng.rand(eligible.length)][1]
      roll=@rng.rand(100);species=nil
      rows.each do |w,s,*_|
        if roll<w;species=s;break;end
        roll-=w
      end
      return false unless species
      level=@scaler.call
      return false unless level.is_a?(Integer) && level.between?(1,100)
      @busy=true
      begin
        launched=@battle.call(species,level,t,ctx)==true
        @state[key]=day if launched
        launched
      ensure
        @busy=false
      end
    end
  end
end

