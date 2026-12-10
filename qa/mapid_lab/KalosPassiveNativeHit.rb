# QA only: no game hooks installed by loading this file.
# Instantiate with the exact owned Battle OBJECT, then use #observe on
# :call/:return TracePoint events. Caller chooses when the run is armed.
module KalosPassiveNativeHit
  class Witness
    attr_reader :count, :rejected
    def initialize(battle, emit)
      @battle,@emit=battle,emit
      @count,@rejected=0,0
      @frames=[]
    end

    def reject(label)
      @rejected+=1
      @emit.call(:unattributed,label)
    end

    def observe(t)
      return unless [:call,:return].include?(t.event)
      return unless [:pbProcessMoveHit,:pbCalcDamage,:pbInflictHPDamage].include?(t.method_id)
      m,r,b,enter=t.method_id,t.self,t.binding,t.event==:call
      if m==:pbProcessMoveHit
        if enter
          return unless lane_battler?(r)
          move,user,targets=read(b,:move,:user,:targets)
          unless move.is_a?(Battle::Move) && user.equal?(r) && targets.is_a?(Array) &&
                 targets.size==1 && lane_battler?(targets.first) && !targets.first.equal?(r)
            @frames << {source:r, invalid:true}
            return reject("unknown_move_process_scope")
          end
          @frames << {source:r,target:targets.first,move:move,calcs:[],inflicts:[],calc:nil}
        elsif @frames.last && r.equal?(@frames.last[:source])
          f=@frames.pop
          reject("unfinished_hit") if !f[:invalid] && (f[:calc] || !f[:calcs].empty? || !f[:inflicts].empty?)
        end
        return
      end
      f=@frames.last
      return unless f && !f[:invalid] && r.equal?(f[:move])
      target=f[:target]
      if m==:pbCalcDamage
        user,selected=read(b,:user,:target)
        unless user.equal?(f[:source]) && selected.equal?(target) && lane_battler?(target)
          return invalidate(f,"calc_target_identity")
        end
        if enter
          return invalidate(f,"unapplied_prior_calc") if f[:calcs].empty? && f[:calc]
          f[:calcs] << [user.hp,target.hp,target.damageState]
          return
        end
        start=f[:calcs].pop
        return invalidate(f,"unmatched_calc_return") unless start
        return unless f[:calcs].empty? # nested calls inside a native wrapper
        state=target.damageState
        if !start[2].equal?(state) || start[1]!=target.hp
          return invalidate(f,"calc_state_drift")
        end
        user_type=r.instance_variable_get(:@calcType)
        critical=state.critical
        calc=state.calcDamage
        unless [true,false].include?(critical) && calc.is_a?(Integer) && calc>=0 &&
               (user_type.nil? || user_type.is_a?(Symbol))
          return invalidate(f,"no_native_damage_fields")
        end
        f[:calc]={state:state,critical:critical,calc:calc,type:user_type,
                  hp:target.hp, attacker_hp:user.hp, stages:stages(user,target),
                  ability:user.ability_id, overgrow_ready: !!(user_type==:GRASS &&
                    user.hp*3<=user.totalhp && user.hasActiveAbility?(:OVERGROW))}
      else
        selected=read(b,:target).first
        return invalidate(f,"inflict_target_identity") unless selected.equal?(target)
        calc=f[:calc]
        if enter
          return invalidate(f,"unattributed_inflict") unless calc
          state=target.damageState
          unless state.equal?(calc[:state]) && calc[:calc]==state.calcDamage &&
                 target.hp==calc[:hp] && state.hpLost.is_a?(Integer) && state.hpLost>=0
            return invalidate(f,"inflict_state_drift")
          end
          f[:inflicts] << state.hpLost
        else
          before_engine_loss=f[:inflicts].pop
          return invalidate(f,"unmatched_inflict_return") unless calc && before_engine_loss
          return unless f[:inflicts].empty? # outermost apply
          f[:calc]=nil
          final=target.hp
          actual=calc[:hp]-final
          return invalidate(f,"applied_hp_disagrees") unless actual==before_engine_loss && final>=0
          # Only report an attributable applied hit, not damage to a
          # substitute, miss, immunity, or residuals outside this frame.
          return unless actual>0
          @count+=1
          @emit.call(:hit,{index:@count,move:r.id,source:f[:source].index,target:target.index,
                           source_species:f[:source].species,target_species:target.species,
                           source_hp:calc[:attacker_hp],target_hp_before:calc[:hp],target_hp_after:final,
                           calc_damage:calc[:calc],hp_loss:actual,critical:calc[:critical],type:calc[:type],
                           stages:calc[:stages],ability:calc[:ability],overgrow_ready:calc[:overgrow_ready]})
        end
      end
    rescue StandardError => e
      f=@frames.last
      f[:invalid]=true if f
      reject("observer_"+e.class.to_s)
    end

    private

    def lane_battler?(b)
      b.is_a?(Battle::Battler) && [0,1].include?(b.index) && @battle.battlers[b.index].equal?(b)
    end

    def read(binding,*names)
      names.map { |name| binding.local_variable_defined?(name) ? binding.local_variable_get(name) : nil }
    end

    def invalidate(frame,label)
      frame[:invalid]=true
      reject(label)
    end

    def stages(user,target)
      [user.stages[:ATTACK],user.stages[:SPECIAL_ATTACK],
       target.stages[:DEFENSE],target.stages[:SPECIAL_DEFENSE]]
    end
  end
end
